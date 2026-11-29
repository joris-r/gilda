# Account access

One way in, by email first: a user signs in with a 6-digit code sent to
their email, or with a password if they chose one; an unknown email
creates its account with a code. It replaces Create an account, the
confirmation, the password reset and the lasting sign-in links; a
manager sends an invitation instead. A shared computer gets short
sessions, and the account threats are closed.

A section whose lines are all removed leaves `docs/` with its
heading. The mockups of `_design/` replace those of `docs/_design/`;
`access-link.html`, `confirm-email.html`, `create-an-account.html`,
`forgot-password.html`, `reset-password.html` and `sign-in-link.html`
leave `docs/_design/` with the increment that removes their section.

## Outline

1. Set a password done.
2. Sign-in code done.
3. Invitations done.
4. Shared computer done.
5. Password pause done.
6. Cross-site actions: /ui/actions, /technical/identifiers-and-security,
   /security/threats.

## Lessons

- 6: the e2e server (backend/tests/e2e_app.py) shifts its clock per
  request by the `X-Test-Clock-Shift` header, in seconds.
- 6: the `session` cookie is built in `SessionBackend._cookie`
  (backend/src/gilda/core/sessions.py); a shared session's cookie has
  no Max-Age.
- 6: some backend tests post with their own httpx.AsyncClient rather
  than the test client (`sign_in_together` in test_password_pause.py,
  `hold` in test_session_in_flight.py); they must send what the
  cross-site rule requires.

## For the human

- CLAUDE.md: also search the tests by the markup they use to recognise
  a screen (e.g. an input's type) and by the routes they post to
  directly (e.g. `/sign-in`), next to the rule on visible text.
- security.md: add the member's email in the invitation link's query
  string (history, logs, Referer) as a threat.
- security.md: add that an old sign-in link reveals its user's email on
  Access link as a threat; consider purging the old access_link rows.
- Backend suite over its 3-minute budget (3m06): share the worlds of
  the [shared-expiry] table test, or raise the budget.
- e2e: flaky under load, twice in this feature (Members/Changed
  identifier timeouts, then errors-once `actionsEnded`): investigate
  the 5 s waits.
