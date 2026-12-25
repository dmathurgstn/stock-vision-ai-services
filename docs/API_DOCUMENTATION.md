# Stock Vision AI API 1.0.0

Start the development server as described in [README](../README.md).
Open http://127.0.0.1:8001/docs for Swagger, /redoc for reference or
/openapi.json for the schema. All routes below use /api/v1 except GET /
which returns service metadata and links.

| Method and path | Request | Success |
| --- | --- | --- |
| GET /health | Public | 200 with service, version, environment, status and database |
| GET /health/live | Public, no DB query | 200 alive |
| GET /health/ready | Public, SELECT 1 | 200 ready or 503 NOT_READY |
| POST /auth/register | JSON email, username, password, optional profile fields | 201 user with USER role |
| POST /auth/login | JSON identifier and password | 200 access_token, refresh_token, token_type and expires_in in seconds |
| GET /users/me | Authorization Bearer access JWT | 200 active user profile |
| POST /auth/refresh | JSON refresh_token | 200 replacement pair |
| POST /auth/logout | JSON refresh_token | 204 empty |

## Example session

Use a unique disposable identity and substitute values locally.
Send Content-Type application/json for each POST.

```http
POST /api/v1/auth/register

{"email":"demo@example.com","username":"demo_user","password":"<strong password>"}

POST /api/v1/auth/login

{"identifier":"demo_user","password":"<same exact password>"}

GET /api/v1/users/me
Authorization: Bearer <access token>

POST /api/v1/auth/refresh

{"refresh_token":"<original refresh token>"}

POST /api/v1/auth/logout

{"refresh_token":"<replacement refresh token>"}
```

In Swagger click Authorize and paste the access token alone. Execute GET
/users/me. Login accepts username or email. Passwords retain spaces and Unicode,
require 12 or more characters at registration, upper and lower case, a digit
and special character. Maximum 72 UTF-8 bytes. NUL is rejected. Save the new
pair after each refresh. Reuse returns 401. Logout revokes that refresh token.
Issued access JWTs normally last 900 seconds. Refresh defaults to seven days.

## Errors and observability

Application errors use a stable envelope, for example

```json
{"error":{"code":"VALIDATION_ERROR","message":"Invalid request data."},"correlation_id":"<uuid>"}
```

Send X-Correlation-ID as a canonical UUID. Missing or invalid values are
replaced. Read it from the response header for support. Expect 401 for invalid
credentials or tokens, 403 for inactive users, 409 for duplicate identifiers,
422 for invalid input, 429 for throttling and 500 for internal errors.
Legacy health returns 200 even when disconnected. Use readiness for traffic.
Browser preflights are handled by CORS and can return plain text 400.

REGISTER_LIMIT, LOGIN_LIMIT and REFRESH_LIMIT default to 10, 20 and 60
POST requests respectively per peer address per RATE_WINDOW_SECONDS (60).
Invalid bodies also count. Wait Retry-After seconds on 429. Fixed windows
start at the first request. Each process keeps up to 10,000 live buckets,
rejecting new keys at capacity until expiry. Restarts reset state. Shared
addresses share quotas. Use a shared gateway or backend across workers.
Duplicate registration still identifies the conflicting field for compatibility.
