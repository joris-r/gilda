# Operations

## Initial state

× - [empty] No user, code, code send, link, session, association or
×   membership; the configuration as the environment gives it.
- [empty] No user, code, code send, password failure, link, session,
  association or membership; the configuration as the environment
  gives it.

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

× - [wrong] Email of no user, or of a user without a password, or wrong
×   password: refused, the same way in every case.
1. [paused] 10 PasswordFailures of the user with this email in the
   last 15 minutes: refused.
2. [wrong] Email of no user, or of a user without a password, or wrong
   password: refused, the same way in every case; with a wrong
   password, a PasswordFailure of the user, at now, is stored.
