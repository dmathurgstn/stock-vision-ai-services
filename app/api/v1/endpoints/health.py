"""Health-check endpoint."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.schemas.health import HealthResponse

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


@router.get("/health", response_model=HealthResponse)
def health_check(session: Annotated[Session, Depends(get_db)]) -> HealthResponse:
    """Report API availability and identifying information."""
    settings = get_settings()
    database_status = "connected"

    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.warning("Database health check failed", exc_info=True)
        database_status = "disconnected"

    return HealthResponse(
        status="healthy",
        database=database_status,
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )
