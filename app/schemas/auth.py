"""Authentication request and response schemas."""

from pydantic import BaseModel, Field, field_validator


class UserLogin(BaseModel):
    """Credentials accepting either an email address or username."""

    @field_validator("identifier", mode="before")
    @classmethod
    def trim_identifier(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("password")
    @classmethod
    def bcrypt_input(cls, value: str) -> str:
        if chr(0) in value or len(value.encode()) > 72:
            raise ValueError("Invalid bcrypt input")
        return value

    identifier: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=72)


class TokenResponse(BaseModel):
    """JWT access and refresh token pair."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshTokenRequest(BaseModel):
    """A refresh token submitted for rotation or revocation."""

    refresh_token: str = Field(min_length=1)
