# Web workbench validation

## Executed evidence

[Full test output](../evidence/web-tests.txt): 28/28 passed in 5.927 seconds. The 23 prior tests ran again with five new Starlette TestClient tests.

| Test | Evidence |
| --- | --- |
| Login and logout | Unauthenticated redirect, authenticated workspace, session revocation |
| CSRF and viewer policy | Missing CSRF rejected, viewer write and audit routes denied |
| End-to-end review | Three offline quotes, explicit field dispositions, reviewed JSON comparison, coordinator approval denied, approver can record decision |
| Escaping and consent | Script-like vendor text escaped, external model call denied without authorization |
| PDF upload/download | Original bytes match, unauthenticated download blocked |

The route tests simulate users via HTTP. They are not a five-person usability study, a manual browser inspection, a production penetration test or live AI evaluation. No external API call was made.

## Design adjustment

Starlette replaces planned Flask because Flask was unavailable and package installation was blocked in the development environment. Jinja2 renders escaped HTML, SQLite and the existing pipeline implement the same requirements. Uvicorn is bound to 127.0.0.1. See README for setup.

## Remaining limits

Single local workspace; no per-tenant access isolation, rate limiting, TLS, or production deployment. Cookies are HttpOnly and SameSite=Strict but not Secure because the demo uses local HTTP. The CSRF token is double-submit based. PDF size is checked after multipart parsing; no comprehensive network-level request-size protection. Live extraction is synchronous within a local request. Source text review is intentionally explicit and not bulk-approved. The exception rules are still limited to the documented cases, and human usability and real API validation remain outstanding. Use only synthetic data.
