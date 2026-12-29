# Core: model

## Core

Part:
- /common/technical/server

State:
- `users: set of /core/model/user`, none ever deleted: a user stays once
  their account is deleted.
- `sign_in_codes: set of /core/model/signincode`
- `sign_in_code_sends: set of /core/model/signincodesend`
- `password_failures: set of /core/model/passwordfailure`
- `sessions: set of /core/model/session`
- `associations: set of /core/model/association`
- `memberships: set of /core/model/membership`, each deleted with its
  association.

Invariants:
- [email] No two users have the same `email`.
- [code-single] No two sign-in codes have the same `email`.
- [session-id] No two sessions have the same `id`.
- [slug-unique] No two associations have the same `slug`, and none has
  `new`.
- [membership-single] No two memberships have the same `user` and
  `association`.
- [manager] An association with a membership has one whose `role` is
  `manager`.
- [distinct-names] No two memberships of an association have the same
  name, as `same-name` says.
- [live-account] The `user` of a session or of a membership has an
  `email`.

## Kept

What a browser keeps of Gilda, in its cookies.

Part:
- /common/technical/browser

State:
- `session: optional string`, the `id` of its session, which may have ended
  or been deleted since.
- `language: optional one of en, fr`, the language chosen in it.

## Configuration

What the environment sets when the software starts; not stored.

Fields:
- `superuser_email: optional /core/model/email`, whose holder may always
  create an account.
- `invitation_only: boolean`, whether an account is created only for the
  superuser or by a manager adding a member.

Definitions:
- [open-to]
  `open-to(config: /core/model/configuration, email: /core/model/email): boolean`:
  `config.invitation_only` is `false`, or `config.superuser_email` is
  `email`.

## Email

An email address.

Subset of:
- `string`

Invariants:
- [form] One `@`, with a character before and after it, and no
  character with the Unicode property White_Space.
- [long] At most 320 characters (Unicode code points).
- [lowercase] In lower case.

Definitions:
- [normal-email] `normal-email(text: string): string`: `text` in lower
  case.

## Name

What names an association, a user or a member.

Subset of:
- `string`

Invariants:
- [trimmed] Neither empty nor starting or ending with a blank
  character.
- [long] At most 100 characters (Unicode code points).
- [line] No line break.

Definitions:
- [line-break] `line-break(character: string): boolean`: `character` is
  U+000A, U+000B, U+000C, U+000D, U+0085, U+2028 or U+2029.
- [blank] `blank(character: string): boolean`: `character` has the
  Unicode property White_Space, or is U+200B, U+200C, U+200D, U+2060 or
  U+FEFF.
- [trim] `trim(text: string): string`: `text` without the blank
  characters at its ends.
- [same-name]
  `same-name(a: /core/model/name, b: /core/model/name): boolean`: `a`
  and `b` are equal ignoring case.
- [sort-key] `sort-key(name: /core/model/name): string`: `name` in lower
  case, without accents.

## User

A person known to the software. Their account is what it holds about
them.

Entity:
- `display_name: /core/model/name`, may be a pseudonym.
- `email: optional /core/model/email`, none once the account is deleted.
- `password: optional string`, none for a user who never chose one.
- `email_verified_at: optional time`, none until the email is confirmed.
- `deleted_at: optional time`, none until the user deletes their
  account.

Invariants:
- [verified-password] `password` is none while `email_verified_at` is
  none.
- [deleted] `email` is none when `deleted_at` is not, and only then.

## SignInCode

A code sent to an email, to sign in with it.

Entity:
- `email: /core/model/email`
- `code: string`, 6 digits.
- `expires_at: time`
- `wrong_tries: integer`, how many wrong codes were entered for it.

Definitions:
- [usable] `usable(code: /core/model/signincode, now: time): boolean`:
  `now` is before `code.expires_at`, and `code.wrong_tries` is less than
  5.

## SignInCodeSend

A sign-in code sent to an email, kept to count them.

Entity:
- `email: /core/model/email`
- `sent_at: time`

## PasswordFailure

A wrong password entered for a user, on Sign in or Set password.

Entity:
- `user: /core/model/user`
- `at: time`

Definitions:
- [paused]
  `paused(user: /core/model/user, failures: set of /core/model/passwordfailure, now: time): boolean`:
  at least 10 of `failures` have `user` and an `at` less than 15 minutes
  before `now`.

## Session

A browser signed in as a user.

Entity:
- `id: string`, what the browser holds to prove it.
- `user: /core/model/user`
- `shared: boolean`, whether it was opened as on a shared computer.
- `created_at: time`
- `used_at: time`, when the last request was made with it.
- `code_grant_until: optional time`, until when it may set a password
  without proving it is its user.
- `password_offered: boolean`, whether the next page shown signed in offers
  to set a password.

Invariants:
- [verified-user] `user.email_verified_at` is not none.

Definitions:
- [ended] `ended(session: /core/model/session, now: time): boolean`: any
  of:
  - `now` is more than 14 days after `session.used_at`;
  - `session.shared`, and `now` is 6 hours or more after
    `session.created_at`.
- [granted] `granted(session: /core/model/session, now: time): boolean`:
  `session.code_grant_until` is not none, and is after `now`.

## Association

A legal entity or an informal collective.

Entity:
- `name: /core/model/name`
- `slug: /core/model/slug`, identifies it in its screens' URLs.
- `timezone: string`, an IANA timezone name.

Invariants:
- [timezone] `timezone` is `Europe/Paris`.

Definitions:
- [today]
  `today(association: /core/model/association, now: time): date`: the
  date of `now` in `association.timezone`.

## Slug

Subset of:
- `string`

Invariants:
- [format] 1 to 50 characters among a to z, 0 to 9 and the hyphen,
  starting and ending with a letter or a digit.

Definitions:
- [derived-slug] `derived-slug(name: /core/model/name): string`: `name`
  in lowercase, without accents, each run of characters other than a to z
  and 0 to 9 becoming one hyphen, without a leading or trailing hyphen, then cut to 50
  characters, without a trailing hyphen; empty when nothing is left.

## Membership

A user in an association: a member of it.

Entity:
- `user: /core/model/user`
- `association: /core/model/association`
- `role: /core/model/role`
- `name: /core/model/name`, the member's name in the association, their
  display name unless another was set.

Definitions:
- [is-member]
  `is-member(user: /core/model/user, association: /core/model/association, memberships: set of /core/model/membership): boolean`:
  one of `memberships` has `user` and `association`.
- [is-manager]
  `is-manager(user: /core/model/user, association: /core/model/association, memberships: set of /core/model/membership): boolean`:
  one of `memberships` has `user`, `association` and the role `manager`.

## Role

One of:
- `manager`, runs the association.
- `volunteer`
