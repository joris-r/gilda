# Gilda: api

Part:
- /common/technical/server

Default inputs:
- `session: optional /core/model/session`: the one whose `id` is in the
  `session` cookie, as /api/use-session leaves it; none otherwise.
- `user: /core/model/user`: `session.user`; without a session, the
  request is signed out.
- `config: /core/model/configuration`: from `SUPERUSER_EMAIL` and
  `INVITATION_ONLY`.
- `now: time`: the time of the request.

Format:
- [action] An action is any request but the opening of a page or of a
  static file.
- [cookie] The browser keeps only the `id` of its session, in the
  `session` cookie, `HttpOnly`, `Secure` and `SameSite=Lax`. It lasts
  until the browser closes when the session is shared, a year otherwise.
- [cookie-set] An answer sets the `session` cookie only when its
  operation changed the session; /core/operations/use-session alone sets
  none.
- [trimmed] A name, a note or a label goes through `trim` before its type
  is checked.
- [lower-case] An email, `SUPERUSER_EMAIL` included, goes through
  `normal-email` before its type is checked.
- [ids] An entity is given by its id, an association by the slug in the
  URL of the request. One that names nothing, whatever its form, is of
  its type when a case of the operation answers it.
- [compressed] An answer is gzip-compressed when the browser accepts it.
- [logged] An error that no case nor `Invalid:` answers is logged with its
  traceback, one of the purge included; a refusal or a page not found logs
  none.

Invalid:
1. [cross-site] When an action has no `Datastar-Request` header, or a body
   whose type is not `application/json`: 403.
2. [signed-out] When an action whose operation takes `user`, or a `session`
   that is not optional, is signed out: the page goes to `/`.
3. [malformed] When an input is missing or not of its type, and the event
   has no outcome of `Invalid:` for it: refused, as the page shows an
   answer that did not come.

## Use session

Trigger:
- [request] Every request with a `session` cookie, before anything else.

Runs:
- /core/operations/use-session

With:
- `id`: from the `session` cookie

Answers:
- [unknown], [ended] The request goes on, signed out.
- [used] The request goes on, with `session` and `granted`.

## Purge

Trigger:
- [daily] When the server starts, then every 24 hours, even after a purge
  that failed.

Runs:
- /core/operations/purge

Answers:
- [purged] Nothing.
