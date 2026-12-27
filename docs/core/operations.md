# Core: operations

Initial state:
- [empty] Core stores nothing.

## Use session

Purpose:
- What every request made with a session does first.

Inputs:
- `id: string`
- `now: time`

Cases:
1. [unknown] When no session has `id`.
2. [ended] When `ended(<session>, now)`, `<session>` being the session
   with `id`:
   - Effect: `<session>` is deleted.
3. [used] Otherwise:
   - Effect: the `used_at` of the session with `id` is `now`.
   - Result:
     - `session: /core/model/session`, the session with `id`;
     - `granted: boolean`, `granted(<session>, now)`, `<session>` being
       that session.

## Look up email

Inputs:
- `email: /core/model/email`
- `config: /core/model/configuration`

Cases:
1. [password] When a user has `email` and a password.
2. [no-password] When a user has `email`.
3. [open] When `open-to(config, email)`.
4. [not-invited] Otherwise.

## Request sign-in code

Inputs:
- `email: /core/model/email`
- `config: /core/model/configuration`
- `now: time`

Cases:
1. [not-invited]
   - When all of:
     - no user has `email`;
     - not `open-to(config, email)`.
2. [too-many] When at least 5 sign-in code sends have `email` and a
   `sent_at` less than an hour before `now`.
3. [sent] Otherwise:
   - Effect:
     - the sign-in code with `email`, if any, is deleted;
     - a new sign-in code: `email`, any `code`, `expires_at` 30 minutes
       after `now`, `wrong_tries` 0;
     - a new sign-in code send: `email`, `sent_at` `now`.

## Sign in by code

Inputs:
- `email: /core/model/email`
- `code: string`
- `display_name: optional /core/model/name`
- `shared: boolean`
- `session: optional /core/model/session`, the one the request came with.
- `config: /core/model/configuration`
- `now: time`

Cases:
1. [invalid]
   - When any of:
     - no sign-in code has `email`;
     - not `usable(<sent>, now)`, `<sent>` being the sign-in code with
       `email`.
2. [wrong] When the sign-in code with `email` has another `code`:
   - Effect: its `wrong_tries` grows by 1.
3. [not-invited]
   - When all of:
     - no user has `email`;
     - not `open-to(config, email)`.
4. [no-name]
   - When all of:
     - no user has `email`;
     - `display_name` is none.
5. [created] When no user has `email`:
   - Effect:
     - a new user `<user>`: `display_name`, `email`, no `password`,
       `email_verified_at` `now`, no `deleted_at`;
     - the sign-in code with `email` is deleted;
     - `session`, if any, is deleted;
     - a new session `<session>`: any `id` that no session has,
       `<user>`, `shared`, `created_at` and `used_at` `now`,
       `code_grant_until` 15 minutes after `now`.
   - Result:
     - `session: /core/model/session`, `<session>`;
     - `first: boolean`, `true`;
     - `has_password: boolean`, `false`.
6. [existing] Otherwise:
   - Effect:
     - the `email_verified_at` of the user with `email` is `now`, if it
       was none;
     - the sign-in code with `email` is deleted;
     - `session`, if any, is deleted;
     - a new session `<session>`: any `id` that no session has, the user
       with `email`, `shared`, `created_at` and `used_at` `now`,
       `code_grant_until` 15 minutes after `now`.
   - Result:
     - `session: /core/model/session`, `<session>`;
     - `first: boolean`, whether the user's `email_verified_at` was none;
     - `has_password: boolean`, whether the user has a password.

## Set password

Inputs:
- `session: /core/model/session`, the one the request came with.
- `password: string`
- `current_password: optional string`
- `code: optional string`
- `now: time`

Cases:
1. [signed-out] When `session` is no longer stored.
2. [short-password] When `password` has fewer than 8 characters (Unicode
   code points).
3. [long-password] When `password` has more than 128 characters (Unicode
   code points).
4. [common-password] When `password`, ignoring case, is one of the common
   passwords, as /technical/server/common-passwords.
5. [granted] When `granted(session, now)`:
   - Effect:
     - `session.user.password` is `password`;
     - the other sessions of `session.user` are deleted;
     - `session.code_grant_until` is none.
6. [no-proof]
   - When any of:
     - all of:
       - `session.user.password` is not none;
       - `current_password` is none;
     - all of:
       - `session.user.password` is none;
       - `code` is none.
7. [paused]
   - When all of:
     - `session.user.password` is not none;
     - `paused(session.user, core.password_failures, now)`.
8. [wrong-password]
   - When all of:
     - `session.user.password` is not none;
     - `current_password` is not `session.user.password`.
   - Effect: a new password failure: `session.user`, at `now`.
9. [invalid]
   - When all of:
     - `session.user.password` is none;
     - any of:
       - no sign-in code has `session.user.email`;
       - not `usable(<sent>, now)`, `<sent>` being the sign-in code with
         `session.user.email`.
10. [wrong-code]
    - When all of:
      - `session.user.password` is none;
      - the sign-in code with `session.user.email` has another `code`.
    - Effect: the `wrong_tries` of that sign-in code grows by 1.
11. [proved] Otherwise:
    - Effect:
      - `session.user.password` is `password`;
      - the other sessions of `session.user` are deleted;
      - `session.code_grant_until` is none;
      - if `session.user.password` was none, the sign-in code with
        `session.user.email` is deleted.

## Delete account

Inputs:
- `user: /core/model/user`
- `now: time`

Cases:
1. [signed-out] When `user.email` is none.
2. [deleted] Otherwise:
   - Effect:
     - `user.deleted_at` is `now`;
     - `user.email` and `user.password` are none;
     - the sign-in code and the sign-in code sends with `user.email` are
       deleted;
     - the password failures and the sessions of `user` are deleted;
     - the memberships of `user` are deleted;
     - [last-manager] in each association where `user` was the only
       manager, the role of every other membership is `manager`.

## Sign in

Inputs:
- `email: /core/model/email`
- `password: string`
- `shared: boolean`
- `session: optional /core/model/session`, the one the request came with.
- `now: time`

Cases:
1. [no-account] When no user with a password has `email`.
2. [paused] When `paused(<user>, core.password_failures, now)`, `<user>`
   being the user with `email`.
3. [long-password] When `password` has more than 128 characters (Unicode
   code points).
4. [wrong] When the `password` of the user with `email` is another:
   - Effect: a new password failure: that user, at `now`.
5. [signed-in] Otherwise:
   - Effect:
     - `session`, if any, is deleted;
     - a new session `<session>`: any `id` that no session has, the user
       with `email`, `shared`, `created_at` and `used_at` `now`, no
       `code_grant_until`.
   - Result: `session: /core/model/session`, `<session>`.

## Sign out

Inputs:
- `session: optional /core/model/session`, the one the request came with.

Cases:
- [signed-out] Effect: `session`, if any, is deleted.

## Purge

Purpose:
- Deletes what no longer counts.

Inputs:
- `now: time`

Cases:
- [purged] Effect:
  - [codes] each sign-in code whose `expires_at` is not after `now` is
    deleted;
  - [code-sends] each sign-in code send whose `sent_at` is an hour or
    more before `now` is deleted;
  - [password-failures] each password failure whose `at` is 15 minutes or
    more before `now` is deleted;
  - [sessions] each session `<session>` such that `ended(<session>, now)`
    is deleted.

## Create association

Inputs:
- `user: /core/model/user`
- `name: /core/model/name`
- `slug: /core/model/slug`

Cases:
1. [signed-out] When `user.email` is none.
2. [taken]
   - When any of:
     - an association has `slug`;
     - `slug` is `new`.
3. [created] Otherwise:
   - Effect:
     - a new association `<association>`: `name`, `slug`, the timezone
       `Europe/Paris`;
     - a new membership: `user`, `<association>`, the role `manager`, the
       name `user.display_name`.
   - Result: `association: /core/model/association`, `<association>`.

## Show association

Inputs:
- `user: /core/model/user`
- `slug: string`

Cases:
1. [unknown] When no association `<association>` has both `slug` and
   `is-member(user, <association>, core.memberships)`.
2. [shown] Otherwise:
   - Result:
     - `association: /core/model/association`, the one with `slug`;
     - `own: /core/model/membership`, the membership of `user` in it;
     - `members: set of /core/model/membership`, its memberships, each
       with the `email` of its user and whether their
       `email_verified_at` is none.

## Update association

Purpose:
- Changes the name or the slug.

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `name: optional /core/model/name`
- `slug: optional /core/model/slug`

Cases:
1. [manager] When not
   `is-manager(user, association, core.memberships)`.
2. [taken]
   - When any of:
     - another association has `slug`;
     - `slug` is `new`.
3. [changed] Otherwise:
   - Effect:
     - [renamed] `association.name` is `name`, unless it is none;
     - [new-slug] `association.slug` is `slug`, unless it is none.
   - Result: `association: /core/model/association`, `association`.

## Delete association

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`

Cases:
1. [manager] When not
   `is-manager(user, association, core.memberships)`.
2. [deleted] Otherwise:
   - Effect: `association` and its memberships are deleted.

## Add member

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `display_name: /core/model/name`
- `email: /core/model/email`
- `role: /core/model/role`

Definitions:
- [free-name]
  `free-name(name: /core/model/name, taken: set of /core/model/name): /core/model/name`:
  - `name`, when no `<other>` of `taken` has `same-name(name, <other>)`;
  - else the longest start of `name` that, once trimmed and followed by
    `-<n>`, is a /core/model/name, so trimmed and followed by `-<n>`,
    `<n>` being the smallest integer from 2 that gives a name the same as
    none of `taken`, as `same-name` says.

Cases:
1. [manager] When not
   `is-manager(user, association, core.memberships)`.
2. [already] When a member of `association` has `email`:
   - Result: `name: /core/model/name`, the name of their membership.
3. [existing-user] When a user has `email`:
   - Effect: a new membership `<membership>`: that user, `association`,
     `role`, the name `free-name(display_name, <taken>)`, `<taken>` being
     the names of the memberships of `association`.
   - Result: `membership: /core/model/membership`, `<membership>`.
4. [new-user] Otherwise:
   - Effect:
     - a new user `<member>`: `display_name`, `email`, no `password`, no
       `email_verified_at`, no `deleted_at`;
     - a new membership `<membership>`: `<member>`, `association`,
       `role`, the name `free-name(display_name, <taken>)`, `<taken>`
       being the names of the memberships of `association`.
   - Result: `membership: /core/model/membership`, `<membership>`.

## Change role

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `member: /core/model/user`
- `role: /core/model/role`

Cases:
1. [manager] When not
   `is-manager(user, association, core.memberships)`.
2. [not-member] When not
   `is-member(member, association, core.memberships)`.
3. [last-manager]
   - When all of:
     - `role` is `volunteer`;
     - no membership of `association` but that of `member` has the role
       `manager`.
4. [changed] Otherwise:
   - Effect: the role of the membership of `member` in `association` is
     `role`.

## Remove member

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `member: /core/model/user`
- `now: time`

Cases:
1. [manager] When not
   `is-manager(user, association, core.memberships)`.
2. [not-member] When not
   `is-member(member, association, core.memberships)`.
3. [last-manager] When no membership of `association` but that of
   `member` has the role `manager`.
4. [removed] Otherwise:
   - Effect: the membership of `member` in `association` is deleted.
   - Result: `name: /core/model/name`, the name it had.

## Send invitation

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `member: /core/model/user`

Cases:
1. [manager] When not
   `is-manager(user, association, core.memberships)`.
2. [not-member] When not
   `is-member(member, association, core.memberships)`.
3. [sent] Otherwise:
   - Result: `membership: /core/model/membership`, the membership of
     `member` in `association`.

## Set local name

Purpose:
- Changes the user's name in the association.

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `name: /core/model/name`

Cases:
1. [member] When not
   `is-member(user, association, core.memberships)`.
2. [same] When the membership of `user` in `association` has `name`,
   letter for letter.
3. [taken] When a membership `<other>` of another user in `association`
   has `same-name(name, <other>.name)`.
4. [set] Otherwise:
   - Effect: the name of the membership of `user` in `association` is
     `name`.

## Change display name

Inputs:
- `user: /core/model/user`
- `display_name: /core/model/name`

Cases:
1. [signed-out] When `user.email` is none.
2. [same] When `display_name` is `user.display_name`, letter for letter.
3. [taken] When in an association `<association>`, the membership of
   `user` has the name `user.display_name`, letter for letter, and a
   membership `<other>` of another user has
   `same-name(display_name, <other>.name)`:
   - Result: `association: /core/model/association`, any such
     `<association>`.
4. [changed] Otherwise:
   - Effect:
     - `user.display_name` is `display_name`;
     - the name of each membership of `user` that is `user.display_name`,
       letter for letter, is `display_name`.
