"""FastAPI application entry point."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging
from app.core.middleware import RateLimiter, RequestAudit, RequestGuard
from app.schemas.root import RootResponse

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Log application lifecycle events."""
    logger.info("Starting %s version %s", settings.app_name, settings.app_version)
    yield
    logger.info("Stopping %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    description="Backend API for Stock Vision AI.",
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(RequestGuard)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[str(origin).rstrip("/") for origin in settings.frontend_origins],
    allow_credentials=settings.cors_credentials,
    expose_headers=["X-Correlation-ID", "Retry-After"],
    allow_methods=settings.cors_methods,
    allow_headers=settings.cors_headers,
)
app.state.limiter = RateLimiter(settings)
app.add_middleware(RequestAudit)
register_exception_handlers(app)
app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", response_model=RootResponse, tags=["root"])
async def root() -> RootResponse:
    """Return basic API discovery information."""
    return RootResponse(
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        health_url=f"{settings.api_v1_prefix}/health",
        docs_url=app.docs_url or "/docs",
        redoc_url=app.redoc_url or "/redoc",
    )
