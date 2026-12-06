# Backlog

## Real use feedback

- pre-filling in slot creation is painful. Better: initally 9:00-10:00, when start change (+X:+Y) move end by the same amount, on new dialog : repeat previous value (by J.)
- sharing of user planning for google agenda or similar (by T.)

### UX

- Sign in: focus the field to type at each step: email on opening and after "Change", password, code (display name first for a new account).
- Dialogs: a form dialog focuses its first field, not the close button; a confirmation focuses Cancel, so Enter does not confirm a deletion.
- on large screen, information density too low on schedule (by F.)
- keep normal color on non empty slot after end of planning period (by J.)
- a page for user preference, move some menu action into. List local name and let's edit them.

### Email and notification

- send a recal email the day before, activated in preferences (by F.)
- Planning period: email every member when a new period opens, with a link to the schedule. (by J.)

## Fixes

What the software gets wrong today, against the specification or the user.

- Nothing To Report

## Security

- Rate limit the actions that build up to 520 weeks per request (More weeks, Sign up, Confirm and Cancel registration, public `POST /shared/{token}/weeks`); a lower maximum of weeks would also help.
- Abuse scenarios: one per accepted threat whose fix waits in this backlog, showing the risk now and turning into a regression test with the fix.
- Request body size: cap it (the app sets no limit today; check the reverse proxy too), so a huge request is refused before it is read.
- Association deletion: archive first and erase after a delay, so a manager's mistake or a stolen session can be undone.
- security.md: add password spraying (one common password tried against many emails, which the per-email limit misses) as a threat, and rule it.
- security.md: add, as accepted, the compression side channel (BREACH) on Settings, where a volunteer's stored name and the share link share a gzipped page.
- Names: two simultaneous "Add a member" requests with the same name in one association can both pass; a lock per association, or a unique index on lower(member name), would keep /core/model/membership/distinct-names.

## Accessibility

- Audit the screens with a screen reader and the axe tool, and fix what it finds (e.g. a heading on every screen, occurrence labels that say a registration is cancelled).

## Dependencies

- Backend: replace Advanced Alchemy's deprecated repository `list()` (removed in 2.0.0) by `get_many`, then narrow the warning filter of `pyproject.toml` to the library's import-time warnings.
- Tooling: pin the Mailpit image in `compose.yaml` (`latest` today), so a Mailpit change stops breaking the email helpers unannounced (see deps_feedback/mailpit-01-test-quirks/).
- Sessions: drop the `SessionBackend` subclass once Litestar saves only changed sessions and can renew the session ID (see deps_feedback/litestar-01-session-stale-save/).
- End-to-end: return to TypeScript 7 once typescript-eslint supports it (see deps_feedback/typescript-eslint-01-ts7/).
- Frontend: write `retry: 'never'` instead of `retryMaxCount: 0` on the Datastar actions and in the lint script, once Datastar signals a network failure with it (see deps_feedback/datastar-04-never-no-failure-event/).

## Code and tooling

- Backend: a refused Datastar action answers 200, which Advanced Alchemy's autocommit commits, so each handler rolls back by hand; roll back in one place, or check it.
- Frontend: reset `$_failed` once when a dialog opens (a shared macro or a `toggle` listener) instead of in each opener (six had forgotten it); remove the layout's now unused `after_error` block.
- Cleanup: purge regularly the expired sessions (Advanced Alchemy's `delete_expired`), the expired sign-in codes, and the code sends and password failures older than their window.
- End-to-end: run the suite on Firefox and WebKit too; the menu and dialog rely on `popover`, `commandfor` and CSS anchor positioning.
- End-to-end: type-aware ESLint (`no-floating-promises`) to catch a missing await on a Playwright action.
- End-to-end: the Members' preferences tests of Schedule settings wait for the save before reloading, as My availability does (`tests-only`).
- Remove `_one_line()` from `planning/pages.py`, now that `shown()` rebuilds patches (`code-only`).
- Tests read action responses through `patched()` and the page readers, not raw `in shown()` / `unescape(page)` text (`tests-only`).
- Defensive guards no specified path reaches (core/planning/home re-checks, 'Give a name or a slug.', 'Give both from and to, or neither.', preference refusals, registration back to proposed, take-over error without the flag): keep or remove as dead code.
- Register: settle a `replacing` registration of another association (today ignored, not refused).
- Settle whether an unknown user id is malformed or not a member, and fix the variants of the Register not-member test.
- Name the screens shown as "Slots" and "Association" so in the specification (sections "Schedule settings" and "Members", their mockups and test citations), and their URLs (`/settings`, `/members`) too.
- Backend suite over its 3-minute budget (2m53 to 3m13 for 1495 tests): the [shared-expiry] table test builds one world per action (about 25 s), and the ten slowest tests are planning tests at about 5 s each; share the table's worlds, speed up the slowest planning tests, or raise the budget.
- Backend tests: find what keeps a worker's `server` fixture from shutting down at the end of a run (its event loop waits forever; the stall at 98-99 %, now 60 s and a false failure on the worker's last test).
- Backend tests: read the sent emails from an in-memory recorder instead of Mailpit, a few tests keeping real SMTP; Mailpit searches under load time out (`ReadTimeout` in `email_count`) and every sign-up waits on them (changes `technical.md`).
- Backend: a rare 500 in `test_share_link.py` (TestSharedWeeksAgain, a link that is gone, "replaced") during a full run; find its cause.
- Backend tests: rare 500 on `/sign-out` in `test_a_session_signed_out_while_an_action_of_it_runs_stays_deleted[delete account]` under load (2 of 7 full runs on worker gw7; never alone); it leaves the held request pending, which stalls the worker's `server` teardown (60 s timeout on its last test). Log the app's exceptions in tests to get the traceback.
- `CLAUDE.md`, "Writing tests": on My associations a registration's list item sits inside its association's; a test matches the innermost one.
- `CLAUDE.md`, "Changing what a screen shows": also search the tests by the readers that compare a whole line or its end (e.g. `.lines`, `endswith`), as such a test breaks when text is added to the line without citing its path.
- `CLAUDE.md`: a full run that passed on the same code and tests stands for the next hand-over or exit commit, instead of running again.
- End-to-end: hash passwords with Argon2 at its minimal cost in the end-to-end app, as the backend tests do, for more time to spare under load.
- Drop AccessLink (model, Look up access link, the email filled on Access link) once no old sign-in link is in use; Access link then shows only its notice.
- `technical.md`: the header logo line says only its dot changes in dark mode; its ring does too.
