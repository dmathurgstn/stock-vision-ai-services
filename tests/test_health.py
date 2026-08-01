"""Tests for public API foundation endpoints."""

from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint() -> None:
    """The health endpoint returns stable service metadata."""
    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "Stock Vision AI API",
        "version": "1.0.0",
        "environment": "development",
    }


def test_root_endpoint() -> None:
    """The root endpoint exposes basic API discovery information."""
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.json()["service"] == "Stock Vision AI API"
    assert response.json()["version"]
