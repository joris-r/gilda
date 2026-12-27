# Migration to Dev43 5

The specification takes the form of Dev43 5: `docs/`, the tests and the
code stay as they are until the landing.

## Outline

1. Foundations: the index, `technical.md`, and the models of core and
   planning.
2. Core operations: `core/operations.md`, its one-time operations in
   `core/migrations.md`.
3. Planning and home operations: their `operations.md`, and
   `planning/migrations.md`.
4. Shared and home UI: `ui.md`, `api.md` for what holds for every call,
   `home/ui.md`.
5. Core UI: `core/ui.md`, and the emails in `core/outbound.md`.
6. Planning UI, first half: Slots, Members' preferences, My
   availability.
7. Planning UI, second half: Schedule, Occurrence menu, Shared
   schedule.
8. The rest: `security.md`, `contents.md`, the design, `scenarios.md`;
   then the soundness check of the whole.
9. Landing: `migrate`.

## Changes of behavior

- /core/operations/look-up-access-link: today, an old sign-in link fills
  the Email of Access link with its user's email; the Email will be
  empty, and the stored links erased. The page and its notice stay.
- /core/operations/change-display-name: today, a member's local name that
  the suffixes made equal to their display name stays when they change
  the latter; it will change with it, as every member's name equal to the
  display name does. So the change may be refused there, the new name
  being taken, and "Use my display name" is no longer offered to them.
- /core/ui/sign-in: today, Sign in shows an email, and sends
  the code to it, as it was typed; it will be in lower case.

## Lessons

- 2: `one-at-a-time` goes. Set local name and Change display name keep
  their cases on names; a membership has a `name`, always there: a new
  member's is their display name, or the one the manager gave.
  Change display name gives the new one to each membership whose `name`
  is the former display name, letter for letter.
- 2: Look up access link goes, and the AccessLink of Delete account. Two
  migrations are new: AccessLink is erased; each membership without a
  local name takes its user's display name.
- 2: a request made with a session sets its `used_at` to now, or deletes
  it when `ended`. The configuration is an input, of type
  /core/model/configuration.
- 2: the server runs Purge when it starts, then every 24 hours; a purge
  that fails is logged and stops neither the application nor the next
  purges. The call is written in patch 4.
- 2: the conditions of the model are `open-to`, `usable`, `paused`,
  `granted`, `ended`, `is-member`, `is-manager`, `same-name`, `variant`.
- 2: Purge deletes every session `ended`: a shared one past its 6 hours
  no longer waits for the 14 days. No user sees it, the session being
  signed out either way.
- 2, 4, 5: an email given, `SUPERUSER_EMAIL` included, goes through
  `normal-email` before its type is checked: an upper case is never
  refused.
- 3: an absence, a closure and a planning period hold a
  /planning/model/date-range, a slot and a registration
  /planning/model/hours: the cases `order` go to the interfaces.
- 4: `api.md` says of every call: the browser keeps only a session
  identifier, in an `HttpOnly`, `Secure` and `SameSite=Lax` cookie, set
  only when the request changed the session. The cookie of a session that
  is not shared lasts a year, that of a shared one until the browser
  closes. The cookie is named `session`; the signed-in user is the
  `user` of the session whose `id` it holds; without one, the request is
  signed out.
- 4: `api.md` says of every call: an action without Datastar's
  `Datastar-Request` header, or whose body is not `application/json`, is
  refused; the responses are gzip-compressed when the browser accepts it.
- 4: `api.md` says of every call: the traceback of each 500 is logged; a
  refusal or a Not found logs none, but a sign-in code that cannot be
  sent.
- 4: `ui.md`: the language comes from the `language` cookie, set by the
  language selector, then from the `Accept-Language` header.
- 4: `ui.md`: a read-only URL may answer a bare HTML fragment with plain
  status codes, where a refresh must fail silently.
- 4: `ui.md`: the browser tab's icon is `_design/favicon.svg`.
- 5: Access link keeps its notice, with an empty Email.
- 5: the emails exist in English and French. A send that fails no longer
  refuses Request sign-in code or Send invitation: the human decides.
- 8: `access-link-email` goes, and the old sign-in links of
  `after-sign-out`. The tags cited under
  `identifiers-and-security` are now under /technical/server, but
  `cookie`, in `api.md`; `query-values` too, once under
  `deployment-and-local-development`.
- 9: three entries of the project backlog are done: the shared rule
  `one-at-a-time`, "Drop AccessLink", "local name refactoring".
