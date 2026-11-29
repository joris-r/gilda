# Technical

## Identifiers and security

- Every token and session id is at least 128 bits drawn from a …
  cryptographically secure generator. …
- Every sign-in code is 6 digits drawn from a cryptographically secure
  generator.
× - Sessions are server-side, stored in PostgreSQL; the browser keeps
×   only a session identifier, in an `HttpOnly` cookie.
- Sessions are server-side, stored in PostgreSQL; the browser keeps
  only a session identifier, in an `HttpOnly`, `Secure` and
  `SameSite=Lax` cookie.
  - A response stores its session, and sets the cookie, only when its …
    request changed the session. …
×   - The `session` cookie lasts a year; a stored session expires once
×     unused for 14 days.
  - The `session` cookie of a session that is not shared lasts a year,
    and that of a shared one until the browser closes; a stored session
    expires once unused for 14 days.
  - The 6 hours of a shared session follow the application's clock.
- An action refuses a request without Datastar's `Datastar-Request`
  header, or with a body that is not of type `application/json`.
