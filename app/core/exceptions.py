"""Application exception types and FastAPI handlers."""

from http import HTTPStatus

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException


class ErrorDetail(BaseModel):
    """Machine-readable error information."""

    model_config = ConfigDict(strict=True)

    code: str
    message: str


class ErrorResponse(BaseModel):
    """Consistent API error envelope."""

    model_config = ConfigDict(strict=True)

    error: ErrorDetail
    correlation_id: str


def error_models(*codes: int) -> dict[int | str, dict[str, object]]:
    """Describe the error envelope returned by the exception handlers."""
    return {code: {"model": ErrorResponse} for code in codes}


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


def error_response(
    request: Request,
    code: str,
    message: str,
    status_code: int,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    payload = ErrorResponse(
        error=ErrorDetail(code=code, message=message),
        correlation_id=request.state.correlation_id,
    )
    if status_code == 401:
        headers = {"WWW-Authenticate": "Bearer"}
    return JSONResponse(
        status_code=status_code, content=payload.model_dump(), headers=headers
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApplicationError)
    async def expected(request: Request, exc: ApplicationError) -> JSONResponse:
        return error_response(request, exc.code, exc.message, exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        return error_response(request, "VALIDATION_ERROR", "Invalid request data.", 422)

    @app.exception_handler(HTTPException)
    async def http(request: Request, exc: HTTPException) -> JSONResponse:
        headers = {
            k: v
            for k, v in (exc.headers or {}).items()
            if k.lower() in ("allow", "retry-after")
        }
        return error_response(
            request,
            "HTTP_ERROR",
            HTTPStatus(exc.status_code).phrase,
            exc.status_code,
            headers,
        )

    @app.exception_handler(SQLAlchemyError)
    async def database(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        return error_response(
            request, "DATABASE_ERROR", "Database operation failed.", 500
        )
