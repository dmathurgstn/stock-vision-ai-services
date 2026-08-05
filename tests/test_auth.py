"""Authentication API integration tests."""

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.services.password_service import PasswordService

REGISTRATION = {
    "email": "investor@example.com",
    "username": "investor_one",
    "password": "StrongPassword!42",
    "full_name": "Stock Investor",
}


def register_user(client: TestClient) -> dict[str, object]:
    """Register the standard test user and return its response."""
    response = client.post("/api/v1/auth/register", json=REGISTRATION)
    assert response.status_code == 201
    return response.json()


def test_registration_hashes_password_and_assigns_user_role(
    client: TestClient, session: Session
) -> None:
    """Registration persists safe credentials and the default role."""
    body = register_user(client)
    user = session.scalar(select(User).where(User.email == REGISTRATION["email"]))

    assert body["email"] == REGISTRATION["email"]
    assert body["roles"] == ["USER"]
    assert "password" not in body
    assert user is not None
    assert user.password_hash != REGISTRATION["password"]
    assert PasswordService().verify(REGISTRATION["password"], user.password_hash)


def test_duplicate_email_and_username_are_rejected(client: TestClient) -> None:
    """Registration identifies both unique-identity conflicts."""
    register_user(client)

    duplicate_email = client.post(
        "/api/v1/auth/register",
        json={**REGISTRATION, "username": "another_user"},
    )
    duplicate_username = client.post(
        "/api/v1/auth/register",
        json={**REGISTRATION, "email": "another@example.com"},
    )

    assert duplicate_email.status_code == 409
    assert duplicate_email.json()["error"]["message"] == "Email already exists."
    assert duplicate_username.status_code == 409
    assert duplicate_username.json()["error"]["message"] == "Username already exists."


def test_login_accepts_email_or_username_and_rejects_invalid_credentials(
    client: TestClient,
) -> None:
    """Both identifiers authenticate while incorrect passwords do not."""
    register_user(client)

    email_login = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": REGISTRATION["email"],
            "password": REGISTRATION["password"],
        },
    )
    username_login = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": REGISTRATION["username"],
            "password": REGISTRATION["password"],
        },
    )
    invalid_login = client.post(
        "/api/v1/auth/login",
        json={"identifier": REGISTRATION["username"], "password": "wrong"},
    )

    assert email_login.status_code == 200
    assert username_login.status_code == 200
    assert email_login.json()["token_type"] == "bearer"
    assert email_login.json()["expires_in"] == 900
    assert invalid_login.status_code == 401
    assert invalid_login.json()["error"]["message"] == "Invalid credentials."


def test_refresh_rotates_token_and_logout_revokes_it(
    client: TestClient, session: Session
) -> None:
    """Refresh tokens are single-use and logout revokes the replacement."""
    register_user(client)
    login = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": REGISTRATION["username"],
            "password": REGISTRATION["password"],
        },
    ).json()

    refreshed = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": login["refresh_token"]}
    )
    reused = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": login["refresh_token"]}
    )
    new_refresh_token = refreshed.json()["refresh_token"]
    logout = client.post(
        "/api/v1/auth/logout", json={"refresh_token": new_refresh_token}
    )
    after_logout = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": new_refresh_token}
    )

    assert refreshed.status_code == 200
    assert refreshed.json()["refresh_token"] != login["refresh_token"]
    assert reused.status_code == 401
    assert logout.status_code == 204
    assert after_logout.status_code == 401
    token_count = session.scalar(select(func.count()).select_from(RefreshToken))
    assert token_count == 2
