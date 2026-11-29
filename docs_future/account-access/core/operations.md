# Operations

## General

- [stays-deleted] A deleted session is never stored again, not even …
  by a request made with it before its deletion. …
- [shared-expiry] A shared session is deleted 6 hours after its
  `created_at`; a request made with it then is signed out.

## Initial state

× - [empty] No user, code, code send, link, session, association or
×   membership; the configuration as the environment gives it.
- [empty] No user, code, code send, password failure, link, session,
  association or membership; the configuration as the environment
  gives it.

## Sign in by code

- `display_name: optional string` …
- `shared: boolean`

## Delete account

× - [deleted] The user's `deleted_at` is set to now, their email and
×   password to none, the SignInCode and the SignInCodeSends of their
×   email, their AccessLink and their sessions deleted, and each of their
×   memberships ends.
- [deleted] The user's `deleted_at` is set to now, their email and
  password to none, the SignInCode and the SignInCodeSends of their
  email, their PasswordFailures, their AccessLink and their sessions
  deleted, and each of their memberships ends.

## Sign in

- `password: string` …
- `shared: boolean`
× - [wrong] Email of no user, or of a user without a password, or wrong
×   password: refused, the same way in every case.
1. [paused] 10 PasswordFailures of the user with this email in the
   last 15 minutes: refused.
2. [wrong] Email of no user, or of a user without a password, or wrong
   password: refused, the same way in every case; with a wrong
   password, a PasswordFailure of the user, at now, is stored.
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
×   `/access?token=<token>`, in the language of /ui/language/emails.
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
×   /ui/language/emails set by the user's request, as
×   /core/operations/request-access-link/same.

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

## Migrate sessions

Trigger: once, when sessions gain `shared` and `created_at`.

Cases:
- [existing] Each stored session is not shared, and created now.
