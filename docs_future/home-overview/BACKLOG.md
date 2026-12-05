# Home overview

My associations shows what is coming for the user and what waits on
them: it changes no plans, its only answer is OK on a slot that no
longer takes place. Each slot leads to the Schedule, opened at it; the
listing ends where the Schedule's first weeks end; the next 7 days
come first. The Schedule opens at today and marks the user's own
slots. A new absence that covers the user's registrations offers to
cancel them.

## Outline

1. Schedule at today, own slots done.
2. Slot → Schedule, no Confirm done.
3. Soon and later done.
4. Absence and slots: /planning/model/absence,
   /planning/operations/add-absence, /planning/operations/edit-absence,
   /planning/operations/cancel-absence-registrations,
   /planning/ui/my-availability, /planning/ui/schedule,
   /home/operations/list-my-associations, /home/ui/my-associations,
   /security/threats, /design, `_design/schedule.html`,
   `_design/my-associations.html`, `_design/my-availability.html`,
   `_design/style.css`.

## Lessons

- 4: the tests read a registration line whole; an older test that checks how a line ends
  (`endswith(name)`, as test_escapes_the_display_name and test_member_names did) breaks when a
  note or "›" is added: search the tests by `.lines` and `endswith`, not only by the visible text.
- 4: schedule.js rings, among several obsolete registrations of one slot, the one with the class
  `mine`: keep `mine` on obsolete registrations when adding the absence icon.
- 4: in the app's style.css, `li.later.confirmed` becomes `li.later.confirmed:not(:has(.away))`, as in
  the end-state mockup, and the away note needs its `.away` rule.
- 4: "away" is a flag per registration: it goes on `HomeRegistration` (home/schemas.py), next to
  `obsolete`; `PlanningSummary.today` is already there.
- 4: the tests read a registration only as an innermost `<li>` holding a link (`listed` in
  tests/core/conftest.py): the [away] row keeps its link to the Schedule.

## For the human

- CLAUDE.md, "Changing what a screen shows": also search the tests by the readers that compare a
  whole line or its end (e.g. `.lines`, `endswith`), as such a test breaks when text is added to
  the line without citing its path.
