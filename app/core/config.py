"""Environment-driven application configuration."""

from functools import lru_cache
from secrets import token_urlsafe
from typing import Literal

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated settings loaded from environment variables or a local .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        hide_input_in_errors=True,
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Stock Vision AI API"
    app_version: str = "1.0.0"
    environment: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    frontend_origins: list[AnyHttpUrl] = Field(
        default_factory=lambda: [AnyHttpUrl("http://localhost:4200")]
    )
    cors_methods: list[str] = ["GET", "POST", "OPTIONS"]
    cors_headers: list[str] = ["Authorization", "Content-Type", "X-Correlation-ID"]
    cors_credentials: bool = False
    rate_window_seconds: int = Field(default=60, ge=1)
    register_limit: int = Field(default=10, ge=1)
    login_limit: int = Field(default=20, ge=1)
    refresh_limit: int = Field(default=60, ge=1)

    @field_validator("frontend_origins")
    @classmethod
    def origins(cls, values: list[AnyHttpUrl]) -> list[AnyHttpUrl]:
        for url in values:
            if (
                "*" in str(url)
                or url.username
                or url.password
                or url.path != "/"
                or url.query
                or url.fragment
            ):
                raise ValueError("Expected an explicit HTTP origin")
        return values

    log_level: Literal["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"] = "INFO"
    database_url: str = Field(
        default="mysql+pymysql://root:your_password@localhost:3306/stock_vision_ai",
        repr=False,
    )
    jwt_secret_key: str = Field(min_length=32, repr=False)
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    def model_post_init(self, context: object) -> None:
        """Never sign or verify JWTs with the public example key."""
        if self.jwt_secret_key == "replace-with-a-long-random-secret":
            if self.environment != "development":
                raise ValueError("Configure a private JWT signing key")
            self.jwt_secret_key = token_urlsafe(64)

    @field_validator("debug", mode="before")
    @classmethod
    def normalize_debug(cls, value: object) -> object:
        """Accept common build-mode names used by development environments."""
        if isinstance(value, str):
            normalized = value.casefold()
            if normalized in {"release", "production"}:
                return False
            if normalized in {"debug", "development"}:
                return True
        return value


@lru_cache
def get_settings() -> Settings:
    """Return one immutable-by-convention settings instance per process."""
    return Settings()
