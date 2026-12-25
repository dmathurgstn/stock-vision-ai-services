"""Authenticated user endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.dependencies.auth import get_current_active_user
from app.core.exceptions import error_models
from app.models.user import User
from app.schemas.user import UserResponse
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", responses=error_models(401, 403, 500), response_model=UserResponse)
def current_user(
    user: Annotated[User, Depends(get_current_active_user)],
) -> UserResponse:
    """Return the authenticated active user."""
    return UserService.to_response(user)
