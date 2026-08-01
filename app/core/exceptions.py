"""Application exception types and FastAPI handlers."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class ErrorDetail(BaseModel):
    """Machine-readable error information."""

    model_config = ConfigDict(strict=True)

    code: str
    message: str


class ErrorResponse(BaseModel):
    """Consistent API error envelope."""

    model_config = ConfigDict(strict=True)

    error: ErrorDetail


class ApplicationError(Exception):
    """Expected application failure safe to return to clients."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def _error_response(code: str, message: str, status_code: int) -> JSONResponse:
    payload = ErrorResponse(error=ErrorDetail(code=code, message=message))
    return JSONResponse(status_code=status_code, content=payload.model_dump())


async def application_error_handler(_: Request, exc: ApplicationError) -> JSONResponse:
    """Convert expected application failures to stable JSON responses."""
    return _error_response(exc.code, exc.message, exc.status_code)


async def internal_error_handler(_: Request, exc: Exception) -> JSONResponse:
    """Log unexpected failures without leaking internals in production."""
    logger.exception("Unhandled application error", exc_info=exc)
    settings = get_settings()
    message = str(exc) if settings.debug else "An unexpected error occurred."
    return _error_response(
        "INTERNAL_SERVER_ERROR",
        message,
        status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register foundational application error handlers."""
    app.add_exception_handler(ApplicationError, application_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, internal_error_handler)
