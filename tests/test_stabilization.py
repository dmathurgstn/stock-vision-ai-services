"""Sprint 13A API regressions."""

from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.middleware import RateLimiter
from app.main import app, settings
from tests.test_auth import REGISTRATION

AUTH = "/api/v1/auth/"
CID = "X-Correlation-ID"


@pytest.fixture(autouse=True)
def fresh_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app.state, "limiter", RateLimiter(settings))


@pytest.mark.parametrize(
    "password", [" Abcd1234!ef ", "Z9#a" + "\u00e9" * 34, "A1!" + "b" * 69]
)
def test_password_exact(client: TestClient, password: str) -> None:
    assert (
        client.post(
            AUTH + "register", json={**REGISTRATION, "password": password}
        ).status_code
        == 201
    )
    login = {"identifier": " " + REGISTRATION["username"] + " ", "password": password}
    assert client.post(AUTH + "login", json=login).status_code == 200
    login["password"] = password.strip() if password.startswith(" ") else password[:-1]
    assert client.post(AUTH + "login", json=login).status_code == 401


@pytest.mark.parametrize(
    "password",
    ["", "A1!" + "b" * 70, "A1!b" + "\u00e9" * 35, "A1!b" + "x" * 10 + "\0", None],
)
def test_invalid_password(client: TestClient, password: str | None) -> None:
    for op in ("register", "login"):
        data = {**REGISTRATION, "password": password, "identifier": "valid"}
        response = client.post(AUTH + op, json=data)
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "password", ["A1!abcdefgh", "lowercaseonly1234", "ABCDEF123456!"]
)
def test_complexity(client: TestClient, password: str) -> None:
    response = client.post(
        AUTH + "register", json={**REGISTRATION, "password": password}
    )
    assert response.status_code == 422 and password not in response.text


def test_swagger(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    assert schema["components"]["securitySchemes"]["HTTPBearer"] == {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
    }
    assert schema["paths"]["/api/v1/users/me"]["get"]["security"] == [
        {"HTTPBearer": []}
    ]
    login = schema["paths"][AUTH + "login"]["post"]
    assert (
        "security" not in login
        and "application/json" in login["requestBody"]["content"]
    )
    assert "SwaggerUIBundle" in client.get("/docs").text


def test_cors(client: TestClient) -> None:
    headers = {
        "Origin": "http://localhost:4200",
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "Authorization,X-Correlation-ID",
    }
    response = client.options("/api/v1/users/me", headers=headers)
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == headers["Origin"]
    headers["Origin"] = "https://untrusted.example"
    response = client.options("/api/v1/users/me", headers=headers)
    assert (
        response.status_code == 400
        and "access-control-allow-origin" not in response.headers
    )


def test_probes(
    client: TestClient, session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert client.get("/api/v1/health/ready").status_code == 200
    execute = Mock(side_effect=SQLAlchemyError("private"))
    monkeypatch.setattr(session, "execute", execute)
    assert client.get("/api/v1/health/live").status_code == 200
    execute.assert_not_called()
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 503 and "private" not in response.text


def test_ids(client: TestClient) -> None:
    for headers in [{}, {CID: "bad%0Aforged"}]:
        r = client.get("/missing", headers=headers)
        assert UUID(r.headers[CID]).version == 4
        assert r.json()["correlation_id"] == r.headers[CID]
    ids = [str(uuid4()) for _ in range(8)]
    with ThreadPoolExecutor(4) as pool:
        assert (
            list(
                pool.map(
                    lambda cid: client.get("/", headers={CID: cid}).headers[CID], ids
                )
            )
            == ids
        )


@pytest.mark.parametrize("exc", [SQLAlchemyError("private"), RuntimeError("private")])
def test_safe_errors(
    client: TestClient,
    session: Session,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    exc: Exception,
) -> None:
    monkeypatch.setattr(session, "scalar", Mock(side_effect=exc))
    response = client.post(
        AUTH + "login?secret=private",
        headers={"Authorization": "Bearer private"},
        json={"identifier": "private", "password": "private"},
    )
    assert response.status_code == 500
    assert response.headers[CID] == response.json()["correlation_id"]
    assert response.headers[CID] in caplog.text and "duration_ms=" in caplog.text
    assert "private" not in response.text + caplog.text


@pytest.mark.parametrize("op", ["login", "refresh", "register"])
def test_limits(client: TestClient, op: str, monkeypatch: pytest.MonkeyPatch) -> None:
    limiter = app.state.limiter
    limiter.limits[AUTH + op] = 1
    assert client.post(AUTH + op, json={}).status_code == 422
    response = client.post(AUTH + op, json={}, headers={"X-Forwarded-For": "192.0.2.1"})
    assert response.status_code == 429 and int(response.headers["Retry-After"]) > 0
    monkeypatch.setattr("app.core.middleware.monotonic", lambda: 1e12)
    assert client.post(AUTH + op, json={}).status_code == 422


def test_trimmed_username_minimum(client: TestClient) -> None:
    response = client.post(AUTH + "register", json={**REGISTRATION, "username": " a "})
    assert response.status_code == 422


def test_operation_contract(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    expected = {
        "/": ("get", 200),
        "/api/v1/health": ("get", 200),
        "/api/v1/health/live": ("get", 200),
        "/api/v1/health/ready": ("get", 200, 503),
        "/api/v1/users/me": ("get", 200, 401, 403, 500),
        AUTH + "register": ("post", 201, 409, 422, 429, 500),
        AUTH + "login": ("post", 200, 401, 403, 422, 429, 500),
        AUTH + "refresh": ("post", 200, 401, 403, 422, 429, 500),
        AUTH + "logout": ("post", 204, 401, 422, 500),
    }
    assert paths.keys() == expected.keys()
    for path, (method, success, *errors) in expected.items():
        assert list(paths[path]) == [method]
        responses = paths[path][method]["responses"]
        assert set(responses) == {str(c) for c in [success, *errors]}
        for code in errors:
            body = responses[str(code)]["content"]["application/json"]
            assert body["schema"]["$ref"] == "#/components/schemas/ErrorResponse"


def test_expired_pair_and_logout_scope(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.services.token_service import TokenService

    assert client.post(AUTH + "register", json=REGISTRATION).status_code == 201
    login = {
        "identifier": REGISTRATION["username"],
        "password": REGISTRATION["password"],
    }
    pair = client.post(AUTH + "login", json=login).json()
    headers = {"Authorization": "Bearer " + pair["access_token"]}
    body = {"refresh_token": pair["refresh_token"]}
    assert client.post(AUTH + "logout", json=body).status_code == 204
    assert client.post(AUTH + "logout", json=body).status_code == 401
    assert client.get("/api/v1/users/me", headers=headers).status_code == 200
    expired = TokenService(
        settings.model_copy(
            update={"access_token_expire_minutes": -1, "refresh_token_expire_days": -1}
        )
    )
    monkeypatch.setattr(TokenService, "create_pair", expired.create_pair)
    pair = client.post(AUTH + "login", json=login).json()
    headers = {"Authorization": "Bearer " + pair["access_token"]}
    body = {"refresh_token": pair["refresh_token"]}
    responses = [
        client.get("/api/v1/users/me", headers=headers),
        client.post(AUTH + "refresh", json=body),
        client.post(AUTH + "logout", json=body),
    ]
    for response in responses:
        assert response.status_code == 401
        assert response.json()["error"]["message"] == "Expired token."


def test_example_signing_key() -> None:
    from pydantic import ValidationError

    from app.core.config import Settings

    example = "replace-with-a-long-random-secret"
    dev = Settings(environment="development", jwt_secret_key=example)
    assert dev.jwt_secret_key != example
    assert dev.jwt_secret_key not in repr(dev)
    assert dev.database_url not in repr(dev)
    with pytest.raises(ValidationError, match="private JWT"):
        Settings(environment="production", jwt_secret_key=example)
