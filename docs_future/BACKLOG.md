# Backlog

## Real use feedback

- Planning period: email every member when a new period opens, with a link to the schedule.
- auto scroll on the current day on schedule opening
- improve homepage by seeing more cleary what is coming soon or later 
- pre-filling in slot creation is painful. Better: initally 9:00-10:00, when start change (+X:+Y) move end by the same amount, on new dialog : repeat previous value
- make stand out the user own slot on the schedule (new color?), not sure about that
- sharing of user planning for google agenda or similar
- Sign in: focus the field to type at each step: email on opening and after "Change", password, code (display name first for a new account).
- Dialogs: a form dialog focuses its first field, not the close button; a confirmation focuses Cancel, so Enter does not confirm a deletion.

## Fixes

What the software gets wrong today, against the specification or the user.

- Fix: Add/Edit closure refuse a missing label; Propose refuses a non-string user_id instead of answering 500 (/core/operations/general/malformed); remove the xfail marks.
- Wording: Unknown association's way back says where it leads: "Back to My associations"; mockup too.
- Frontend: one failed signal per dialog, so a dialog's generic error stops also showing in the screen or menu behind it (the move and cancel dialogs of the Occurrence menu).
- Schedule: after "Someone took this slot in the meantime.", the open Occurrence menu shows the occurrence as it now is, instead of keeping "Sign up" (and a manager's names) until it closes.
- Notes: one definition of an empty note (the Occurrence menu says "more than spaces", Set note trims spaces, tabs and line breaks, My availability calls it the empty note).
- Association: refuse a name made only of spaces, at creation and on rename.
- Forms submit natively (GET) if submitted before Datastar starts; a slow network lets a user hit it.

## Security

- Rate limit the actions that build up to 520 weeks per request (More weeks, Sign up, Confirm and Cancel registration, public `POST /shared/{token}/weeks`); a lower maximum of weeks would also help.
- Abuse scenarios: one per accepted threat whose fix waits in this backlog, showing the risk now and turning into a regression test with the fix.
- Association deletion: archive first and erase after a delay, so a manager's mistake or a stolen session can be undone.
- Set password: refuse the most common passwords, from an offline list (10k to 100k entries).
- security.md: add password spraying (one common password tried against many emails, which the per-email limit misses) as a threat, and rule it.
- security.md: add, as accepted, the compression side channel (BREACH) on Settings, where a volunteer's stored name and the share link share a gzipped page.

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
- Remove `_one_line()` from `planning/pages.py`, now that `shown()` rebuilds patches (`code-only`).
- Tests read action responses through `patched()` and the page readers, not raw `in shown()` / `unescape(page)` text (`tests-only`).
- Defensive guards no specified path reaches (core/planning/home re-checks, 'Give a name or a slug.', 'Give both from and to, or neither.', preference refusals, registration back to proposed, take-over error without the flag): keep or remove as dead code.
- Register: settle a `replacing` registration of another association (today ignored, not refused).
- Settle whether an unknown user id is malformed or not a member, and fix the variants of the Register not-member test.
- Name the screens shown as "Slots" and "Association" so in the specification (sections "Schedule settings" and "Members", their mockups and test citations), and their URLs (`/settings`, `/members`) too.
- CLAUDE.md: also search the tests by the markup they use to recognise a screen (e.g. an input's type) and by the routes they post to directly (e.g. `/sign-in`), next to the rule on visible text.
- Backend suite over its 3-minute budget (2m53 to 3m13 for 1495 tests): the [shared-expiry] table test builds one world per action (about 25 s), and the ten slowest tests are planning tests at about 5 s each; share the table's worlds, speed up the slowest planning tests, or raise the budget.
- End-to-end: hash passwords with Argon2 at its minimal cost in the end-to-end app, as the backend tests do, for more time to spare under load.
- Drop AccessLink (model, Look up access link, the email filled on Access link) once no old sign-in link is in use; Access link then shows only its notice.
- CLAUDE.md: to look at a throwaway page with Playwright, put it in `.playwright-mcp/`, serve that folder with one background `http.server` on a free port, and save screenshots there (Playwright refuses `file:` URLs and paths outside the project, and saves a bare file name at the project root).
- `technical.md`: the header logo line says only its dot changes in dark mode; its ring does too.
