# Angular authentication integration

Run the [development server](../README.md#development-server) on
`http://127.0.0.1:8001`. Set Angular's API base to
`http://127.0.0.1:8001/api/v1`. Inspect [OpenAPI](http://127.0.0.1:8001/openapi.json)
for the generated contract. Only the discovery route sits outside that base.
Use HTTPS beyond loopback.

## Routes

Send JSON with Content-Type application/json on POST. GET has no body.
Only /users/me requires Authorization. Refresh and logout authenticate with
the refresh token in the JSON body. All auth and profile calls can return 500.

| Method and path | Input | Success | Other errors |
| --- | --- | --- | --- |
| GET / (server root) | Public | 200 Discovery | |
| GET /health | Public | 200 Health even if disconnected | |
| GET /health/live | Public | 200 `{"status":"alive"}` | |
| GET /health/ready | Public | 200 `{"status":"ready"}` | 503 NOT_READY |
| POST /auth/register | UserCreate | 201 UserResponse | 409, 422, 429 |
| POST /auth/login | UserLogin | 200 TokenResponse | 401, 403, 422, 429 |
| GET /users/me | Bearer access JWT | 200 UserResponse | 401, 403 |
| POST /auth/refresh | RefreshTokenRequest | 200 TokenResponse | 401, 403, 422, 429 |
| POST /auth/logout | RefreshTokenRequest | 204 empty | 401, 422 |

## JSON shapes

```ts
interface UserCreate {
  email: string
  username: string
  password: string
  full_name?: string | null
  phone_number?: string | null
  profile_image?: string | null
}
interface UserLogin { identifier: string; password: string }
interface RefreshTokenRequest { refresh_token: string }
interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: 'bearer'
  expires_in: number
}
interface UserResponse {
  uuid: string
  email: string
  username: string
  full_name: string | null
  phone_number: string | null
  profile_image: string | null
  is_active: boolean
  is_verified: boolean
  roles: string[]
  created_at: string
  updated_at: string
}
interface Discovery {
  service: string
  version: string
  environment: string
  healthUrl: string
  docsUrl: string
  redocUrl: string
}
interface Health {
  service: string
  version: string
  environment: string
  status: 'healthy'
  database: 'connected' | 'disconnected'
}
interface ErrorResponse {
  error: { code: string; message: string }
  correlation_id: string
}
```

Use a valid email and a unique 3–50 character username containing ASCII
letters, digits, dots, underscores or hyphens. Trim username before submission.
Optional profile limits are 150, 32 and 2048 characters respectively. Blank
values become null. Timestamps are ISO date-time strings and may lack an offset.
Registration needs 12–72 characters with ASCII upper and lower case, a digit
and a special character. Preserve password whitespace. Both forms reject NUL
and more than 72 UTF-8 bytes. Login accepts a trimmed username or email
(3–320 characters) and a nonempty password. Refresh tokens must be nonempty.
See the [example requests](API_DOCUMENTATION.md#example-session).

## Session flow

1. Register, then log in separately. Keep the pair in memory. Do not put it
   in URLs, logs, analytics, browser storage or Angular environment files.
2. Restrict the interceptor to the API origin and protected routes. Send
   `Authorization: Bearer <access_token>` on /users/me. Schedule refresh from
   expires_in in seconds (900 locally). Each refresh JWT lasts seven days here.
3. Share one in-flight refresh across concurrent calls. Replace both tokens
   together and retry a protected GET once. A successful rotation revokes the
   submitted refresh token. Never automatically retry a rotation after a lost
   response. Require login again if the replacement is unavailable.
4. On logout, stop refresh, ignore late responses and submit the latest refresh
   token. Clear local state even on failure. Only successful logout confirms
   revocation. Existing access JWTs remain valid until expiry for active users.
   Each login creates an independent session.

## Browser and error handling

Serve Angular at `http://localhost:4200`. The numeric loopback origin is
different and needs an explicit FRONTEND_ORIGINS entry. Leave withCredentials
off. GET, POST and OPTIONS are allowed with Authorization, Content-Type and
optional X-Correlation-ID (canonical UUID). Read X-Correlation-ID and Retry-After
from response headers. A denied preflight may surface as browser status 0.

Handle 401 on login as invalid credentials and 401 on refresh as session
expiry or revocation. Never refresh recursively. Stop on 403 inactive account.
Show registration conflicts on 409 and validation feedback on 422. Read
`HttpErrorResponse.error.error.code` for application failures. Wait Retry-After
seconds on 429. Local limits per peer per process are 10 registrations,
20 logins and 60 refreshes per 60 seconds. Report only status, code and
correlation ID for 500 or 503. Use readiness for database availability.
