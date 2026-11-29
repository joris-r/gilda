# Model

## User

- `password: optional string`, what the user signs in with, along with …
  their email; none for a user who never chose one. …
  - [verified-password] None while `email_verified_at` is none.

## EmailVerificationToken

× A pending confirmation of a user's email.

× - `token: string`, random.
×   - [token] Unique.
× - `user: /core/model/user`
× - `expires_at: /core/model/instant`
× - [single] At most one per user.

## PasswordResetToken

× A pending password reset for a user.

× - `token: string`, random.
×   - [token] Unique.
× - `user: /core/model/user`
× - `expires_at: /core/model/instant`
× - [single] At most one per user.

## SignInCode

A code sent to an email, to sign in with it.

- `email: string`
- `code: string`, 6 digits, random.
- `expires_at: /core/model/instant`
- `wrong_tries: integer`, how many wrong codes were entered for it.
- [single] At most one per email, emails being the same as for
  /core/model/user/email.

## SignInCodeSend

A sign-in code sent to an email.

- `email: string`
- `sent_at: /core/model/instant`

## PasswordFailure

A wrong password entered for a user on Sign in.

- `user: /core/model/user`
- `at: /core/model/instant`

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
- [verified-user] Its user's `email_verified_at` is not none.

## State

- `users: set of /core/model/user` …
× - `email_verification_tokens: set of /core/model/emailverificationtoken`
× - `password_reset_tokens: set of /core/model/passwordresettoken`
- `sign_in_codes: set of /core/model/signincode`
- `sign_in_code_sends: set of /core/model/signincodesend`
- `password_failures: set of /core/model/passwordfailure`
