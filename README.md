# Stock Vision AI API

Production-oriented FastAPI foundation for the Stock Vision AI Angular application.

## Prerequisites

- Windows PowerShell
- Python 3.12 (developed with Python 3.12.7)
- MySQL 8.0 or newer

Install MySQL Community Server and ensure the `MySQL80` Windows service is running.
The MySQL command-line client is used for the setup steps below.

## Setup

Run these commands from the workspace root:

```powershell
cd .\stock-vision-ai-services
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -c constraints-dev.txt -e ".[dev]"
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

The defaults allow the Angular development app at `http://localhost:4200`.
Environment values in `.env` can replace them for other environments.

Generate a unique JWT signing secret of at least 32 bytes for every environment.
The example key triggers an ephemeral development key. Restarting invalidates
local tokens and workers cannot share them. Other environments reject the example.
Never commit the value:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

```dotenv
JWT_SECRET_KEY="your-generated-secret"
JWT_ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
```

## MySQL setup

Connect as the MySQL root user:

```powershell
mysql -u root -p
```

Create the application database with full Unicode support:

```sql
CREATE DATABASE stock_vision_ai
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

Set `DATABASE_URL` in the local `.env` file using the correct password. Percent-
encode reserved URL characters in credentials, and never commit real credentials.

```dotenv
DATABASE_URL="mysql+pymysql://root:your_password@localhost:3306/stock_vision_ai"
```

Apply all database migrations:

```powershell
alembic upgrade head
alembic current
```

Create future schema migrations after importing new models in `app/db/base.py`:

```powershell
alembic revision --autogenerate -m "describe schema change"
alembic upgrade head
```

## Development server

```powershell
uvicorn app.main:app --reload --no-proxy-headers --no-access-log --host 127.0.0.1 --port 8001
```

Available URLs:

- Health: `http://localhost:8001/api/v1/health`
- Register: `POST http://localhost:8001/api/v1/auth/register`
- Login: `POST http://localhost:8001/api/v1/auth/login`
- Current user: `GET http://localhost:8001/api/v1/users/me`
- Swagger UI: `http://localhost:8001/docs`
- ReDoc: `http://localhost:8001/redoc`
- OpenAPI document: `http://localhost:8001/openapi.json`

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

## Authentication

Registration requires a unique email and username plus a password of 12 to 72
characters (at most 72 UTF-8 bytes, exact whitespace) containing uppercase, lowercase, numeric, and special characters. New
accounts receive the `USER` role automatically.

```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "investor@example.com",
  "username": "investor_one",
  "password": "StrongPassword!42",
  "full_name": "Stock Investor"
}
```

Login accepts either the email or username as `identifier` and returns a short-lived
access JWT and a rotating refresh JWT:

```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "identifier": "investor@example.com",
  "password": "StrongPassword!42"
}
```

```json
{
  "access_token": "...",
  "refresh_token": "...",
  "token_type": "bearer",
  "expires_in": 900
}
```

Send the access token as `Authorization: Bearer <access_token>` when requesting
the current user:

```http
GET /api/v1/users/me
Authorization: Bearer <access_token>
```

Refresh rotates the submitted token. A refresh token can be used only once:

```http
POST /api/v1/auth/refresh
Content-Type: application/json

{"refresh_token": "<refresh_token>"}
```

Logout revokes the submitted refresh token and returns `204 No Content`:

```http
POST /api/v1/auth/logout
Content-Type: application/json

{"refresh_token": "<refresh_token>"}
```

Only SHA-256 refresh-token digests and bcrypt password hashes are stored. Raw
passwords and tokens are never persisted or logged.

## Authentication tables

- `users`: identity, password hash, profile, and account status
- `roles`: named roles; the migration seeds `USER`
- `user_roles`: many-to-many mapping with a composite primary key
- `refresh_tokens`: hashed refresh tokens, expiration, and revocation state

Deleting a user cascades to their role mappings and refresh tokens.

## Folder structure

```text
app/
  api/                 # Composed and versioned API routers
    v1/endpoints/      # Version 1 endpoint implementations
  core/                # Settings, logging, and exception handling
  db/                  # SQLAlchemy engine, sessions, and model metadata
  models/              # SQLAlchemy entities and associations
  services/            # Authentication workflows and transaction boundaries
  repositories/        # Typed repository foundation
  schemas/             # Typed API models
  main.py              # FastAPI application entry point
alembic/                # Database migration environment and revisions
tests/                 # Isolated API tests
```

## Stabilization and operation

See [Sprint 13A closure](docs/SPRINT_13A_CLOSURE.md) and the
[Angular authentication guide](docs/ANGULAR_AUTH_INTEGRATION.md).

See the [API guide](docs/API_DOCUMENTATION.md), [tracker](docs/SPRINT_TRACKER.md)
and [roadmap](docs/PROJECT_ROADMAP.md). FastAPI routes inject a SQLAlchemy
session and delegate to services. Repositories encapsulate queries. Pydantic
validates contracts and settings. Use InnoDB for transactional row locks.
Refresh and logout lock the indexed token digest until commit or rollback.
Access tokens expire independently of logout.

Set FRONTEND_ORIGINS, CORS_METHODS and CORS_HEADERS as JSON arrays in the
environment (see .env.example). Use exact origins. Keep CORS_CREDENTIALS=false
unless browser credentials are required. LOG_LEVEL defaults to INFO. The
request log contains the correlation UUID, method, route template or unmatched
marker, status, elapsed milliseconds and outcome. Failures log at WARNING.
Keep raw URL and header logging disabled upstream. Use trusted proxy settings
only behind an explicitly trusted gateway.

## Verification on Python 3.12

```powershell
python -m pip check
python -m mypy app tests alembic
python -m pytest -v -p no:cacheprovider
python -m coverage run -m pytest -p no:cacheprovider
python -m coverage report
python -m coverage html
ruff check app tests alembic
ruff format --check app tests alembic
```

Coverage measures app with an 85% line threshold. Open htmlcov/index.html.
Generated reports are ignored. Windows development constraints record the
tested versions. Starlette 1.3.1 prefers httpx2 (tested with 2.18.2) for
TestClient. Passlib 1.7.4 can still warn when reading bcrypt 4.3.0 metadata.
Existing password hashes and verification remain supported.

### Isolated MySQL suite

Provision an independent local MySQL 8 instance with a dedicated empty
stock_vision_ai_test schema. Grant sv_test rights only on that schema.
Keep DATABASE_URL on the normal application configuration. Supply the test
URL via a secret manager in the current process, outside .env. Its format is
`mysql+pymysql://sv_test:<encoded-password>@127.0.0.1:<port>/stock_vision_ai_test`.
No URL options are allowed. Never point this at shared or production data.

```powershell
python -m pytest -v -m mysql -p no:cacheprovider
```

Missing configuration skips this suite. The fixture checks the target,
runs Alembic upgrade head in a child process against the test URL, checks the
revision, tests role assignment, uniqueness, rollback, concurrent rotation
and revocation, then deletes only its generated test identity with cascades.
The schema and seeded role remain. Use a separate instance for each parallel
suite. The ordinary suite uses SQLite and mocks.
