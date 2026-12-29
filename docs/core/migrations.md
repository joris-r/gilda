# Core: migrations

## Slugs

Part:
- /common/technical/server

Earlier:
- Associations have no `slug`.

Cases:
- [legacy] Effect: each association gets as `slug` its name in lowercase,
  without accents, each run of characters other than a to z and 0 to 9
  becoming one hyphen, without a hyphen at its ends, then cut to 50
  characters, without a hyphen at its end, or `association` when nothing
  is left. When that slug is `new` or
  that of another association, it is followed by `-<n>`, `<n>` being the
  smallest integer from 2 that makes it free, and cut before `-<n>` to
  keep 50 characters, without a hyphen before `-<n>`. The order in which
  the associations get theirs is free.

## Accounts

Part:
- /common/technical/server

After:
- /core/migrations/slugs

Earlier:
- A user whose `email_verified_at` is none may have a password and
  sessions.
- Email confirmations and password resets are stored, each a token sent
  to a user.

Cases:
- [replaced] Effect:
  - [unverified] the `password` of each user whose `email_verified_at` is
    none becomes none;
  - [tokens] the email confirmations and the password resets are erased;
  - [sessions] the sessions of each user whose `email_verified_at` is
    none are deleted.

## Sessions

Part:
- /common/technical/server

After:
- /core/migrations/accounts

Earlier:
- Sessions have neither `shared` nor `created_at`.

Cases:
- [existing] Effect: each session has `shared` `false` and `created_at`
  `now`.

## Session grants

Part:
- /common/technical/server

After:
- /core/migrations/sessions

Earlier:
- Sessions have no `code_grant_until`.

Cases:
- [existing] Effect: the `code_grant_until` of each session is none.

## Names

Part:
- /common/technical/server

After:
- /core/migrations/session-grants

Earlier:
- The name of an association and the display name of a user may be empty,
  or start or end with spaces, tabs, U+000A or U+000D.

Cases:
- [trimmed] Effect: each association's name and each user's display name
  loses the spaces, tabs, U+000A and U+000D at its ends, but:
  - [blank-association] an association's name left empty becomes its
    slug;
  - [blank-user] a display name left empty becomes `Jane Doe`.

## Invisible names

Part:
- /common/technical/server

After:
- /core/migrations/names

Earlier:
- The name of an association and the display name of a user may start or
  end with a character that has the Unicode property White_Space, or is
  U+200B, U+200C, U+200D, U+2060 or U+FEFF, or hold only such characters.

Cases:
- [again] Effect: each association's name and each user's display name
  loses these characters at its ends; an association's name left empty
  becomes its slug, and a display name left empty becomes `Jane Doe`.

## Name lengths

Part:
- /common/technical/server

After:
- /core/migrations/invisible-names

Earlier:
- The name of an association and the display name of a user may be longer
  than 100 characters (Unicode code points).

Cases:
- [cut] Effect: each association's name and each user's display name
  longer than 100 characters becomes its first 100 characters, without
  the characters at its end that have the Unicode property White_Space,
  or are U+200B, U+200C, U+200D, U+2060 or U+FEFF.

## Member names

Part:
- /common/technical/server

After:
- /core/migrations/name-lengths

Earlier:
- Memberships have no `local_name`, an optional name that, unless it is
  none, replaces the user's display name in the association.

Cases:
- [existing] Effect: in each association, each membership has as
  `local_name`:
  - none, when no other member's display name is equal to its user's,
    ignoring case;
  - else its user's display name followed by `-<n>`, cut before `-<n>` to
    keep 100 characters, without the characters before `-<n>` that have
    the Unicode property White_Space, or are U+200B, U+200C, U+200D,
    U+2060 or U+FEFF. The members get theirs one after the other, in any
    order, each `<n>` being the smallest integer from 1 that gives a name
    equal, ignoring case, to no member's.

## Name lines

Part:
- /common/technical/server

After:
- /core/migrations/member-names

Earlier:
- Memberships have a `local_name`, an optional name that, unless it is
  none, replaces the user's display name in the association.
- The name of an association, the display name of a user and a
  `local_name` may hold line breaks: U+000A, U+000B, U+000C, U+000D,
  U+0085, U+2028 or U+2029.

Cases:
- [existing] Effect:
  - in each association's name, each user's display name and each
    `local_name`, each run of blank characters that holds a line break
    becomes one space, a blank character having the Unicode property
    White_Space, or being U+200B, U+200C, U+200D, U+2060 or U+FEFF;
  - a `local_name` then equal to the display name, letter for letter, is
    none;
  - in each association, each member whose name, the `local_name` or else
    the display name, is then equal to another member's, ignoring case,
    has as `local_name` that name followed by `-<n>`, cut before `-<n>`
    to keep 100 characters, without the blank characters before `-<n>`.
    The members get theirs one after the other, in any order, each `<n>`
    being the smallest integer from 1 that gives a name equal, ignoring
    case, to no member's.

## Access links

Part:
- /common/technical/server

After:
- /core/migrations/name-lines

Earlier:
- Access links are stored, each a token and its user.

Cases:
- [erased] Effect: the access links are erased.

## Membership names

Part:
- /common/technical/server

After:
- /core/migrations/access-links

Earlier:
- Memberships have no `name`, but a `local_name`, an optional name that,
  unless it is none, replaces the user's display name in the association.
- No two members of an association have the same `local_name`, or else
  display name, ignoring case.

Cases:
- [named] Effect: the `name` of each membership is its `local_name`, or
  its user's display name when it is none.
