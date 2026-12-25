"""Authentication endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.exceptions import error_models
from app.db.session import get_db
from app.schemas.auth import RefreshTokenRequest, TokenResponse, UserLogin
from app.schemas.user import UserCreate, UserResponse
from app.services.auth_service import AuthService
from app.services.user_service import UserService

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post(
    "/register",
    responses=error_models(409, 422, 429, 500),
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    data: UserCreate, session: Annotated[Session, Depends(get_db)]
) -> UserResponse:
    """Register a user and assign the default USER role."""
    user = AuthService(session).register(data)
    return UserService.to_response(user)


@router.post(
    "/login",
    responses=error_models(401, 403, 422, 429, 500),
    response_model=TokenResponse,
)
def login(
    data: UserLogin, session: Annotated[Session, Depends(get_db)]
) -> TokenResponse:
    """Authenticate by email or username."""
    return AuthService(session).login(data)


@router.post(
    "/refresh",
    responses=error_models(401, 403, 422, 429, 500),
    response_model=TokenResponse,
)
def refresh(
    data: RefreshTokenRequest, session: Annotated[Session, Depends(get_db)]
) -> TokenResponse:
    """Rotate a refresh token and issue a new token pair."""
    return AuthService(session).refresh(data.refresh_token)


@router.post(
    "/logout",
    responses=error_models(401, 422, 500),
    status_code=status.HTTP_204_NO_CONTENT,
)
def logout(
    data: RefreshTokenRequest, session: Annotated[Session, Depends(get_db)]
) -> Response:
    """Revoke a refresh token."""
    AuthService(session).logout(data.refresh_token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
