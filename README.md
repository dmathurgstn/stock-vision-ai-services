# Stock Vision AI API

Production-oriented FastAPI foundation for the Stock Vision AI Angular application.

## Prerequisites

- Windows PowerShell
- Python 3.12 (developed with Python 3.12.7)

## Setup

Run these commands from the workspace root:

```powershell
cd .\stock-vision-ai-services
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

The defaults allow the Angular development app at `http://localhost:4200`.
Environment values in `.env` can replace them for other environments.

## Development server

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Available URLs:

- Health: `http://localhost:8000/api/v1/health`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI document: `http://localhost:8000/openapi.json`

## Quality checks

```powershell
pytest
ruff check .
ruff format --check .
```

To format the code:

```powershell
ruff format .
```

## Folder structure

```text
app/
  api/                 # Composed and versioned API routers
    v1/endpoints/      # Version 1 endpoint implementations
  core/                # Settings, logging, and exception handling
  schemas/             # Typed API models
  main.py              # FastAPI application entry point
tests/                 # Isolated API tests
```

## Sprint 10 scope

This sprint supplies application configuration, versioned routing, CORS, logging,
consistent error responses, health monitoring, API documentation, and automated
tests.

Database access, authentication, users, portfolios, watchlists, stock and market
data, Redis, background jobs, AI integrations, Docker, CI/CD, and deployment
configuration are intentionally out of scope.
