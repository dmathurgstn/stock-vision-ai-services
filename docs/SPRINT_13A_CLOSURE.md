# Sprint 13A closure

25 December 2026 · Python 3.12.7 · MySQL 8.0.44 · API 1.0.0

The [Angular contract](ANGULAR_AUTH_INTEGRATION.md) covers all nine operations.
Local integration can proceed with a single development worker. Configure a
private JWT key before using real accounts or sharing sessions across workers.

## Verification

| Check | Result |
| --- | --- |
| Application database | Read-only SELECT 1 succeeded, one USER role, Alembic current and head 9a838b32df81, no detected schema drift |
| Dependency consistency | pip check passed |
| mypy | No issues in 53 source files |
| Ruff | Lint and formatting passed, 59 files checked for formatting |
| Full pytest | 42 passed, no skips, including the isolated MySQL test |
| Fresh coverage | 42 passed again, 684 of 701 statements covered, 98% rounded against 85% minimum |
| HTTP | 14 requests across all nine operations on Uvicorn at http://127.0.0.1:8001 against a freshly migrated temporary MySQL instance |
| CORS | Angular GET and JSON POST preflights allowed, untrusted origin denied, credentials disabled |

The initial full run passed 37 tests and skipped MySQL without a test URL.
The final runs used a separate loopback MySQL server with a temporary data
directory, generated credentials and schema-scoped test grants. No development
schema upgrades or data changes were needed. SQLite fixtures cover API behavior.
MySQL tests verify uniqueness, rollback, row locking, a single winner for two
concurrent refreshes and revocation. A separate HTTP run checked response keys
and statuses against the served schema, including 409, 422 and 401 responses.
Expired JWTs and database outages were exercised in automated tests.

## Reproduction

Activate the virtual environment and follow the [isolated MySQL setup](../README.md#isolated-mysql-suite).
The marker expression includes the opt-in test. Verify zero skips. The cache
plugin was disabled because the existing pytest cache denied writes.
Windows Application Control blocked the compiled mypy wheel here. The
source installation of mypy 1.15.0 worked with the Pydantic plugin.

```powershell
python -m pip check
python -m alembic current
python -m alembic heads
python -m alembic check
ruff check .
ruff format --check .
python -m mypy app tests alembic
python -m pytest -p no:cacheprovider -q -m "mysql or not mysql" --tb=no --show-capture=no
python -m coverage run -m pytest -p no:cacheprovider -q -m "mysql or not mysql" --tb=no --show-capture=no
python -m coverage report
python -m coverage html
git diff --check
```

## Changes and residual risks

- The existing FastAPI routers, session dependency, services, repositories
  and models remain in place. Auth, user and readiness routes now describe
  the actual error envelope. Registration enforces minimum username length
  after trimming. SQLAlchemy hides bound parameters in diagnostics.
- The local signing key matched the public example. Settings now replace it
  in memory in development and reject it elsewhere. The environment file was
  untouched. Restarting invalidates ephemeral sessions. Configure a private,
  high-entropy key through the environment. Keep raw access logs disabled.
- JWT validation pins the configured algorithm (HS256 locally) and requires
  sub, type, jti, iat and exp. Refresh digests use SHA-256. Logout revokes
  one refresh credential. Access tokens can remain usable for 15 minutes.
- Passlib bcrypt preserves existing hashes. The installed bcrypt version
  can trigger a metadata warning. Registration conflicts reveal the
  duplicate field. Login uses a generic error but unknown users skip bcrypt,
  so timing may vary. Per-process rate limits reset on restart.
- This run verified the backend and preflights. Angular browser integration
  remains a client-side task. No new product modules or migrations were added.

## Files touched during validation

- `app/api/v1/endpoints/{auth,health,users}.py`, `app/core/{config,exceptions}.py`
- `app/db/session.py`, `app/schemas/user.py`, `app/services/auth_service.py`
- `pyproject.toml`, `tests/test_mysql.py`, `tests/test_stabilization.py`
- `README.md`, `docs/SPRINT_TRACKER.md`, this closure and the Angular guide

The working tree already contained pending authentication, middleware,
configuration, dependency, documentation and test changes. They remain
uncommitted alongside this work.
