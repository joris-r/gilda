# Core: model

## Id

Meaning:
- A string identifying an entity.

Invariants:
- [unique] No two entities share one.

## Instant

Meaning:
- A date and a time, to the second.

## Name

Meaning:
- A string naming an association or a user.

Invariants:
- [trimmed] Neither empty nor starting or ending with a blank
  character.
- [long] At most 100 characters (Unicode code points).
- [line] No line break.

Definitions:
- Line break: U+000A, U+000B, U+000C, U+000D, U+0085, U+2028 or
  U+2029.
- Blank character: a character with the Unicode property White_Space
  (a space, a tab, a line break, a non-breaking space…), or one of
  U+200B zero-width space, U+200C zero-width non-joiner, U+200D
  zero-width joiner, U+2060 word joiner, U+FEFF byte-order mark.
- Trimmed form of a string: the string without the blank characters at
  its ends.
- Blank string: a string whose trimmed form is empty.

## Configuration

Meaning:
- Read from the environment when the software starts.

Fields:
- `superuser_email: optional string`, `SUPERUSER_EMAIL`; none when it
  is unset.
- `invitation_only: boolean`, whether `INVITATION_ONLY` is `true`.

## User

Meaning:
- A person known to the system. Their account is what the system holds
  about them.

Fields:
- `id: /core/model/id`
- `display_name: /core/model/name`, may be a pseudonym.
- `email: optional string`, none once the account is deleted.
  - [email] No two users have the same email.
  - [email-long] At most 320 characters (Unicode code points).
- `password: optional string`, what the user signs in with, along with
  their email; none for a user who never chose one.
- `email_verified_at: optional /core/model/instant`, none until the
  email is confirmed.
- `deleted_at: optional /core/model/instant`, none until the user
  deletes their account.

Invariants:
- [verified-password] `password` is none while `email_verified_at` is
  none.

Definitions:
- Same emails: two emails equal ignoring case; none is not an email.
- Superuser's email: the configuration's `superuser_email`; there is
  none when it is unset.

## SignInCode

Meaning:
- A code sent to an email, to sign in with it.

Fields:
- `email: string`
- `code: string`, 6 digits, random.
- `expires_at: /core/model/instant`
- `wrong_tries: integer`, how many wrong codes were entered for it.

Invariants:
- [single] At most one per email, emails being the same as for
  /core/model/user/email.

## SignInCodeSend

Meaning:
- A sign-in code sent to an email.

Fields:
- `email: string`
- `sent_at: /core/model/instant`

## AccessLink

Meaning:
- A sign-in link of a user from before sign-in codes; it now only gives
  their email.

Fields:
- `token: string`, random.
  - [token] Unique.
- `user: /core/model/user`

Invariants:
- [single] At most one per user.

## Session

Meaning:
- A browser signed in as a user.

Fields:
- `id: string`, random; the value of the browser's `session` cookie.
  - [id] Unique.
- `user: /core/model/user`
- `shared: boolean`, whether it was opened as on a shared computer.
- `created_at: /core/model/instant`
- `code_grant_until: optional /core/model/instant`, until when it may
  set a password without proving it is its user.

Invariants:
- [verified-user] Its user's `email_verified_at` is not none.

Definitions:
- Signed-in user of a request: the user of the session whose id the
  request's `session` cookie holds; a request without one is signed
  out.
- Granted session: a session whose `code_grant_until` is later than
  now.

## Association

Meaning:
- A legal entity or an informal collective.

Fields:
- `id: /core/model/id`
- `name: /core/model/name`
- `slug: string`, identifies the association in its screens' URLs.
  - [slug-format] 1 to 50 lowercase letters, digits and hyphens,
    starting and ending with a letter or a digit.
  - [slug-unique] Unique among associations, and never `new`.
- `timezone: string`, an IANA timezone name.
  - [timezone] Always `Europe/Paris`.

Definitions:
- Slug derived from a name: the name in lowercase, without accents,
  each run of other characters becoming one hyphen, without a leading
  or trailing hyphen, cut to 50 characters.

## Membership

Meaning:
- A user in an association.

Fields:
- `user: /core/model/user`
- `association: /core/model/association`
- `role: one of manager, volunteer`
- `local_name: optional /core/model/name`, the member's member name in
  the association when it is not their display name.

Invariants:
- [single] At most one per user and association.
- [manager] An association with at least one member has at least one
  manager.
- [distinct-names] No two members of an association have the same
  member name in it.

Definitions:
- Manager of an association: a user with a `manager` membership in it.
- Member of an association: a user with any membership in it.
- Member name of a user in an association: their local name there, if
  any, else their display name.
- Same names: two names equal ignoring case.
- Variant of a name: a name the same as it, alone or followed by `-`
  and digits, e.g. `Alice`, `alice` or `Alice-2`.

## PasswordFailure

Meaning:
- A wrong password entered for a user on Sign in or Set password.

Fields:
- `user: /core/model/user`
- `at: /core/model/instant`

## State

Meaning:
- Everything the software stores; the other domains add to it.

Fields:
- `configuration: /core/model/configuration`
- `users: set of /core/model/user`
- `sign_in_codes: set of /core/model/signincode`
- `sign_in_code_sends: set of /core/model/signincodesend`
- `password_failures: set of /core/model/passwordfailure`
- `access_links: set of /core/model/accesslink`
- `sessions: set of /core/model/session`
- `associations: set of /core/model/association`
- `memberships: set of /core/model/membership`
