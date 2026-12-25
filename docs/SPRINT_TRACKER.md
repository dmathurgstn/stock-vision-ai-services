# Sprint tracker

Sprint 12 verification passed 17 automated tests and 12 development integration
cases. See the [Sprint 13A closure](SPRINT_13A_CLOSURE.md) and
[Angular authentication guide](ANGULAR_AUTH_INTEGRATION.md) for the latest run.

## Sprint 13A acceptance evidence

| Gate | Evidence |
| --- | --- |
| Original contracts, exact passwords, negative cases | Original 17 tests plus stabilization suite |
| Errors, log privacy, timing and UUID propagation | Simulated database and runtime errors, concurrent request tests |
| Configurable CORS and rate limits | Preflight and denied origin, 429 and expiry tests |
| JWT documentation | OpenAPI checks and Chrome Swagger Authorize to /users/me, HTTP 200 |
| Health | Database-independent live, ready 200 and simulated 503 |
| MySQL isolation and atomic refresh | Fresh dedicated MySQL 8 schema migrated to 9a838b32df81, rollback and one winner in two sessions |
| Coverage | Application line coverage target 85%, measured 98% |
| Local quality gates | Ruff lint and formatting passed, pip check and Git whitespace checks passed |

No new migration required. Review the per-process throttling and stateless
access-token limits in the API guide before deploying multiple workers.
