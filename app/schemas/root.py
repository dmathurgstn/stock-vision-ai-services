"""Root endpoint response schemas."""

from pydantic import BaseModel, ConfigDict, Field


class RootResponse(BaseModel):
    """Strongly typed API discovery response."""

    model_config = ConfigDict(
        strict=True,
        populate_by_name=True,
        json_schema_extra={
            "examples": [
                {
                    "service": "Stock Vision AI API",
                    "version": "1.0.0",
                    "environment": "development",
                    "healthUrl": "/api/v1/health",
                    "docsUrl": "/docs",
                    "redocUrl": "/redoc",
                }
            ]
        },
    )

    service: str
    version: str
    environment: str
    health_url: str = Field(serialization_alias="healthUrl")
    docs_url: str = Field(serialization_alias="docsUrl")
    redoc_url: str = Field(serialization_alias="redocUrl")
