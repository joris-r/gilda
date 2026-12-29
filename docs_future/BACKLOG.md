# Backlog

When lists are empty, write "Nothing To Report".

## Real use feedback

- Nothing To Report

### Later (Real use feedback)

- do not count signup in planning period on registration dialog for a date outside of the period (by J.)
- on large screen, information density too low on schedule (by F.)
- a page for user preference, move some menu action into. List local name and let's edit them.
- sharing of user planning for google agenda or similar (by T.)
- send a recal email the day before, activated in preferences (by F.) (needs an external scheduler: the idle app is stopped)
- Planning period: email every member when a new period opens, with a link to the schedule. (by J.)
- A member can leave an association by themselves: today only a manager can remove them, or they delete their account.
- Audit the screens with a screen reader and the axe tool, and fix what it finds (e.g. a heading on every screen, occurrence labels that say a registration is cancelled).
  
## Fixes

What the software gets wrong today, against the specification or the user.

- An association's old identifier, given to another one: a page of the first still open acts on the second, "Delete" included. To do first.
- After a deploy, browsers keep the old CSS and JS: give static file URLs a content fingerprint.
- Slots and closures: their dialogs say registrations become obsolete from today on, but past ones do too, and the Schedule then shows last week's as obsolete.
- To do soon, as one group:
  - "Change my name", opened again without reloading, shows the old name, and "Save" puts it back.
  - A closure's label made only of invisible characters is accepted, and the spaces around it count in its length.
  - A time followed by a line break, in a forged request, gives an error 500; an email followed by one is accepted.
  - Two managers demoting or removing each other at the same moment could leave none: suspected, confirm it by a test first; if confirmed, also write the fix as a protocol, for the invariant that an association with a membership has a manager.
- Slots: "Link copied." and another message of success can show together.
- Delete my account: the user's other sessions stay stored until they expire, though they no longer sign anyone in.
- Slots: a manager demoted while the page is open cannot save their own preference there.
- Display: without an answer, the error shows below the panel on Sign in and New association, and touches "+ New association"; the dialogs of the user menu have smaller text than their mockups, and the password one a gap when it opens after a sign-in by code; on a narrow screen, the Schedule's menu must touch the edges, as its look rule says.
- Specification, corrections:
  - `docs/core/outbound.md`: add `Delivery:`, what becomes of an email in progress when the server stops, e.g. it is lost.
- "Change my name": the page keeps showing the old name (Association, Members' preferences, Schedule, My associations) until it reloads; the specification is to change too.
- "Change my name" or the password dialog, closed before its answer: the user menu may keep the old name, or "Set a password" (rare).
- Schedule: the menu of an occurrence, closed and opened again before a sign-up is answered, may still offer "Sign up" (rare).
- Slots: "+ Create a share link", on a page loaded before another manager created one, replaces that link without asking.
- My associations: "OK" on an obsolete registration cancels it even when its slot was restored since the page loaded.
- My availability: an absence whose answer was lost, sent again, never asks about the registrations it covers.
- Schedule: "Confirm" on a proposal cancelled meanwhile fails every time, until a reload.
- Share link: once the last member of an association deletes their account, its link still shows the Schedule and nobody can revoke it.
- Answers that arrive in another order (rare): an older Schedule, preference or list of My associations shows until a reload, and Sign in may name another email than the one the code went to.
- Sign in, "Add a member": a malformed email or a blank name gives "Something went wrong. Try again.", which does not say what to correct.
- Sign in and the password dialog, code step: say what to do if no email comes, e.g. "Nothing received? Check your spam, or send a new code."; the local sendmail queues an email at once, so the server rarely learns that it failed.
- `SUPERUSER_EMAIL` that is not an email: say what happens (today, it matches nobody).
- A button that waits, two rare cases: on Sign in, the late answer of "Sign in" with a password enables "Sign in" with a code, sent since (`web/static/page.js`: act only for the request that ended); and no test clicks "More weeks" while the Schedule loads again at a change of day.
- Password dialog: on a page loaded without a password, once another tab has set one, "Send me a code" emails a code, but the dialog then asks for the current password (rare; found by reading, confirm it by a test first).
  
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

- Names of members: keep them unique in an association by an index, in place of the locks.
- Tests: put the 14 days of a session on the application's clock, to test them, and that each request renews them (`docs/common/technical.md` names them as an exception, to change too).
- Tests: the password dialog, opened again after a code was sent from the same page, shows the code step (/core/ui/dialog-password/proof).
- Tests: a request from another site is refused with 403, each condition alone; today only a status below 500 is checked, both conditions together.
- Comments: 15 cite old rule numbers (R4, R28…) that `docs/` no longer has; cite the path of the statement, or remove them. Not those of the released migration.
- Tests: two sign-ups of the same member for the same occurrence, sent at the same moment, both succeed and leave one registration (/planning/operations/register/held).

## Documentation

- `docs/core/api-server.md`, `viewer`: only an action gives the user its page was loaded for; the code reads the header when a page opens too. Say so in `docs/`.
- Write `docs/core/protocols.md`, for the rules on requests at the same moment that only the locks of `backend/src/gilda/core/services.py` hold: names stay distinct (/core/model/membership/distinct-names, `_serialize`), and at most 5 sign-in codes an hour for an email (`request_code`). Decide first "Names of members: keep them unique by an index" (Code and tooling), as the protocol states the technique.
