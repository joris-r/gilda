# Model

## AccessLink

× A user's lasting sign-in link.
A sign-in link of a user from before sign-in codes; it now only gives
their email.

× - [lasting] It does not expire (not testable).

## Session

- `user: /core/model/user` …
× - `access_link: optional /core/model/accesslink`, the link that
×   opened it, if any.
- `shared: boolean`, whether it was opened as on a shared computer.
- `created_at: /core/model/instant`

## PasswordFailure

A wrong password entered for a user on Sign in.

- `user: /core/model/user`
- `at: /core/model/instant`

## State

- `sign_in_code_sends: set of /core/model/signincodesend` …
- `password_failures: set of /core/model/passwordfailure`
