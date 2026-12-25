"""Registration, login, refresh, and logout workflows."""

from datetime import UTC, datetime

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenResponse, UserLogin
from app.schemas.user import UserCreate
from app.services.password_service import PasswordService
from app.services.token_service import TokenService, TokenValidationError


class AuthService:
    """Coordinate repositories and security primitives transactionally."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.roles = RoleRepository(session)
        self.refresh_tokens = RefreshTokenRepository(session)
        self.passwords = PasswordService()
        self.tokens = TokenService()

    def register(self, data: UserCreate) -> User:
        """Create a unique user and assign the required USER role."""
        email = str(data.email).casefold()
        if self.users.get_by_email(email):
            raise ApplicationError(
                "EMAIL_ALREADY_EXISTS",
                "Email already exists.",
                status.HTTP_409_CONFLICT,
            )
        if self.users.get_by_username(data.username):
            raise ApplicationError(
                "USERNAME_ALREADY_EXISTS",
                "Username already exists.",
                status.HTTP_409_CONFLICT,
            )
        role = self.roles.get_by_name("USER")
        if role is None:
            raise ApplicationError(
                "DEFAULT_ROLE_MISSING",
                "Default user role is not configured.",
                status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        user = User(
            email=email,
            username=data.username,
            password_hash=self.passwords.hash(data.password),
            full_name=data.full_name,
            phone_number=data.phone_number,
            profile_image=data.profile_image,
            roles=[role],
        )
        try:
            self.users.add(user)
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise ApplicationError(
                "USER_ALREADY_EXISTS",
                "Email or username already exists.",
                status.HTTP_409_CONFLICT,
            ) from exc
        self.session.refresh(user)
        return user

    def login(self, data: UserLogin) -> TokenResponse:
        """Authenticate by email or username and issue a token pair."""
        user = self.users.get_by_identifier(data.identifier)
        try:
            password_matches = user is not None and self.passwords.verify(
                data.password, user.password_hash
            )
        except ValueError:
            password_matches = False
        if user is None or not password_matches:
            raise self._invalid_credentials()
        self._ensure_active(user)
        return self._issue_tokens(user)

    def refresh(self, raw_token: str) -> TokenResponse:
        """Rotate a valid, active refresh token."""
        payload = self._decode_refresh(raw_token)
        stored = self.refresh_tokens.get_by_hash(self.tokens.hash_token(raw_token))
        now = datetime.now(UTC)
        if stored is None or stored.revoked_at is not None:
            raise self._invalid_refresh_token()
        expires_at = stored.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at <= now or stored.user.uuid != payload["sub"]:
            raise self._invalid_refresh_token()
        self._ensure_active(stored.user)
        try:
            self.refresh_tokens.revoke(stored, now)
            return self._issue_tokens(stored.user)
        except Exception:
            self.session.rollback()
            raise

    def logout(self, raw_token: str) -> None:
        """Revoke a valid refresh token."""
        payload = self._decode_refresh(raw_token)
        stored = self.refresh_tokens.get_by_hash(self.tokens.hash_token(raw_token))
        if (
            stored is None
            or stored.revoked_at is not None
            or stored.user.uuid != payload["sub"]
        ):
            raise self._invalid_refresh_token()
        self.refresh_tokens.revoke(stored, datetime.now(UTC))
        self.session.commit()

    def _issue_tokens(self, user: User) -> TokenResponse:
        pair = self.tokens.create_pair(user.uuid)
        self.refresh_tokens.add(
            RefreshToken(
                user_id=user.id,
                token_hash=self.tokens.hash_token(pair.refresh_token),
                expires_at=pair.refresh_expires_at,
            )
        )
        response = TokenResponse(
            access_token=pair.access_token,
            refresh_token=pair.refresh_token,
            expires_in=self.tokens.access_expires_in,
        )

        self.session.commit()
        return response

    def _decode_refresh(self, token: str) -> dict[str, object]:
        try:
            return self.tokens.decode(token, "refresh")
        except TokenValidationError as exc:
            raise ApplicationError(
                "INVALID_REFRESH_TOKEN",
                str(exc),
                status.HTTP_401_UNAUTHORIZED,
            ) from exc

    @staticmethod
    def _ensure_active(user: User) -> None:
        if not user.is_active:
            raise ApplicationError(
                "INACTIVE_ACCOUNT",
                "Inactive account.",
                status.HTTP_403_FORBIDDEN,
            )

    @staticmethod
    def _invalid_credentials() -> ApplicationError:
        return ApplicationError(
            "INVALID_CREDENTIALS",
            "Invalid credentials.",
            status.HTTP_401_UNAUTHORIZED,
        )

    @staticmethod
    def _invalid_refresh_token() -> ApplicationError:
        return ApplicationError(
            "INVALID_REFRESH_TOKEN",
            "Invalid refresh token.",
            status.HTTP_401_UNAUTHORIZED,
        )
