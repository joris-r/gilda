# Security

## Boundaries

× - Inbox: the email inbox, which receives the confirmation, reset and
×   access links, for whoever can read it.
- Inbox: the email inbox, which receives the sign-in codes and the
  invitations, for whoever can read it.

## Threats

### Public

× - [enumeration] Someone who knows an email learns whether it has an
×   account.
×   - Accepted: signing up with the email tells whether it has an
×     account with a password, and, invitation only, whether it is a
×     user's; signing in and the requests for an email answer the same,
×     but sooner when there is no password to check or no email to send.
- [enumeration] Someone who knows an email learns whether it has an
  account.
  - Accepted: Sign in tells whether it has an account, with or without
    a password, and, invitation only, whether it may create one.
× - [password-guess] An attacker tries passwords against an email.
×   - Accepted: as many tries as requests, without limit, against
×     passwords of at least 8 characters.
- [password-guess] An attacker tries passwords against an email.
  - Mitigated: password sign-in pauses for an email after 10 wrong
    passwords in 15 minutes; the code still signs its user in.
    - /core/operations/sign-in/paused
  - Accepted: 10 tries every 15 minutes for each email, against
    passwords of at least 8 characters.
- [code-guess] An attacker tries sign-in codes against an email.
  - Mitigated: a code lasts 30 minutes and 5 wrong tries, and an email
    gets at most 5 codes an hour.
    - /core/operations/sign-in-by-code/invalid
    - /core/operations/request-sign-in-code/too-many
  - Accepted: 25 tries an hour for each email, against a million codes.
× - [link-swap] An attacker's access link, opened by a victim, signs the
×   victim in as the attacker.
×   - Accepted: the victim acts as the attacker, who sees what the victim
×     enters, until the victim signs out.
× - [claim-takeover] An attacker who knows the email of a member added
×   by a manager, and verified, creates an account with it and signs in
×   as that member.
×   - Accepted: the member's account, memberships and roles included,
×     for as long as the attacker uses the session, until the member sets
×     a password; a password reset alone does not end it.
- [claim-takeover] An attacker who knows the email of a member added
  by a manager signs in as that member.
  - Mitigated: an account without a password is reached only with a
    code sent to its email, and a password is set only once signed in;
    a member who signs in by code and sets a password replaces one set
    by another, and signs out the other's sessions.
    - /core/operations/sign-in-by-code
    - /core/operations/set-password/set
    - /core/model/user/verified-password
    - /core/operations/migrate-accounts/unverified
× - [flood] An attacker floods the public requests that send emails.
×   - Accepted: one email per request, without limit: by sign-up, to an
×     address without a password, only a user's or the superuser's when
×     invitation only; by the other requests, to a user's address.
- [flood] An attacker floods the public requests that send emails.
  - Mitigated: an email gets at most 5 codes an hour.
    - /core/operations/request-sign-in-code/too-many
  - Accepted: 5 emails an hour to each address, without limit on the
    addresses; only to a user's or the superuser's when invitation
    only.
- [login-csrf] Another site signs a browser in as the attacker.
  - Mitigated: the actions refuse requests from other sites.
    - /ui/actions/cross-site

### Signed-in

× - [csrf] Another site makes a signed-in user's browser run an action.
×   - Accepted: any action of the user, from a site of the same
×     registrable domain only: the `session` cookie is `SameSite=Lax`,
×     the framework's default.
- [csrf] Another site makes a signed-in user's browser run an action.
  - Mitigated: the actions refuse requests from other sites.
    - /ui/actions/cross-site

### Association

× - [former-member] A removed member keeps reaching the association with
×   their session or access link.
- [former-member] A removed member keeps reaching the association with
  their session.
× - [flood-access-links] A manager floods the access-link emails.
- [flood-invitations] A manager floods the invitation emails.
  - Accepted: one email per request, without limit, to the members of …
    their associations. …

### Inbox

× - [inbox-link] Someone with access to the inbox uses a link from it.
×   - Mitigated: the confirmation and reset links expire, and the access
×     link can be revoked by its user or a manager.
×     - /core/operations/create-account/confirmation
×     - /core/operations/request-password-reset/sent
×     - /core/operations/revoke-my-access-link/revoked
×     - /core/operations/revoke-access-link
×   - Accepted: the user's account, through the access link until it is
×     revoked, and through the session that an unexpired confirmation or
×     reset link opens; the reset link, or any of these sessions, also
×     sets a password, which gives access until the user sets one.
- [inbox-code] Someone with access to the inbox signs in with a code
  from it.
  - Mitigated: a code lasts 30 minutes and one sign-in, and an
    invitation signs no one in.
    - /core/operations/request-sign-in-code/sent
    - /core/operations/sign-in-by-code/signed-in
    - /core/ui/access/signed-out
  - Accepted: the user's account, by asking for a code while reading
    the inbox, until the session ends as
    /security/threats/stolen-session says.

### Browser

× - [stolen-session] Someone with access to the browser takes over its
×   session, even after a password reset.
×   - Mitigated: setting a password signs out the user's other sessions.
×     - /core/operations/set-password/set
×   - Accepted: the user's account, until the session is signed out,
×     unused for 14 days, replaced by a sign-in in that browser, or its
×     access link revoked, or the user sets a password or deletes their
×     account; and, through a password the attacker sets from the
×     session, until the user sets a password.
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

### Database

×   - Accepted: the password hashes, to guess offline, against Argon2
×     and passwords of at least 8 characters; everything else, the
×     session ids and tokens included, stored in clear: with them it
×     acts as each user with a live session, access link or unexpired
×     token, and reads each shared schedule.
  - Accepted: the password hashes, to guess offline, against Argon2
    and passwords of at least 8 characters; everything else, the
    session ids and codes included, stored in clear: with them it acts
    as each user with a live session or unexpired code, and reads each
    shared schedule.
