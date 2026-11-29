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
4. Shared computer: /core/model/session, /core/operations/general,
   /core/operations/sign-in (part), /core/operations/sign-in-by-code,
   /core/operations/migrate-sessions,
   /core/ui/sign-in (part), /technical/identifiers-and-security (part),
   /security/threats (part), /scenarios/functional/a-shared-computer.
5. Password pause: /core/model/passwordfailure, /core/model/state,
   /core/operations/initial-state, /core/operations/delete-account,
   /core/operations/sign-in, /core/ui/sign-in, /security/threats (part),
   /scenarios/abuses/a-password-is-guessed.
6. Cross-site actions: /ui/actions, /technical/identifiers-and-security,
   /security/threats.

## Lessons

- 4, 5: tests recognise Sign in by its title through `heading_of`
  (SIGN_IN_TITLE), never by its fields; Sign in's actions are POST
  `/sign-in/email`, `/sign-in/send-code`, `/sign-in/code` and
  `/sign-in`.
- 5: the code tries are serialised by a row lock and the sends by an
  advisory lock per email; the password pause needs the same against
  parallel guesses.
- 4, 5: old AccessLinks exist only as stored data; tests create one
  with `legacy_access_link` (backend/tests/core/conftest.py).
- 4: `page()` gives every template `sign_in_email` from the URL; Sign
  in's `_email` signal starts from it, so a new field of the email step
  can use the same path.

## For the human

- CLAUDE.md: also search the tests by the markup they use to recognise
  a screen (e.g. an input's type), next to the rule on visible text.
- security.md: add the member's email in the invitation link's query
  string (history, logs, Referer) as a threat.
- security.md: add that an old sign-in link reveals its user's email on
  Access link as a threat; consider purging the old access_link rows.
