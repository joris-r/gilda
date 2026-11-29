# Operations

## General

× - [refused] A refused operation changes nothing.
- [refused] A refused operation changes nothing, but what its case
  says.
- [stays-deleted] A deleted session is never stored again, not even …
  by a request made with it before its deletion. …
- [shared-expiry] A shared session is deleted 6 hours after its
  `created_at`; a request made with it then is signed out.

## Initial state

× - [empty] No user, token, link, session, association or membership;
- [empty] No user, code, code send, password failure, link, session,
  association or membership;

## Create account

× Inputs:
× - `display_name: string`
× - `email: string`
× - `password: string`

× Cases:
× 1. [short-password] Password of fewer than 8 characters: refused.
× 2. [not-invited] No user has this email, `invitation_only`, and the
×    email is not the superuser's: refused.
× 3. [exists] A user with a password has this email: refused.
× 4. [not-sent] The email of /core/operations/create-account/confirmation
×    cannot be sent: refused.
× 5. [created] No user has this email: a user is stored with the display
×    name, email and password, email not verified, not deleted, not
×    signed in.
× 6. [claimed] Otherwise, a user without a password has this email: that
×    user gets the password and the display name, and keeps their
×    memberships.

× Then:
× - [confirmation] After /core/operations/create-account/created or
×   /core/operations/create-account/claimed: an EmailVerificationToken
×   expiring 24 hours later is stored for the user, replacing their
×   previous one, and /contents/confirmation-email is sent to them with
×   a link to `/verify-email?token=<token>`.
×   - [language] The email is in the interface's language, as
×     /ui/language/emails.

## Confirm email

× Inputs:
× - `token: string`

× Cases:
× - [invalid] Token of no EmailVerificationToken, or of an expired one:
×   refused.

× Then:
× - [confirmed] After no refusal:
×   - the user's `email_verified_at` is set to now, and the token
×     deleted;
×   - the user is signed in, as /core/operations/sign-in/new-session.

## Resend confirmation

× Inputs:
× - `email: string`

× Cases:
× - [resent] A user with this email exists and `email_verified_at` is
×   none: an email is sent as
×   /core/operations/create-account/confirmation, in the language of
×   /core/operations/create-account/language.
×   - [answer] It succeeds also when the email cannot be sent.
× - [ignored] Otherwise: nothing is sent.

## Request password reset

× Inputs:
× - `email: string`

× Cases:
× - [sent] A user with this email has a password: a PasswordResetToken
×   expiring 1 hour later is stored for them, replacing their previous
×   one, and /contents/password-reset-email is sent to them with a link
×   to `/reset-password?token=<token>`, in the language of
×   /core/operations/create-account/language.
×   - [answer] It succeeds also when the email cannot be sent.
× - [ignored] Otherwise: nothing is sent.

## Check reset token

× Whether a reset link can still be used.

× Inputs:
× - `token: string`

× Cases:
× - [valid] Token of a PasswordResetToken that is not expired: answers
×   valid.
× - [invalid] Otherwise: answers invalid.

## Reset password

× Inputs:
× - `token: string`
× - `password: string`

× Cases:
× 1. [short-password] Password of fewer than 8 characters: refused.
× 2. [invalid] Token of no PasswordResetToken, or of an expired one:
×    refused.

× Then:
× - [reset] After no refusal:
×   - the user's password is replaced, their `email_verified_at` set to
×     now if none, and the token deleted;
×   - the user is signed in, as /core/operations/sign-in/new-session;
×     their other sessions stay.

## Look up email

Inputs:
- `email: string`

Cases:
- [password] A user with this email has a password: answers that it
  has an account with a password.
- [no-password] A user with this email has no password: answers that
  it has an account without one.
- [open] No user has this email, and `invitation_only` is false or the
  email is the superuser's: answers that it can create an account.
- [not-invited] Otherwise: answers that it is not invited.

## Request sign-in code

Inputs:
- `email: string`

Cases:
1. [not-invited] /core/operations/look-up-email/not-invited would
   answer: refused.
2. [too-many] 5 SignInCodeSends with this email, the same as for
   /core/model/user/email, were sent in the last hour: refused.
3. [not-sent] The email of /core/operations/request-sign-in-code/sent
   cannot be sent: refused.
4. [sent] Otherwise: a SignInCode for the email, with a random code,
   expiring 30 minutes later, without wrong tries, is stored, replacing
   the email's previous one; a SignInCodeSend with the email, sent now,
   is stored; /contents/sign-in-code-email is sent to the email with
   the code, in the language of /ui/language/emails.

## Sign in by code

Inputs:
- `email: string`
- `code: string`
- `display_name: optional string`
- `shared: boolean`

Cases:
1. [invalid] No SignInCode has this email, or it is expired, or it has
   5 wrong tries: refused.
2. [wrong] The code is not the SignInCode's: refused; the SignInCode's
   wrong tries grow by one.
3. [not-invited] No user has this email, and
   /core/operations/look-up-email/not-invited would answer: refused.
4. [no-name] No user has this email, and no display name is given:
   refused.
5. [created] No user has this email: a user is stored with the display
   name and the email, email verified now, without a password, not
   deleted.
6. [existing] Otherwise: the user with this email gets
   `email_verified_at` set to now, if none.

Then:
- [signed-in] After /core/operations/sign-in-by-code/created or
  /core/operations/sign-in-by-code/existing:
  - the SignInCode is deleted;
  - the user is signed in, as /core/operations/sign-in/new-session;
  - [first] it returns whether this is the user's first sign-in: the
    user was created, or their `email_verified_at` was none;
  - [has-password] it returns whether the user has a password.

## Set password

Inputs:
- `user: /core/model/user`
- `password: string`

Cases:
- [short-password] Password of fewer than 8 characters: refused.

Then:
- [set] After no refusal: the user's password is the one given, and
  their sessions other than the request's are deleted.

## Delete account

× - [deleted] The user's `deleted_at` is set to now, their email and
×   password to none, their tokens, AccessLink and sessions deleted, and
- [deleted] The user's `deleted_at` is set to now, their email and
  password to none, the SignInCode and the SignInCodeSends of their
  email, their PasswordFailures, their AccessLink and their sessions
  deleted, and
  each of their memberships ends. …

## Sign in

Inputs:
- `password: string` …
- `shared: boolean`

Cases:
× - [wrong] Email of no user, of a user without a password or whose
×   `email_verified_at` is none, or wrong password: refused, the same
×   way in every case.
1. [paused] 10 PasswordFailures of the user with this email in the
   last 15 minutes: refused.
2. [wrong] Email of no user, or of a user without a password, or wrong
   password: refused, the same way in every case; with a wrong
   password, a PasswordFailure of the user, at now, is stored.

Then:
- [signed-in] After no refusal: the user is signed in. …
× - [new-session] A session without access link is stored for the
×   user, with an id no session has; the `session` cookie set holds
- [new-session] A session is stored for the user, created now,
  shared as the input `shared` says, with an id no session has; the
  `session` cookie set holds
  it, and the session the request came with, if any, is deleted. …

## Request access link

× Inputs:
× - `email: string`

× Cases:
× - [sent] A user with this email exists, with or without a password:
×   /contents/sign-in-link-email is sent to them with their AccessLink,
×   stored, if they have none and the email can be sent, as a link to
×   `/access?token=<token>`, in the language of
×   /core/operations/create-account/language.
×   - [same] A user who already has an AccessLink is sent the same
×     link.
×   - [answer] It succeeds also when the email cannot be sent.
×   - [unsent] When the email cannot be sent, a user who had no
×     AccessLink still has none.
× - [ignored] Otherwise: nothing is sent.

## Sign in by access link

× Inputs:
× - `token: string`

× Cases:
× - [invalid] Token of no AccessLink: refused.

× Then:
× - [signed-in] After no refusal:
×   - the user's `email_verified_at` is set to now if none;
×   - the user is signed in, as /core/operations/sign-in/new-session,
×     the session's access link being this one; the link stays.

## Revoke my access link

× Inputs:
× - `user: /core/model/user`

× Cases:
× - [revoked] The user has an AccessLink: it is deleted, with the
×   sessions it opened.
× - [none] The user has no AccessLink: nothing changes; returns that
×   there was none.

## Look up access link

Inputs:
- `token: string`

Cases:
- [known] Token of an AccessLink: returns the email of its user.
- [unknown] Otherwise: returns none.

## Send access link

× Inputs:
× - `user: /core/model/user`
× - `association: /core/model/association`
× - `member: /core/model/user`

× Cases:
× 1. [manager] /core/operations/general/manager applies.
× 2. [not-member] /core/operations/general/not-member applies.
× 3. [not-sent] The email cannot be sent: refused.

× Then:
× - [sent] After no refusal: the member is sent the email of
×   /core/operations/request-access-link/sent, in the language of
×   /core/operations/create-account/language set by the user's
×   request, as /core/operations/request-access-link/same.

## Revoke access link

× Inputs:
× - `user: /core/model/user`
× - `association: /core/model/association`
× - `member: /core/model/user`

× Cases:
× 1. [manager] /core/operations/general/manager applies.
× 2. [not-member] /core/operations/general/not-member applies.

× Then:
× - [revoked] After no refusal, the member having an AccessLink: it is
×   revoked, as /core/operations/revoke-my-access-link/revoked, in every
×   association they belong to.
× - [none] After no refusal, the member having no AccessLink: nothing
×   changes; returns that there was none.

## Send invitation

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `member: /core/model/user`

Cases:
1. [manager] /core/operations/general/manager applies.
2. [not-member] /core/operations/general/not-member applies.
3. [not-sent] The email cannot be sent: refused.

Then:
- [sent] After no refusal: /contents/invitation-email is sent to the
  member, with the association's name and a link to
  `/association/<slug>?email=<email>`, its slug and the member's
  email, in the language of /ui/language/emails set by the user's
  request.

## Migrate accounts

Trigger: once, when sign-in codes replace the confirmation, reset and
sign-in links.

Cases:
- [unverified] Each user whose `email_verified_at` is none loses their
  password.
- [tokens] The pending email confirmations and password resets are
  erased.
- [sessions] The sessions of each user whose `email_verified_at` is
  none are deleted.

## Migrate sessions

Trigger: once, when sessions gain `shared` and `created_at`.

Cases:
- [existing] Each stored session is not shared, and created now.
