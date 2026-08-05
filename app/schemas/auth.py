"""Authentication request and response schemas."""

from pydantic import BaseModel, ConfigDict, Field


class UserLogin(BaseModel):
    """Credentials accepting either an email address or username."""

    model_config = ConfigDict(str_strip_whitespace=True)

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
