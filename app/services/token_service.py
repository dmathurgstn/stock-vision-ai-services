"""JWT creation, validation, and refresh-token hashing."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import uuid4

import jwt

from app.core.config import Settings, get_settings


class TokenValidationError(ValueError):
    """A JWT is invalid, expired, or of the wrong type."""


@dataclass(frozen=True)
class TokenPair:
    """Issued JWTs and refresh-token metadata."""

    access_token: str
    refresh_token: str
    refresh_expires_at: datetime


class TokenService:
    """Create and validate signed access and refresh JWTs."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @property
    def access_expires_in(self) -> int:
        """Access-token lifetime in seconds."""
        return self.settings.access_token_expire_minutes * 60

    def create_pair(self, user_uuid: str) -> TokenPair:
        """Issue an access and refresh token for a user UUID."""
        now = datetime.now(UTC)
        access_expires_at = now + timedelta(
            minutes=self.settings.access_token_expire_minutes
        )
        refresh_expires_at = now + timedelta(
            days=self.settings.refresh_token_expire_days
        )
        access_token = self._encode(user_uuid, "access", now, access_expires_at)
        refresh_token = self._encode(user_uuid, "refresh", now, refresh_expires_at)
        return TokenPair(access_token, refresh_token, refresh_expires_at)

    def decode(self, token: str, expected_type: str) -> dict[str, object]:
        """Validate a JWT signature, claims, expiration, and token type."""
        try:
            payload = jwt.decode(
                token,
                self.settings.jwt_secret_key,
                algorithms=[self.settings.jwt_algorithm],
                options={"require": ["sub", "type", "jti", "iat", "exp"]},
            )
        except jwt.ExpiredSignatureError as exc:
            raise TokenValidationError("Expired token.") from exc
        except jwt.InvalidTokenError as exc:
            raise TokenValidationError("Invalid token.") from exc

        if payload.get("type") != expected_type:
            raise TokenValidationError(f"Invalid {expected_type} token.")
        return payload

    @staticmethod
    def hash_token(token: str) -> str:
        """Create the one-way digest persisted for refresh tokens."""
        return sha256(token.encode("utf-8")).hexdigest()

    def _encode(
        self,
        user_uuid: str,
        token_type: str,
        issued_at: datetime,
        expires_at: datetime,
    ) -> str:
        return jwt.encode(
            {
                "sub": user_uuid,
                "type": token_type,
                "jti": str(uuid4()),
                "iat": issued_at,
                "exp": expires_at,
            },
            self.settings.jwt_secret_key,
            algorithm=self.settings.jwt_algorithm,
        )
