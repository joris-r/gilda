# Model

## Session

- `user: /core/model/user` …
- `shared: boolean`, whether it was opened as on a shared computer.
- `created_at: /core/model/instant`

## PasswordFailure

A wrong password entered for a user on Sign in.

- `user: /core/model/user`
- `at: /core/model/instant`

## State

- `sign_in_code_sends: set of /core/model/signincodesend` …
- `password_failures: set of /core/model/passwordfailure`
