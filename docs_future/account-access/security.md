# Security

## Threats

### Public …

× - [password-guess] An attacker tries passwords against an email.
×   - Accepted: as many tries as requests, without limit, against
×     passwords of at least 8 characters.
- [password-guess] An attacker tries passwords against an email.
  - Mitigated: password sign-in pauses for an email after 10 wrong
    passwords in 15 minutes; the code still signs its user in.
    - /core/operations/sign-in/paused
  - Accepted: 10 tries every 15 minutes for each email, against
    passwords of at least 8 characters.
- [login-csrf] Another site signs a browser in as the attacker.
  - Mitigated: the actions refuse requests from other sites.
    - /ui/actions/cross-site

### Signed-in …

× - [csrf] Another site makes a signed-in user's browser run an action.
×   - Accepted: any action of the user, from a site of the same
×     registrable domain only: the `session` cookie is `SameSite=Lax`,
×     the framework's default.
- [csrf] Another site makes a signed-in user's browser run an action.
  - Mitigated: the actions refuse requests from other sites.
    - /ui/actions/cross-site

### Browser …

× - [stolen-session] Someone with access to the browser takes over its
×   session.
×   - Mitigated: setting a password signs out the user's other sessions.
×     - /core/operations/set-password/set
×   - Accepted: the user's account, until the session is signed out,
×     unused for 14 days, replaced by a sign-in in that browser, or the
×     user sets a password or deletes their account; and, through a
×     password the attacker sets from the session, until the user sets a
×     password.
- [stolen-session] Someone with access to the browser takes over its
  session.
  - Mitigated: a session opened as on a shared computer ends after 6
    hours, and setting a password signs out the user's other sessions.
    - /core/operations/general/shared-expiry
    - /core/operations/set-password/set
  - Accepted: the user's account, until the session is signed out,
    unused for 14 days, 6 hours old when shared, replaced by a sign-in
    in that browser, or the user sets a password or deletes their
    account; and, through a password the attacker sets from the
    session, until the user sets a password.
