"""JWT creation and validation tests."""

from datetime import timedelta

import jwt
import pytest

from app.core.config import Settings
from app.services.token_service import TokenService, TokenValidationError


def test_access_token_contains_required_claims() -> None:
    """Issued access tokens validate with their intended type."""
    service = TokenService(
        Settings(jwt_secret_key="unit-test-secret-with-32-bytes-minimum")
    )
    pair = service.create_pair("user-uuid")

    payload = service.decode(pair.access_token, "access")

    assert payload["sub"] == "user-uuid"
    assert payload["type"] == "access"
    assert payload["jti"]


def test_refresh_token_cannot_be_used_as_access_token() -> None:
    """Token type is enforced during validation."""
    service = TokenService(
        Settings(jwt_secret_key="unit-test-secret-with-32-bytes-minimum")
    )
    pair = service.create_pair("user-uuid")

    with pytest.raises(TokenValidationError, match="Invalid access token"):
        service.decode(pair.refresh_token, "access")


def test_expired_token_is_rejected() -> None:
    """Expired JWTs produce a specific validation failure."""
    settings = Settings(jwt_secret_key="unit-test-secret-with-32-bytes-minimum")
    service = TokenService(settings)
    now = service.create_pair("user-uuid").refresh_expires_at
    token = jwt.encode(
        {
            "sub": "user-uuid",
            "type": "access",
            "jti": "expired-jti",
            "iat": now - timedelta(days=10),
            "exp": now - timedelta(days=9),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(TokenValidationError, match="Expired token"):
        service.decode(token, "access")
