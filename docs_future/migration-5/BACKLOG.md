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

## Lessons

- 5, 6, 7: /common/ui/general/failed answers every run that gets no answer:
  no `ui.md` repeats it, and each section with such a run has ./error. A
  case without a message of its own shows the same text there, by its own
  line in its run: `common` answers no case.
- 5, 6, 7: names are sorted by /core/model/name/sort-key.
- 5, 6, 7: an event says itself that its success closes the dialog, shows
  the result and its message. A `View:` names each button that creates,
  "+" then its name, or opens an edit or a delete by its action, e.g.
  "Edit the period", and shows it to managers only, but a member's own
  data on My availability. A form on its own page is opened by a link;
  with nothing to enter, a button creates at once.
  `paths.txt` then gives `success`, `create`, `edit`, `delete`,
  `icon-names` and `managers` of `/ui/forms` their new paths, in place of
  `none`.
- 5, 6, 7: the sections are named Component Header, Page New association
  and Page Schedule, which patch 4 cites; the header is given that it is
  signed out by Not found. Page Schedule opens at a date, start and end,
  or at the planning period.
- 6, 7: a refresh that must fail silently has its own `No answer:`, in
  place of /common/ui/general/failed.
- 5: core may not cite planning or home: the header and New association go
  to their pages by route, e.g. `/association/<slug>`.
- 5: the case `signed-out` has the same answer in every run of core, Sign
  out included, going to `/`: once, under `Outcomes:` of the anonymous section of
  `core/ui.md`.
- 5: a confirmation asked from the dialog of a member, once confirmed,
  also closes that dialog: it raises an event. `paths.txt` then gives
  `/ui/forms/nested` its new path, in place of `none`.
- 5: the emails, in the interface's language, take the citations of
  `/ui/language/emails`, `none` in `paths.txt` until then.
- 5: signed out, an action goes to `/`, as /api/general/signed-out; the
  pages, but Access link, Shared schedule and Not found, show Sign in at
  their own URL.
- 5: an identifier changed closes its dialog and goes to the new URL, with
  no message; an association deleted goes to My associations, with none.
- 5: the header's language selector writes the `language` cookie, for a
  year; no operation runs.
- 8: `/ui/actions/cross-site` is now /api/general/cross-site, and
  `/ui/forms/native`, /common/ui/general/native. The texts of the two
  notices of `contents.md` are now in /common/ui/general/no-javascript and
  /common/ui/general/not-started: their sections go. The threat on the
  session cookie cites /api/general/cookie.
- 5: `signed-out` of Set password, Delete account, Create association
  and Change display name is met only when the session or the account is
  deleted while the request runs: the same answer as an action signed
  out.
- 5: a slug not of /core/model/slug is answered under `Invalid:`, with
  today's message of a malformed slug.
- 5: the header reads what /core/operations/use-session returns: the
  user, and `granted` for the proof of the password dialog. Association
  runs /core/operations/show-association on arrival; `unknown` shows
  Unknown association.
- 5: `no-account`, `long-password` and `wrong` of Sign in share one
  answer.
- 5: "Use my display name" runs /core/operations/set-local-name with the
  display name, and is offered when the member's name is another one,
  letter for letter.
- 5: the message of `taken` in "Change my name here" loses "or one too
  close to it".
- 5: the emails exist in English and French, in the language of the
  user's request. They are sends, after
  /core/operations/request-sign-in-code/sent and
  /core/operations/send-invitation/sent; the invitation shows the
  association's name and a link to `/association/<slug>?email=<email>`,
  the slug and the member's email. A failure is logged with its
  traceback and shown to nobody. "<name>'s invitation is sent." and "We
  sent a 6-digit code to <email>." claim a little more than the software
  knows: review their wording.
- 5: Access link keeps its notice, with an empty Email.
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
- 6, 7: `association` is given from the slug of the URL; a slug of no
  association is answered as `member`, or `manager`, by the first case.
- 6: Slots runs /planning/operations/show-slots on arrival: `manages`
  shows the add buttons, the icons, the share link and "Members'
  preferences", which runs /planning/operations/show-members-preferences.
  My availability runs /planning/operations/show-availability.
- 6: the messages of dates or hours in the wrong order go under
  `Invalid:`, before `past`. A label too long or of several lines
  too, with the generic error: its field stays limited to its type.
- 6: the messages of a note, under `Invalid:`, come in this order: empty,
  several lines, too long. The last one lets its field take more than its
  type allows, as /common/ui/general/limits says.
- 6: "—" runs /planning/operations/set-preference with the value none.
- 6: the question after an absence lists the registrations returned, by
  date, then start, and shows only when there are some; "Yes, cancel
  them" runs /planning/operations/cancel-registrations with them.
- 6: the operations return sets: the screens give the order, as today.
- 7: the Schedule shows the occurrences and the obsolete registrations by
  date, then start. `absences` of /planning/operations/get-schedule gives
  the absence icon. Shown weeks with a date missing, or whose last date is before
  the first, are answered under `Invalid:`.
- 7: the Occurrence menu runs /planning/operations/show-occurrence:
  `occurs` is `false` for an obsolete registration, which offers neither
  "Confirm" nor the names; the member of the registration is not among
  the names; `no-occurrence` is answered by the generic error.
  A `replacing` whose id names nothing is of its type:
  /planning/operations/register takes it; one that is not an id is
  refused, as today.
- 8: the threats cite what replaces the paths of planning in `paths.txt`:
  the longest Schedule is bounded by `long` and by
  /planning/model/schedule/default-dates; a foreign `replacing` is left as it
  is by /planning/operations/register/taken,
  /planning/operations/register/self and
  /planning/operations/register/proposed; the reads are guarded by
  /planning/operations/show-slots/link,
  /planning/operations/show-members-preferences/manager and
  /planning/operations/show-occurrence/volunteer.
