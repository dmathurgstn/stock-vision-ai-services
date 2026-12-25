"""User request and response schemas."""

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+$")


class UserCreate(BaseModel):
    """Validated registration data."""

    email: EmailStr
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=12, max_length=72)
    full_name: str | None = Field(default=None, max_length=150)
    phone_number: str | None = Field(default=None, max_length=32)
    profile_image: str | None = Field(default=None, max_length=2048)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        """Allow stable URL- and login-friendly usernames."""
        value = value.strip()
        if len(value) < 3 or not USERNAME_PATTERN.fullmatch(value):
            raise ValueError(
                "Username may contain only letters, numbers, dots, hyphens, "
                "and underscores."
            )
        return value

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        """Require a strong password while respecting bcrypt's byte limit."""
        requirements = (
            (re.search(r"[a-z]", value), "a lowercase letter"),
            (re.search(r"[A-Z]", value), "an uppercase letter"),
            (re.search(r"\d", value), "a number"),
            (re.search(r"[^A-Za-z0-9]", value), "a special character"),
        )
        missing = [message for match, message in requirements if match is None]
        if missing:
            raise ValueError(f"Password must contain {', '.join(missing)}.")
        if chr(0) in value or len(value.encode("utf-8")) > 72:
            raise ValueError("Password must not exceed 72 UTF-8 bytes.")
        return value

    @field_validator("full_name", "phone_number", "profile_image")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        """Turn blank optional values into nulls."""
        if value is None:
            return None
        return value.strip() or None


class UserResponse(BaseModel):
    """Public user representation that never includes password data."""

    model_config = ConfigDict(from_attributes=True)

    uuid: str
    email: EmailStr
    username: str
    full_name: str | None
    phone_number: str | None
    profile_image: str | None
    is_active: bool
    is_verified: bool
    roles: list[str]
    created_at: datetime
    updated_at: datetime
