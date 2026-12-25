"""Health-check endpoint."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ApplicationError, error_models
from app.db.session import get_db
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(session: Annotated[Session, Depends(get_db)]) -> HealthResponse:
    """Report API availability and identifying information."""
    settings = get_settings()
    database_status: Literal["connected", "disconnected"] = "connected"

    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        database_status = "disconnected"

    return HealthResponse(
        status="healthy",
        database=database_status,
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "alive"}


@router.get("/health/ready", responses=error_models(503))
def ready(session: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise ApplicationError("NOT_READY", "Database unavailable.", 503) from None
    return {"status": "ready"}
