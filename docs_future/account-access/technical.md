# Technical

## Identifiers and security

× - Sessions are server-side, stored in PostgreSQL; the browser keeps
×   only a session identifier, in an `HttpOnly` cookie.
- Sessions are server-side, stored in PostgreSQL; the browser keeps
  only a session identifier, in an `HttpOnly`, `Secure` and
  `SameSite=Lax` cookie.
  - A response stores its session, and sets the cookie, only when its …
    request changed the session. …
  - The 6 hours of a shared session follow the application's …
- An action refuses a request without Datastar's `Datastar-Request`
  header, or with a body that is not of type `application/json`.
