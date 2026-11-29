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
× - [new-session] A session is stored for the user, with an id no
×   session has; the `session` cookie set holds it, and the session the
×   request came with, if any, is deleted.
- [new-session] A session is stored for the user, created now,
  shared as the input `shared` says, with an id no session has; the
  `session` cookie set holds it, and the session the request came
  with, if any, is deleted.

## Migrate sessions

Trigger: once, when sessions gain `shared` and `created_at`.

Cases:
- [existing] Each stored session is not shared, and created now.
