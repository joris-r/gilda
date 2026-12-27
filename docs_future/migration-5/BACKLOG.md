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
4. Shared and home UI: `common/ui.md`, in the new domain `common`,
   `ui.md`, `api.md` for what holds for every call, `home/ui.md`.
5. Core UI: `core/ui.md`, and the emails in `core/outbound.md`.
6. Planning UI, first half: Slots, Members' preferences, My
   availability.
7. Planning UI, second half: Schedule, Occurrence menu, Shared
   schedule.
8. The rest: `security.md`, `contents.md`, the design, `scenarios.md`;
   then the soundness check of the whole.
9. Landing: `migrate`.

## Changes of behavior

- Look up access link, of core: today, an old sign-in link fills
  the Email of Access link with its user's email; the Email will be
  empty, and the stored links erased. The page and its notice stay.
- /core/operations/change-display-name: today, a member's local name that
  the suffixes made equal to their display name stays when they change
  the latter; it will change with it, as every member's name equal to the
  display name does. So the change may be refused there, the new name
  being taken, and "Use my display name" is no longer offered to them.
- /core/operations/add-member/free-name, the shared rule `suffixes`:
  today, adding a member whose name is
  another member's renames both, `Dana-1` and `Dana-2`, and a new `Dana`
  beside a `Dana-1` alone becomes `Dana-2`; only the new member will be
  renamed, from `-2`, and only when their name is another member's.
- /core/operations/set-local-name/taken and
  /core/operations/change-display-name/taken: today, a name is also
  refused when it is another member's display name, alone or followed by
  `-` and digits; only the names members have in the association will be
  refused.
- /core/operations/change-display-name/taken: today, the refusal names the
  first association by name where the name is taken; it will name any.
- /core/operations/request-sign-in-code/sent and
  /core/operations/send-invitation/sent, their cases `not-sent`: today, an email that cannot
  be sent is an error on the screen, and a sign-in code then counts for
  nothing and leaves the previous one valid; the failure will only be
  logged, the code sent counting and replacing the previous one.
- /core/operations/purge/sessions: today, a shared session past its 6
  hours, that no request comes with, waits for the 14 days to be deleted;
  the next purge will delete it. No user sees it.
- /core/ui/sign-in: today, Sign in shows an email, and sends
  the code to it, as it was typed; it will be in lower case.
- /planning/operations/cancel-absence-registrations: today, "Yes, cancel
  them" is refused when the absence was deleted meanwhile, and skips the
  registrations it no longer covers; it will cancel all those the question
  listed that are dated today or later.
- /ui/changed-identifier/actions: today, an action from a screen opened
  before the association's identifier changed still works; the association
  will be the one named by the URL's slug, so such an action is refused
  with the generic error, and the screen reloaded shows Unknown
  association.
- /ui/notices/led: today, "<name> is deleted." shows on My associations
  after a delete, and "The association identifier is now <slug>." on
  Association after a change of identifier; neither message will show.
- /core/ui/association/same-role, /core/ui/association/same-name,
  /core/ui/association/same-slug, /core/ui/association/local-same and
  /core/ui/header/change-name: today, "Save" with nothing changed closes the
  dialog without a word; it will answer as a success, with its message, or
  by the page shown again for the identifier.
- /core/ui/header/code, /core/ui/header/code-sent, /core/ui/sign-in/sent,
  /core/ui/sign-in/code-step and /core/ui/association/sent: today, the
  messages say that the email is sent; they will say "We are sending …".
- /core/ui/header/code-not-sent, /core/ui/sign-in/not-sent and
  /core/ui/association/not-sent: their messages go, a failure being only
  logged; an email not taken within 30 seconds will count as a failure.
- /core/ui/header/taken and /core/ui/association/local-taken: their
  messages lose "or one too close to it".
- /core/ui/sign-in/no-name: today, only the message shows; Display name
  will show too, when it was hidden.
- /planning/ui/members-preferences/preferences-again: today, the grid of
  Slots loads again when the tab shows again after being hidden; it will
  only load on opening Slots and after a slot is added, edited or
  deleted there.
- /planning/ui/my-availability/saved-value: today, while saves of a
  selector overlap, it keeps the last value chosen until the last answer;
  each answer will act at once, a success showing the value it saved, a
  failure the one saved last.
- /planning/ui/occurrence-menu/taken-menu and
  /planning/ui/occurrence-menu/taken-gone: today, when a slot was taken
  meanwhile, the confirmation stays open with the message if the same
  member still holds the slot; it will always close, the message showing in
  the menu loaded again.
- /planning/ui/schedule/past: today, "This day is past." shows in the
  confirmation, which stays open; it will close, and the menu, loaded again,
  show only its title and that message.
- /planning/ui/occurrence-menu/cancel-registration: today, "Cancel
  registration…" closes the menu; the menu will stay open behind the
  confirmation, as with the two others, and close on its success.

## Lessons

- 8: the emails left `contents.md` for `core/contents.md`; only the notices
  are left there. The threats cite /core/ui/page-unknown-association,
  /core/ui/page-sign-in and /core/ui/page-sign-in/shared-password in place
  of their earlier paths.
- 8: `/ui/actions/cross-site` is now /api/general/cross-site, and
  `/ui/forms/native`, /common/ui/general/native. The texts of the two
  notices of `contents.md` are now in /common/ui/general/no-javascript and
  /common/ui/general/not-started: their sections go. The threat on the
  session cookie cites /api/general/cookie.
- 8: `access-link-email` goes, and the old sign-in links of
  `after-sign-out`. The tags cited under
  `identifiers-and-security` are now under /technical/server, but
  `cookie`, in `api.md`; `query-values` too, once under
  `deployment-and-local-development`.
- 8: the threat `impersonation`: a name is refused only when it is another
  member's in the association; a variant of it, e.g. `Dana-2` for `Dana`,
  and the display name of a member known by another name there are
  accepted. The refusal no longer reveals a display name.
- 9: `recite --write` turns `/ui/errors/generic` into
  /common/ui/general/failed, which covers only a run without an answer: a
  test of a refusal then cites the outcome of its run instead.
- 9: `used_at` of a session is today's `expires_at` minus 14 days: the
  stored sessions keep their end, without a migration.
- 9: three entries of the project backlog are done: the shared rule
  `one-at-a-time`, "Drop AccessLink", "local name refactoring".
- 8: the threats cite what replaces the paths of planning in `paths.txt`:
  the longest Schedule is bounded by `long` and by
  /planning/model/schedule/default-dates; a foreign `replacing` is left as it
  is by /planning/operations/register/taken,
  /planning/operations/register/self and
  /planning/operations/register/proposed; the reads are guarded by
  /planning/operations/show-slots/link,
  /planning/operations/show-members-preferences/manager and
  /planning/operations/show-occurrence/volunteer.
- 8: the columns of a week of the Schedule, one per weekday that holds an
  occurrence, an obsolete registration or a closed day, are now in
  /planning/ui/component-weeks/day: the design no longer states them. The
  mockup of the Occurrence menu shows it behind each of its confirmations,
  the one of "Cancel registration…" included; that of a taken slot stays in
  the menu.
- 9: a request for weeks with a date missing or reversed is answered by
  /api/general/malformed.
