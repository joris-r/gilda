# Backlog

When lists are empty, write "Nothing To Report".

## Real use feedback

- Nothing To Report

### Later (Real use feedback)

- on large screen, information density too low on schedule (by F.)
- a page for user preference, move some menu action into. List local name and let's edit them.
- sharing of user planning for google agenda or similar (by T.)
- Backend: send emails off the event loop (e.g. `anyio.to_thread`), so a slow mail server does not block every other request.
- send a recal email the day before, activated in preferences (by F.) (needs an external scheduler: the idle app is stopped)
- Planning period: email every member when a new period opens, with a link to the schedule. (by J.)
- A member can leave an association by themselves: today only a manager can remove them, or they delete their account.
- Audit the screens with a screen reader and the axe tool, and fix what it finds (e.g. a heading on every screen, occurrence labels that say a registration is cancelled).
- Drop AccessLink (model, Look up access link, the email filled on Access link) once no old sign-in link is in use; Access link then shows only its notice.
  
## Fixes

What the software gets wrong today, against the specification or the user.

- After a deploy, browsers keep the old CSS and JS: give static file URLs a content fingerprint.
- Slots and closures: their dialogs say registrations become obsolete from today on, but past ones do too, and the Schedule then shows last week's as obsolete.
- Specification: remove the shared rule `[one-at-a-time]` of core's operations and its uses in Add member, Set local name and Change display name; it comes from a test need, not from the functional specification.
- Specification: make three statements of `docs/api.md` exact, `[cookie-set]`, `[compressed]` and `[request]` of Use session: the first page after a sign-in by code sets the cookie again, short answers and Not found are not compressed, and Not found does not check the session.
  
## Security

- Request body size: cap it (the app sets no limit today; check the reverse proxy too), so a huge request is refused before it is read.
- Account deletion: ask for the password, or a code by email without one, so a stolen session cannot delete the account.
- Association deletion: archive first and erase after a delay, so a manager's mistake or a stolen session can be undone.


## Dependencies

- Backend: refused actions answer a real error status instead of 200 (needs a patched Datastar).
- Backend: replace Advanced Alchemy's deprecated repository `list()` (removed in 2.0.0) by `get_many`, then narrow the warning filter of `pyproject.toml` to the library's import-time warnings.
- Tooling: pin the Mailpit image in `compose.yaml` (`latest` today), so a Mailpit change stops breaking the email helpers unannounced (see deps_feedback/mailpit-01-test-quirks/).
- Tooling: audit the dependencies for known vulnerabilities in `make lint`.

### Later (Dependencies)

- Sessions: drop the `SessionBackend` subclass once Litestar saves only changed sessions and can renew the session ID (see deps_feedback/litestar-01-session-stale-save/).
- End-to-end: return to TypeScript 7 once typescript-eslint supports it (see deps_feedback/typescript-eslint-01-ts7/).
- Frontend: write `retry: 'never'` instead of `retryMaxCount: 0` on the Datastar actions and in the lint script, once Datastar signals a network failure with it (see deps_feedback/datastar-04-never-no-failure-event/).

## Code and tooling

- local name refactoring: make it non-optional, then use index to fix concurency instead of lock