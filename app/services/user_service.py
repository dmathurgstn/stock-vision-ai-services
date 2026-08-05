"""User-facing business operations."""

from app.models.user import User
from app.schemas.user import UserResponse


class UserService:
    """Build safe user representations for API responses."""

    @staticmethod
    def to_response(user: User) -> UserResponse:
        """Map a user and its roles without exposing authentication secrets."""
        return UserResponse(
            uuid=user.uuid,
            email=user.email,
            username=user.username,
            full_name=user.full_name,
            phone_number=user.phone_number,
            profile_image=user.profile_image,
            is_active=user.is_active,
            is_verified=user.is_verified,
            roles=sorted(role.name for role in user.roles),
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
