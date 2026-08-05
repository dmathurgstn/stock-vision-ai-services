"""Authenticated current-user endpoint tests."""

from fastapi.testclient import TestClient

from tests.test_auth import REGISTRATION, register_user


def test_current_user_requires_valid_access_token(client: TestClient) -> None:
    """The current-user endpoint rejects missing and malformed bearer tokens."""
    missing = client.get("/api/v1/users/me")
    invalid = client.get(
        "/api/v1/users/me", headers={"Authorization": "Bearer invalid-token"}
    )

    assert missing.status_code == 401
    assert invalid.status_code == 401


def test_current_user_returns_authenticated_user(client: TestClient) -> None:
    """A valid access token resolves its active user."""
    register_user(client)
    token = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": REGISTRATION["email"],
            "password": REGISTRATION["password"],
        },
    ).json()["access_token"]

    response = client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.json()["email"] == REGISTRATION["email"]
    assert response.json()["roles"] == ["USER"]
