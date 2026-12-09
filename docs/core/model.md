# Model

## Id

A string identifying an entity.

- [unique] No two entities share one.

## Instant

A date and a time, to the second.

## Name

A string naming an association or a user.

- [trimmed] Neither empty nor starting or ending with a blank
  character.
- [long] At most 100 characters (Unicode code points).
- [line] No line break.

A line break is U+000A, U+000B, U+000C, U+000D, U+0085, U+2028 or
U+2029.

A blank character is a character with the Unicode property
White_Space (a space, a tab, a line break, a non-breaking space…), or
one of U+200B zero-width space, U+200C zero-width non-joiner, U+200D
zero-width joiner, U+2060 word joiner, U+FEFF byte-order mark.

The trimmed form of a string is the string without the blank
characters at its ends. A string is blank when its trimmed form is
empty.

## Configuration

Read from the environment when the software starts.

- `superuser_email: optional string`, `SUPERUSER_EMAIL`; none when it
  is unset.
- `invitation_only: boolean`, whether `INVITATION_ONLY` is `true`.

## User

A person known to the system. Their account is what the system holds
about them.

- `id: /core/model/id`
- `display_name: /core/model/name`, may be a pseudonym.
- `email: optional string`, none once the account is deleted.
  - [email] No two users have the same email.
  - [email-long] At most 320 characters (Unicode code points).
- `password: optional string`, what the user signs in with, along with
  their email; none for a user who never chose one.
  - [verified-password] None while `email_verified_at` is none.
- `email_verified_at: optional /core/model/instant`, none until the
  email is confirmed.
- `deleted_at: optional /core/model/instant`, none until the user
  deletes their account.

Two emails are the same when they are equal ignoring case; none is
not an email. The
superuser's email is the configuration's `superuser_email`; there is
none when it is unset.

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

## AccessLink

A sign-in link of a user from before sign-in codes; it now only gives
their email.

- `token: string`, random.
  - [token] Unique.
- `user: /core/model/user`
- [single] At most one per user.

## Session

A browser signed in as a user.

- `id: string`, random; the value of the browser's `session` cookie.
  - [id] Unique.
- `user: /core/model/user`
- `shared: boolean`, whether it was opened as on a shared computer.
- `created_at: /core/model/instant`
- `code_grant_until: optional /core/model/instant`, until when it may
  set a password without proving it is its user.
- [verified-user] Its user's `email_verified_at` is not none.

The signed-in user of a request is the user of the session whose id
the request's `session` cookie holds; a request without one is signed
out. A session is granted while its `code_grant_until` is later than
now.

## Association

A legal entity or an informal collective.

- `id: /core/model/id`
- `name: /core/model/name`
- `slug: string`, identifies the association in its screens' URLs.
  - [slug-format] 1 to 50 lowercase letters, digits and hyphens,
    starting and ending with a letter or a digit.
  - [slug-unique] Unique among associations, and never `new`.
- `timezone: string`, an IANA timezone name.
  - [timezone] Always `Europe/Paris`.

The slug derived from a name is the name in lowercase, without
accents, each run of other characters becoming one hyphen, without a
leading or trailing hyphen, cut to 50 characters.

## Membership

A user in an association.

- `user: /core/model/user`
- `association: /core/model/association`
- `role: one of manager, volunteer`
- `local_name: optional /core/model/name`, the member's member name in
  the association when it is not their display name.
- [single] At most one per user and association.
- [manager] An association with at least one member has at least one
  manager.
- [distinct-names] No two members of an association have the same
  member name in it.

A manager of an association is a user with a `manager` membership in
it; a member, a user with any membership in it.
A user's member name in an association is their local name there, if
any, else their display name. Two names are the same when they are equal
ignoring case. A variant of a name is a name the same as it, alone or
followed by `-` and digits, e.g. `Alice`, `alice` or `Alice-2`.

## PasswordFailure

A wrong password entered for a user on Sign in or Set password.

- `user: /core/model/user`
- `at: /core/model/instant`

## State

Everything the software stores; the other domains add to it.

- `configuration: /core/model/configuration`
- `users: set of /core/model/user`
- `sign_in_codes: set of /core/model/signincode`
- `sign_in_code_sends: set of /core/model/signincodesend`
- `password_failures: set of /core/model/passwordfailure`
- `access_links: set of /core/model/accesslink`
- `sessions: set of /core/model/session`
- `associations: set of /core/model/association`
- `memberships: set of /core/model/membership`
