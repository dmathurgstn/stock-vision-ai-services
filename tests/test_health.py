"""Tests for public API foundation endpoints."""

from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import app


def test_health_endpoint_reports_connected() -> None:
    """The health endpoint reports a successful database probe."""
    session = MagicMock(spec=Session)
    app.dependency_overrides[get_db] = lambda: session

    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "database": "connected",
        "service": "Stock Vision AI API",
        "version": "1.0.0",
        "environment": "development",
    }
    session.execute.assert_called_once()


def test_health_endpoint_reports_disconnected() -> None:
    """Database failures are reported without exposing exception details."""
    session = MagicMock(spec=Session)
    session.execute.side_effect = OperationalError(
        "SELECT 1", {}, Exception("secret connection detail")
    )
    app.dependency_overrides[get_db] = lambda: session

    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["database"] == "disconnected"
    assert "secret connection detail" not in response.text


def test_root_endpoint() -> None:
    """The root endpoint exposes basic API discovery information."""
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "service": "Stock Vision AI API",
        "version": "1.0.0",
        "environment": "development",
        "healthUrl": "/api/v1/health",
        "docsUrl": "/docs",
        "redocUrl": "/redoc",
    }


def test_root_endpoint_openapi_schema() -> None:
    """The root endpoint publishes its typed response and example in OpenAPI."""
    schema = app.openapi()
    response_schema = schema["paths"]["/"]["get"]["responses"]["200"]["content"][
        "application/json"
    ]["schema"]
    root_schema = schema["components"]["schemas"]["RootResponse"]

    assert response_schema == {"$ref": "#/components/schemas/RootResponse"}
    assert root_schema["examples"][0] == {
        "service": "Stock Vision AI API",
        "version": "1.0.0",
        "environment": "development",
        "healthUrl": "/api/v1/health",
        "docsUrl": "/docs",
        "redocUrl": "/redoc",
    }
