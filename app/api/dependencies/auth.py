"""Bearer-token authentication dependencies."""

from typing import Annotated

from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.db.session import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.token_service import TokenService, TokenValidationError

bearer = HTTPBearer(bearerFormat="JWT", auto_error=False)


def get_current_user(
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    session: Annotated[Session, Depends(get_db)],
) -> User:
    """Validate an access token and load its user."""
    if not auth:
        raise ApplicationError("INVALID_ACCESS_TOKEN", "Authentication required.", 401)
    token = auth.credentials
    try:
        payload = TokenService().decode(token, "access")
    except TokenValidationError as exc:
        raise ApplicationError(
            "INVALID_ACCESS_TOKEN",
            str(exc),
            status.HTTP_401_UNAUTHORIZED,
        ) from exc
    user = UserRepository(session).get_by_uuid(str(payload["sub"]))
    if user is None:
        raise ApplicationError(
            "INVALID_ACCESS_TOKEN",
            "Invalid access token.",
            status.HTTP_401_UNAUTHORIZED,
        )
    return user


def get_current_active_user(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Reject authenticated users whose account is inactive."""
    if not user.is_active:
        raise ApplicationError(
            "INACTIVE_ACCOUNT",
            "Inactive account.",
            status.HTTP_403_FORBIDDEN,
        )
    return user
