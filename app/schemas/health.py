"""Health-check response schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    """Strongly typed health-check response."""

    model_config = ConfigDict(strict=True)

    status: Literal["healthy"]
    database: Literal["connected", "disconnected"]
    service: str
    version: str
    environment: str
