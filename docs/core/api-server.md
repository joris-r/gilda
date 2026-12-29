# Core: api-server

Part:
- /common/technical/server

Default inputs:
- `session`: the one that /core/api-server/use-session leaves to the
  request; none otherwise.
- `user`: `session.user`; none without a session: the request is signed
  out.
- `config`: from `SUPERUSER_EMAIL` and `INVITATION_ONLY`.
- `now`: the time of the request.

Format:
- [cookie] The browser keeps only the `id` of its session, `kept.session`,
  in the `session` cookie, `HttpOnly`, `Secure` and `SameSite=Lax`.
- [cookie-set] An answer sets the `session` cookie only when its operation
  changed the session; /core/operations/use-session alone sets none. The
  answers of /core/operations/sign-out/signed-out and
  /core/operations/delete-account/deleted clear it, and no other.
- `kept.language` is the `language` cookie.
- [trimmed] A name goes through `trim` before its type is checked.
- [lower-case] An email, `SUPERUSER_EMAIL` included, goes through
  `normal-email` before its type is checked.
- [viewer] An action carries the user that its page was loaded for, none
  from a page loaded signed out.
- [ids] An entity is given by its id, an association by the slug in the
  URL of the request. One that names nothing, whatever its form, is of
  its type when a case of the operation answers it.

## Use session

Trigger:
- [request] Every request with a `session` cookie, but one for a path that
  leads nowhere, before anything else.

Runs:
- /core/operations/use-session

With:
- `id`: from the `session` cookie
- `viewer`: from the action, as /core/api-server/general/viewer; none for any
  other request

Answers:
- [unknown], [ended] The request goes on, signed out.
- [other-user] The request goes on, signed out, but for the calls that take
  the `session` of this answer under `With:`.
- [used] The request goes on, with `session`.

## Purge

Trigger:
- [daily] When the server starts, then every 24 hours, even after a purge
  that failed.

Runs:
- /core/operations/purge

Answers:
- [purged] Nothing.

## Choose language

Runs:
- /core/operations/choose-language

## Show account

Runs:
- /core/operations/show-account

## Look up email

Runs:
- /core/operations/look-up-email

## Request sign-in code

Runs:
- /core/operations/request-sign-in-code

## Request password code

Runs:
- /core/operations/request-sign-in-code

With:
- `email`: from the `email` of `user`

## Sign in by code

Runs:
- /core/operations/sign-in-by-code

With:
- `session`: from the answer of /core/api-server/use-session, `other-user`
  included; none without one

## Set password

Runs:
- /core/operations/set-password

## Delete account

Runs:
- /core/operations/delete-account

## Sign in

Runs:
- /core/operations/sign-in

With:
- `session`: from the answer of /core/api-server/use-session, `other-user`
  included; none without one

## Sign out

Runs:
- /core/operations/sign-out

With:
- `session`: from the answer of /core/api-server/use-session, `other-user`
  included; none without one

## Create association

Runs:
- /core/operations/create-association

## Show association

Runs:
- /core/operations/show-association

## Rename association

Runs:
- /core/operations/update-association

With:
- `slug`: from the value none

## Change identifier

Runs:
- /core/operations/update-association

With:
- `name`: from the value none

## Delete association

Runs:
- /core/operations/delete-association

## Add member

Runs:
- /core/operations/add-member

## Change role

Runs:
- /core/operations/change-role

## Remove member

Runs:
- /core/operations/remove-member

## Send invitation

Runs:
- /core/operations/send-invitation

## Set local name

Runs:
- /core/operations/set-local-name

## Use display name

Runs:
- /core/operations/set-local-name

With:
- `name`: from the `display_name` of `user`

## Change display name

Runs:
- /core/operations/change-display-name
