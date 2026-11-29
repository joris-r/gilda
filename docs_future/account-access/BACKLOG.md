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
2. Sign-in code: /core/model/user, /core/model/session (part),
   /core/model/emailverificationtoken, /core/model/passwordresettoken, /core/model/signincode,
   /core/model/signincodesend, /core/model/state (part),
   /core/operations/general (part),
   /core/operations/initial-state (part),
   /core/operations/create-account, /core/operations/confirm-email,
   /core/operations/resend-confirmation,
   /core/operations/request-password-reset,
   /core/operations/check-reset-token, /core/operations/reset-password,
   /core/operations/look-up-email,
   /core/operations/request-sign-in-code,
   /core/operations/sign-in-by-code (part),
   /core/operations/delete-account (part),
   /core/operations/sign-in (part),
   /core/operations/request-access-link (part),
   /core/operations/send-access-link (part),
   /core/operations/migrate-accounts, /core/ui/access (part),
   /core/ui/header (part), /core/ui/sign-in (part),
   /core/ui/forgot-password, /core/ui/reset-password,
   /core/ui/create-an-account, /core/ui/confirm-email,
   /contents/confirmation-email, /contents/password-reset-email,
   /contents/sign-in-code-email, /ui/language,
   /technical/identifiers-and-security (part),
   /security/boundaries (part), /security/threats (part),
   /scenarios/functional/a-volunteer-becomes-manager,
   /scenarios/functional/a-forgotten-password,
   /scenarios/functional/a-password-is-chosen,
   /scenarios/abuses/a-members-account-is-claimed.
3. Invitations: /core/model/accesslink, /core/model/session (part),
   /core/operations/request-access-link,
   /core/operations/sign-in-by-access-link,
   /core/operations/revoke-my-access-link,
   /core/operations/look-up-access-link,
   /core/operations/send-access-link,
   /core/operations/revoke-access-link,
   /core/operations/send-invitation, /core/ui/access, /core/ui/header,
   /core/ui/sign-in (part), /core/ui/sign-in-link,
   /core/ui/access-link, /core/ui/members,
   /contents/sign-in-link-email, /contents/invitation-email,
   /security/boundaries, /security/threats (part),
   /scenarios/functional/a-volunteer-signs-in-by-link,
   /scenarios/functional/a-volunteer-is-invited.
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

- 2, 3: signed-in pages hold a hidden password input in the header's
  dialog; a test checking Sign in uses signed_in_as, not a password
  input.
- 2, 3: docs/_design/header.html is intermediate (revoke states plus
  password dialogs); 2 adds the "Not now" variant, 3 replaces it whole
  with the feature's _design/header.html.
