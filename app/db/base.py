"""Shared SQLAlchemy declarative base."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all database models."""


# Imported for Alembic model discovery.
from app.models.refresh_token import RefreshToken  # noqa: E402, F401
from app.models.role import Role  # noqa: E402, F401
from app.models.user import User  # noqa: E402, F401
from app.models.user_role import user_roles  # noqa: E402, F401
