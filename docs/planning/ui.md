# Planning: ui

Part:
- /technical/page

Inputs:
- `user`: the user signed in in this browser.
- `association`: the one whose slug is in the route.
- `now`: the time of the run.

Outcomes:
- [manager], [member], [other], [unknown], [not-member], [not-own]
  - ./error shows "Something went wrong. Try again."

## Page Slots

Route:
- `/association/<slug>/slots`, signed in.

View:
1. [header] Component Header, /core/ui/component-header, with
   `association` from that of the last ./show/shown.
2. [period] "PLANNING PERIOD": its dates, or "None".
   1. [edit-period] To a manager: icon "Edit the period".
   2. [clear-period] To a manager, with a period: icon "Clear the period".
3. [closures] "CLOSURES": the closures, by first date, or "None".
   1. [add-closure] To a manager: button "+ Add a closure".
   2. [closure] A closure: its dates and its label.
      1. [edit-closure] To a manager: icon "Edit the closure".
      2. [delete-closure] To a manager: icon "Delete the closure".
4. [slots] "WEEKLY SLOTS", in French "CRÉNEAUX HEBDOMADAIRES": the slots,
   by weekday, then start, or "None".
   1. [add-slot] To a manager: button "+ Add a slot".
   2. [slot] A slot: its weekday, its start and its end.
      1. [edit-slot] To a manager: icon "Edit the slot".
      2. [delete-slot] To a manager: icon "Delete the slot".
5. [share] To a manager: "SHARE LINK", in French "LIEN DE PARTAGE".
   1. [create] Without a share link: button "+ Create a share link".
   2. [replace] With one: button "+ Create a share link".
   3. [link] The address `/shared/<token>` in full, `<token>` being that of
      the share link, or "None".
   4. [copy] With a share link: button "Copy".
   5. [revoke] With a share link: icon "Revoke the share link".
   6. [copied] Message; initially hidden.
6. [error] Message; initially hidden.
7. [preferences] To a manager: Component Members' preferences.
8. [period-dialog] Dialog Planning period, closed.
9. [clear-dialog] Dialog Clear the period, closed.
10. [add-closure-dialog] Dialog Add a closure, closed.
11. [edit-closure-dialog] Dialog Edit the closure, closed.
12. [delete-closure-dialog] Dialog Delete the closure, closed.
13. [add-slot-dialog] Dialog Add a slot, closed.
14. [edit-slot-dialog] Dialog Edit the slot, closed.
15. [delete-slot-dialog] Dialog Delete the slot, closed.
16. [replace-dialog] Dialog Replace the share link, closed.
17. [revoke-dialog] Dialog Revoke the share link, closed.

Rules:
- [current] The period, the closures, the slots and the share link are those
  of the last ./show/shown, and a manager the user when its `manages` is
  `true`.

Events:
- [show] On any of:
  - arrival
  - ./create-click/created
  - /planning/ui/dialog-planning-period/submit/set
  - /planning/ui/dialog-clear-the-period/confirm-click/cleared
  - /planning/ui/dialog-add-a-closure/submit/added
  - /planning/ui/dialog-edit-the-closure/submit/edited
  - /planning/ui/dialog-delete-the-closure/confirm-click/deleted
  - /planning/ui/dialog-add-a-slot/submit/added
  - /planning/ui/dialog-edit-the-slot/submit/edited
  - /planning/ui/dialog-delete-the-slot/confirm-click/deleted
  - /planning/ui/dialog-replace-the-share-link/confirm-click/created
  - /planning/ui/dialog-revoke-the-share-link/confirm-click/revoked

  Does:
  - runs /planning/operations/show-slots

  Outcomes:
  - [member]
    - goes to /core/ui/page-unknown-association, at the same URL
  - [shown]
    - ./period, ./closures, ./slots and ./share show what it returned
    - ./error hidden

- [edit-period-click] On click on ./edit-period:
  - opens ./period-dialog with `dates` from those of the period, none
    without one

- [clear-period-click] On click on ./clear-period:
  - opens ./clear-dialog

- [add-closure-click] On click on ./add-closure:
  - opens ./add-closure-dialog

- [edit-closure-click] On click on an ./edit-closure:
  - opens ./edit-closure-dialog with `closure` from the ./closure

- [delete-closure-click] On click on a ./delete-closure:
  - opens ./delete-closure-dialog with `closure` from the ./closure

- [add-slot-click] On click on ./add-slot:
  - opens ./add-slot-dialog with `weekday` and `hours` from those of the
    last /planning/ui/dialog-add-a-slot/submit/added since the arrival, or
    else from the values `monday` and 09:00–10:00

- [edit-slot-click] On click on an ./edit-slot:
  - opens ./edit-slot-dialog with `slot` from the ./slot

- [delete-slot-click] On click on a ./delete-slot:
  - opens ./delete-slot-dialog with `slot` from the ./slot

- [create-click] On click on ./create:
  - runs /planning/operations/create-share-link

  Outcomes:
  - [created]
    - ./error hidden

- [replace-click] On click on ./replace:
  - opens ./replace-dialog

- [copy-click] On click on ./copy:
  - copies the text of ./link
  - ./copied shows "Link copied.", or, when the browser does not copy it,
    "The link couldn't be copied. Select it to copy it."

- [revoke-click] On click on ./revoke:
  - opens ./revoke-dialog

- [link-changed] On any of:
  - ./create-click/created
  - /planning/ui/dialog-replace-the-share-link/confirm-click/created
  - /planning/ui/dialog-revoke-the-share-link/confirm-click/revoked

  Does:
  - ./copied hidden

## Dialog Planning period

Given:
- `dates: optional /planning/model/date-range`: those of the period.

View:
1. [title] Title "Planning period".
2. [first] Date field "From"; initially `dates.first`, or empty.
3. [last] Date field "To"; initially `dates.last`, or empty.
4. [error] Message; initially hidden.
5. [save] Button "Save".

Events:
- [submit] On submit of ./save:
  - runs /planning/operations/set-planning-period with `dates` from ./first
    and ./last

  Invalid:
  - [dates]
    - ./error shows "The end date can't be before the start date.", or
      "Something went wrong. Try again." when a date is missing

  Outcomes:
  - [set]
    - closes

## Dialog Clear the period

View:
1. [question] "Clear the planning period?"
2. [confirm] Button "Clear".
3. [error] Message; initially hidden.

Events:
- [confirm-click] On click on ./confirm:
  - runs /planning/operations/clear-planning-period

  Outcomes:
  - [cleared]
    - closes

## Dialog Add a closure

View:
1. [title] Title "Add a closure".
2. [first] Date field "From"; initially empty.
3. [last] Date field "To"; initially empty.
4. [label] Field "Label"; initially empty.
5. [warning] "Registrations on its dates, from today on, become obsolete."
6. [error] Message; initially hidden.
7. [add] Button "Add closure".

Events:
- [submit] On submit of ./add:
  - runs /planning/operations/add-closure with `dates` from ./first and
    ./last, `label` from ./label

  Invalid:
  1. [dates]
     - ./error shows "The end date can't be before the start date.", or
       "Something went wrong. Try again." when a date is missing
  2. [label]
     - ./error shows "Something went wrong. Try again."

  Outcomes:
  - [past]
    - ./error shows "The end date can't be before today."
  - [added]
    - closes

## Dialog Edit the closure

Given:
- `closure: /planning/model/closure`

View:
1. [title] Title "Edit the closure".
2. [first] Date field "From"; initially `closure.dates.first`.
3. [last] Date field "To"; initially `closure.dates.last`.
4. [label] Field "Label"; initially `closure.label`.
5. [warning] "Registrations on its new dates, from today on, become
   obsolete; those on the dates it no longer covers may stop being
   obsolete."
6. [error] Message; initially hidden.
7. [save] Button "Save".

Events:
- [submit] On submit of ./save:
  - runs /planning/operations/edit-closure with `closure`, `dates` from
    ./first and ./last, `label` from ./label

  Invalid:
  1. [dates]
     - ./error shows "The end date can't be before the start date.", or
       "Something went wrong. Try again." when a date is missing
  2. [label]
     - ./error shows "Something went wrong. Try again."

  Outcomes:
  - [past]
    - ./error shows "The end date can't be before today."
  - [edited]
    - closes

## Dialog Delete the closure

Given:
- `closure: /planning/model/closure`

View:
1. [question] `Delete the closure "<label>"?`, or, without a label, "Delete
   the closure of <dates>?", `<dates>` being those of the closure, e.g.
   "Delete the closure of Sat 14 Nov 2026?".
2. [warning] "Registrations on its dates, from today on, may stop being
   obsolete."
3. [confirm] Button "Delete".
4. [error] Message; initially hidden.

Events:
- [confirm-click] On click on ./confirm:
  - runs /planning/operations/delete-closure with `closure`

  Outcomes:
  - [deleted]
    - closes

## Dialog Add a slot

Given:
- `weekday: /planning/model/weekday`: the one it opens with.
- `hours: /planning/model/hours`: those it opens with.

View:
1. [title] Title "Add a slot".
2. [day] Selector "Day", a weekday; initially `weekday`.
3. [start] Time field "From"; initially `hours.start`.
4. [end] Time field "To"; initially `hours.end`.
5. [error] Message; initially hidden.
6. [add] Button "Add slot".

Events:
- [start-change] On change of ./start, when neither it nor ./end is empty:
  - ./end moves by as much as ./start did from the last time it held,
    around the clock, e.g. from 09:00–10:00, ./start set to 23:30 puts ./end
    at 00:30

- [submit] On submit of ./add:
  - runs /planning/operations/add-slot with `weekday` from ./day, `hours`
    from ./start and ./end

  Invalid:
  - [hours]
    - ./error shows "The end time must be after the start time.", or
      "Something went wrong. Try again." when a time is missing

  Outcomes:
  - [exists]
    - ./error shows "This slot already exists."
  - [added]
    - closes

## Dialog Edit the slot

Given:
- `slot: /planning/model/slot`

View:
1. [title] Title "Edit the slot".
2. [day] Selector "Day", a weekday; initially `slot.weekday`.
3. [start] Time field "From"; initially `slot.hours.start`.
4. [end] Time field "To"; initially `slot.hours.end`.
5. [warning] "Changing the day or times makes its registrations from today
   on obsolete."
6. [error] Message; initially hidden.
7. [save] Button "Save".

Events:
- [submit] On submit of ./save:
  - runs /planning/operations/edit-slot with `slot`, `weekday` from ./day,
    `hours` from ./start and ./end

  Invalid:
  - [hours]
    - ./error shows "The end time must be after the start time.", or
      "Something went wrong. Try again." when a time is missing

  Outcomes:
  - [exists]
    - ./error shows "This slot already exists."
  - [edited]
    - closes

## Dialog Delete the slot

Given:
- `slot: /planning/model/slot`

View:
1. [question] "Delete the slot <weekday> <start>–<end>?", those of `slot`.
2. [warning] "Its registrations from today on become obsolete, and the
   members' preferences on it are deleted."
3. [confirm] Button "Delete".
4. [error] Message; initially hidden.

Events:
- [confirm-click] On click on ./confirm:
  - runs /planning/operations/delete-slot with `slot`

  Outcomes:
  - [deleted]
    - closes

## Dialog Replace the share link

View:
1. [question] "Replace the share link? The current link no longer shows the
   Schedule."
2. [confirm] Button "Replace".
3. [error] Message; initially hidden.

Events:
- [confirm-click] On click on ./confirm:
  - runs /planning/operations/create-share-link

  Outcomes:
  - [created]
    - closes

## Dialog Revoke the share link

View:
1. [question] "Revoke the share link? It no longer shows the Schedule."
2. [confirm] Button "Revoke".
3. [error] Message; initially hidden.

Events:
- [confirm-click] On click on ./confirm:
  - runs /planning/operations/revoke-share-link

  Outcomes:
  - [revoked]
    - closes

## Component Members' preferences

View:
1. [title] "MEMBERS' PREFERENCES", in French "PRÉFÉRENCES DES MEMBRES".
2. [grid] With a slot: a grid of the last ./show/shown, one row per member,
   in the order of /core/ui/page-association/members, one column per slot,
   by weekday, then start.
   1. [name] On each row: the member's name.
   2. [slot] On each column: the slot's weekday, start and end.
   3. [preference] In each cell: Component Preference, with `member` from
      the user of the row's member, `slot` from the column's, `value` from
      that of the member's preference on the slot, none without one.
3. [none] Without a slot: "None".
4. [error] Message; initially hidden.

Events:
- [show] On any of:
  - arrival
  - /planning/ui/dialog-add-a-slot/submit/added
  - /planning/ui/dialog-edit-the-slot/submit/edited
  - /planning/ui/dialog-delete-the-slot/confirm-click/deleted

  Does:
  - runs /planning/operations/show-members-preferences

  Outcomes:
  - [shown]
    - ./grid shows what it returned
    - ./error hidden

- [saved] On saved from a ./preference:
  - ./error hidden

- [failed] On failed from a ./preference:
  - ./error shows "Something went wrong. Try again."

## Component Preference

Given:
- `member: /core/model/user`
- `slot: /planning/model/slot`
- `value: optional one of preferred, possible, unavailable`: the member's
  preference on the slot, as its holder last loaded it.

View:
1. [choice] Selector: "Preferred", "Possible", "Unavailable", in French
   "Préféré", "Possible", "Indisponible", or "—" for none; initially
   `value`, and `value` again each time its holder loads it.

Events:
- [choice-change] On change of ./choice:
  - runs /planning/operations/set-preference with `member`, `slot`, `value`
    from ./choice

  Outcomes:
  - [member], [other], [unknown], [not-member]
    - ./choice shows the value of the last ./choice-change/set or
      ./choice-change/deleted since its holder last loaded it, `value`
      without one
    - raises failed
  - [deleted], [set]
    - ./choice shows the value this run was given
    - raises saved

  No answer:
  - [failed]
    - ./choice shows the same as after ./choice-change/unknown
    - raises failed

## Page My availability

Route:
- `/association/<slug>/availability`, signed in.

View:
1. [header] Component Header, /core/ui/component-header, with
   `association` from that of the last ./show/shown.
2. [preferences] "MY PREFERENCES", in French "MES PRÉFÉRENCES": the slots,
   by weekday, then start, or "None".
   1. [slot] A slot: its weekday, its start and its end.
      1. [preference] Component Preference, with `member` from `user`,
         `slot` from the ./slot, `value` from that of the user's preference
         on it, none without one.
3. [error] Message; initially hidden.
4. [absences] "ABSENCES": the absences, by first date, or "None".
   1. [add-absence] Button "+ Add an absence", in French "+ Ajouter une
      absence".
   2. [absence] An absence: its dates.
      1. [edit-absence] Icon "Edit the absence".
      2. [delete-absence] Icon "Delete the absence".
5. [note] "NOTE FOR THE MANAGERS", in French "NOTE POUR LES RESPONSABLES":
   the note, or "None".
   1. [edit-note] Icon "Edit the note".
   2. [delete-note] With a note: icon "Delete the note".
6. [add-absence-dialog] Dialog Add an absence, closed.
7. [edit-absence-dialog] Dialog Edit the absence, closed.
8. [delete-absence-dialog] Dialog Delete the absence, closed.
9. [cancel-dialog] Dialog Cancel the registrations, closed.
10. [note-dialog] Dialog Note for the managers, closed.
11. [delete-note-dialog] Dialog Delete the note, closed.

Rules:
- [current] The slots and the preferences are those of the last
  ./show/shown; the absences and the note, those of the last ./show/shown
  or ./refresh/shown.

Events:
- [show] On arrival:
  - runs /planning/operations/show-availability

  Outcomes:
  - [member]
    - goes to /core/ui/page-unknown-association, at the same URL
  - [shown]
    - ./preferences, ./absences and ./note show what it returned

- [refresh] On any of:
  - /planning/ui/dialog-add-an-absence/submit/added
  - /planning/ui/dialog-edit-the-absence/submit/edited
  - /planning/ui/dialog-delete-the-absence/confirm-click/deleted
  - /planning/ui/dialog-note-for-the-managers/submit/set
  - /planning/ui/dialog-delete-the-note/confirm-click/deleted

  Does:
  - runs /planning/operations/show-availability

  Outcomes:
  - [!member]
    - goes to /core/ui/page-unknown-association, at the same URL
  - [shown]
    - ./absences and ./note show what it returned
    - ./error hidden

- [saved] On saved from a ./preference:
  - ./error hidden

- [failed] On failed from a ./preference:
  - ./error shows "Something went wrong. Try again."

- [add-absence-click] On click on ./add-absence:
  - opens ./add-absence-dialog

- [edit-absence-click] On click on an ./edit-absence:
  - opens ./edit-absence-dialog with `absence` from the ./absence

- [delete-absence-click] On click on a ./delete-absence:
  - opens ./delete-absence-dialog with `absence` from the ./absence

- [ask] On any of:
  - /planning/ui/dialog-add-an-absence/submit/added
  - /planning/ui/dialog-edit-the-absence/submit/edited

  Does:
  - opens ./cancel-dialog with `registrations` from those returned, if there
    are some

- [edit-note-click] On click on ./edit-note:
  - opens ./note-dialog with `text` from the note, none without one

- [delete-note-click] On click on ./delete-note:
  - opens ./delete-note-dialog

## Dialog Add an absence

View:
1. [title] Title "Add an absence".
2. [first] Date field "From"; initially empty.
3. [last] Date field "To"; initially empty.
4. [error] Message; initially hidden.
5. [add] Button "Add absence".

Events:
- [submit] On submit of ./add:
  - runs /planning/operations/add-absence with `dates` from ./first and
    ./last

  Invalid:
  - [dates]
    - ./error shows "The end date can't be before the start date.", or
      "Something went wrong. Try again." when a date is missing

  Outcomes:
  - [past]
    - ./error shows "The end date can't be before today."
  - [overlap]
    - ./error shows "This absence overlaps another one."
  - [added]
    - closes

## Dialog Edit the absence

Given:
- `absence: /planning/model/absence`

View:
1. [title] Title "Edit the absence".
2. [first] Date field "From"; initially `absence.dates.first`.
3. [last] Date field "To"; initially `absence.dates.last`.
4. [error] Message; initially hidden.
5. [save] Button "Save".

Events:
- [submit] On submit of ./save:
  - runs /planning/operations/edit-absence with `absence`, `dates` from
    ./first and ./last

  Invalid:
  - [dates]
    - ./error shows "The end date can't be before the start date.", or
      "Something went wrong. Try again." when a date is missing

  Outcomes:
  - [past]
    - ./error shows "The end date can't be before today."
  - [overlap]
    - ./error shows "This absence overlaps another one."
  - [edited]
    - closes

## Dialog Delete the absence

Given:
- `absence: /planning/model/absence`

View:
1. [question] "Delete the absence of <dates>?", `<dates>` being those of
   the absence, e.g. "Delete the absence of Mon 9 Nov 2026 – Sun 15 Nov
   2026?".
2. [confirm] Button "Delete".
3. [error] Message; initially hidden.

Events:
- [confirm-click] On click on ./confirm:
  - runs /planning/operations/delete-absence with `absence`

  Outcomes:
  - [deleted]
    - closes

## Dialog Cancel the registrations

Given:
- `registrations: set of /planning/model/registration`: those of the user
  that the absence covers.

View:
1. [question] "You are registered during this absence: <registrations>.
   Cancel these registrations?", in French "Vous avez des inscriptions
   pendant cette absence : <registrations>. Les annuler ?",
   `<registrations>` being the date and the hours of each, e.g. "Thu 3 Dec
   2026, 10:00–13:00", by date, then start, separated by "; ".
2. [confirm] Button "Yes, cancel them", in French "Oui, les annuler".
3. [keep] Button "Keep them", in French "Les garder", in place of "Cancel".
4. [error] Message; initially hidden.

Events:
- [confirm-click] On click on ./confirm:
  - runs /planning/operations/cancel-registrations with `registrations`

  Outcomes:
  - [cancelled]
    - closes

## Dialog Note for the managers

Given:
- `text: optional /planning/model/note-text`: the note.

View:
1. [title] Title "Note for the managers".
2. [text] Field "Text", on one line; initially `text`, or empty.
3. [error] Message; initially hidden.
4. [save] Button "Save".

Events:
- [submit] On submit of ./save:
  - runs /planning/operations/set-note with `text` from ./text

  Invalid:
  - [text]
    - ./error shows the first that holds: "The note can't be empty."; "The
      note must be on one line."; "The note can't be longer than 200
      characters."

  Outcomes:
  - [set]
    - closes

## Dialog Delete the note

View:
1. [question] "Delete the note?"
2. [confirm] Button "Delete".
3. [error] Message; initially hidden.

Events:
- [confirm-click] On click on ./confirm:
  - runs /planning/operations/delete-note

  Outcomes:
  - [deleted]
    - closes

## Page Schedule

Route:
- `/association/<slug>`, signed in; with a date, a start and an end, or
  with the planning period, in its parameters, whose form is left free.

View:
1. [header] Component Header, /core/ui/component-header, with
   `association` from that of the last ./show/schedule.
2. [weeks] Component Weeks, with what the last of ./show/schedule,
   ./more-weeks/schedule, ./again/schedule and ./new-day/schedule
   returned, `today` from `today(association, now)`, `now` being that of
   its run, and `viewer` from `user`.
3. [error] Message; initially hidden.
4. [menu] Dialog Occurrence menu, closed.

Rules:
- [scroll-today] Once ./show/schedule, the window is scrolled so that
  /planning/ui/component-weeks/today-line is at its top, below the header;
  without that line, the page is at its top.
- [arrive] With a date, a start and an end in the route, it is scrolled
  instead so that the occurrence, or an obsolete registration, with them is
  in view. Without one in ./weeks: as ./scroll-today.
- [period] With the planning period in the route, it is scrolled instead so
  that /planning/ui/component-weeks/start-line is at its top, below the
  header. Without that line: as ./scroll-today.

Events:
- [show] On arrival:
  - runs /planning/operations/get-schedule with `dates` from the value
    `none`

  Outcomes:
  - [member]
    - goes to /core/ui/page-unknown-association, at the same URL
  - [!long]
    - nothing: `dates` is none
  - [schedule]
    - ./weeks show what it returned

- [more-weeks] On more from ./weeks:
  - runs /planning/operations/get-schedule with `dates` from
    `more-dates(schedule.dates)`, `schedule` being that of ./weeks

  Outcomes:
  - [!long]
    - nothing: ./weeks hold at most 168 dates
  - [schedule]
    - ./weeks show what it returned
    - ./error hidden

- [again] On any of:
  - /planning/ui/dialog-occurrence-menu/register-click/self
  - /planning/ui/dialog-occurrence-menu/register-click/proposed
  - /planning/ui/dialog-occurrence-menu/confirm-click/confirm
  - /planning/ui/dialog-replace-the-registration/confirm-click/self
  - /planning/ui/dialog-replace-the-registration/confirm-click/proposed
  - /planning/ui/dialog-cancel-the-registration/confirm-click/cancel

  Does:
  - runs /planning/operations/get-schedule with `dates` from those of the
    `schedule` of ./weeks

  Outcomes:
  - [!long]
    - nothing: ./weeks hold at most 168 dates
  - [schedule]
    - ./weeks show what it returned
    - ./error hidden

- [new-day] On any of:
  - every minute, once ./show/schedule, when `today(association, now)` is no
    longer the `today` of ./weeks
  - /planning/ui/dialog-occurrence-menu/show/past
  - /planning/ui/dialog-occurrence-menu/register-click/taken
  - /planning/ui/dialog-replace-the-registration/confirm-click/taken

  Does:
  - runs /planning/operations/get-schedule with `dates` from those of the
    `schedule` of ./weeks

  Outcomes:
  - [member]
    - ./weeks stay as they are
  - [!long]
    - nothing: ./weeks hold at most 168 dates
  - [schedule]
    - ./weeks show what it returned

  No answer:
  - [failed]
    - ./weeks stay as they are

- [open-menu] On open from ./weeks:
  - opens ./menu with its `date`, its `hours`

## Component Weeks

Given:
- `schedule: /planning/model/schedule`
- `registrations: map from /planning/model/occurrence to /planning/model/registration`
- `names: map from /planning/model/registration to /core/model/name`
- `absences: map from /planning/model/registration to /planning/model/absence`:
  empty on Page Shared schedule.
- `today: date`: today, when they were read.
- `viewer: optional /core/model/user`: the user whose registrations stand
  out, and who may open the menu; none on Page Shared schedule.

View:
1. [empty] When `schedule` has neither an occurrence nor an obsolete
   registration: "No openings in these weeks."
2. [weeks] The weeks of `schedule.dates`, in order; with ./empty, only those
   that hold one of `schedule.closed_days`.
   1. [today-line] Before the week of `today`: line "Today · <date>",
      `<date>` being `today`.
   2. [start-line] Before the week that holds `schedule.period.first`, with
      a period: line "Planning start · <date>", `<date>` being it.
   3. [week] A week: "Week <number>", then its days.
      1. [day] A day, on each weekday on which an occurrence, an obsolete
         registration or a closed day of `schedule` falls: its date.
         1. [closed] When one of `schedule.closures` covers it: "Closed",
            then the labels of those that do, by first date, separated by
            " · ", each once, the empty ones left out.
         2. [occurrence] An occurrence of the day: the name in `names` of
            its registration in `registrations`, followed by "?" when it
            is `proposed`, struck when it is `cancelled`; empty without
            one.
         3. [obsolete] An obsolete registration of the day: its name in
            `names`, followed by "?" when it is `proposed`, then
            "obsolete".
         4. [own-absent] On an occurrence whose registration is in
            `absences`: an absence icon, its text as
            /planning/ui/dialog-occurrence-menu/absent.
   4. [end-line] After the week that holds `schedule.period.last`, with a
      period: line "Planning end · <date>", `<date>` being it.
3. [more] While `schedule.dates` hold fewer than 24 weeks: button "More
   weeks".

Rules:
- [own] An occurrence whose registration is `viewer`'s and not
  `cancelled`, and an obsolete registration of `viewer`, stand out from the
  others.
- [placed] The occurrences and the obsolete registrations of a day come by
  start, are placed by their start and end, and show no times.
- [line-order] Lines at the same place come in this order: ./end-line,
  ./today-line, ./start-line. A line whose week does not show does not show.
- [narrow-lines] On a narrow screen, these lines sit instead within their
  week, below its title, among its days:
  - ./today-line, just before the first day from `today` on, else after the
    last day;
  - ./start-line, just before the first day from the date of the line on,
    else after the last day;
  - ./end-line, just after the last day up to the date of the line, else
    before the first day.
- [narrow-order] On a narrow screen, lines at the same place come in the
  order of their dates, ./today-line first among equal dates.

Events:
- [more-click] On click on ./more:
  - raises more

- [occurrence-click] On click on an ./occurrence or an ./obsolete dated not
  before `today`, with a `viewer`:
  - raises open with its `date`, its `hours`

## Dialog Occurrence menu

Given:
- `date: date`: that of the occurrence or of the obsolete registration.
- `hours: /planning/model/hours`: its hours.

View:
1. [title] Title "<date> · <hours>", e.g. "Thu 29 Oct ·
   10–13".
2. [content] Area; initially ./loading.
   1. [loading] A sign that the rest is loading.
   2. [choices] What the last ./show/volunteer or ./show/manager offers:
      1. [sign-up] When `registration` is none: button "Sign up".
      2. [confirm] When `occurs` and `registration` is `proposed`, the
         user's own, or any to a manager: button "Confirm".
      3. [cancel] With a `registration`, the user's own, or any to a
         manager: button "Cancel registration…".
      4. [take-over] When `occurs`, with a `registration` of another member,
         to a volunteer: button "Take over this slot…".
      5. [names] When `occurs`, to a manager: "Propose to:", then the
         `members`, but the one of `registration`.
         1. [name] Button: the member's name, then their `count` in
            parentheses, e.g. "Alice (2)", or nothing when it is none.
         2. [absent] With an `absence`: an absence icon, its text "Absent
            <first> – <last>", in French "Absent du <first> au <last>",
            e.g. "Absent Mon 9 Nov 2026 – Sun 15 Nov 2026"; for a single
            day, "Absent <date>", in French "Absent le <date>".
         3. [note] With a `note`: a note icon named "Note", its text the
            note, given as its description.
      6. [text] The text of an icon; initially hidden.
3. [error] Message; initially hidden.
4. [replace-dialog] Dialog Replace the registration, closed.
5. [cancel-dialog] Dialog Cancel the registration, closed.
6. [close] Close button.

Rules:
- [outside] A click outside it closes it too, unless ./replace-dialog or
  ./cancel-dialog is open.
- [order] ./names are sorted: first those without an `absence`, by
  `preference`, `preferred`, `possible`, none, `unavailable`; then those with
  one, whatever their `preference`; at the same place, by `count`, the fewest
  first; then by `sort-key(<membership>.name)`.
- [hover] Hovering an icon shows its text.
- [fresh] ./error hides also when a try is sent from ./replace-dialog or
  ./cancel-dialog.

Events:
- [show] On any of:
  - arrival
  - ./register-click/taken
  - ./register-click/past
  - ./confirm-click/past
  - /planning/ui/dialog-replace-the-registration/confirm-click/past
  - /planning/ui/dialog-replace-the-registration/confirm-click/taken
  - /planning/ui/dialog-replace-the-registration/confirm-click/self
  - /planning/ui/dialog-replace-the-registration/confirm-click/proposed
  - /planning/ui/dialog-cancel-the-registration/confirm-click/past
  - /planning/ui/dialog-cancel-the-registration/confirm-click/cancel

  Does:
  - runs /planning/operations/show-occurrence

  Outcomes:
  - [member], [no-occurrence]
    - ./content empty
    - ./error shows "Something went wrong. Try again."
  - [past]
    - ./content empty
    - ./error shows "This day is past."
  - [volunteer], [manager]
    - ./content shows only ./choices
    - ./text hidden

  No answer:
  - [failed]
    - ./content empty
    - ./error shows "Something went wrong. Try again."

- [register-click] On any of:
  - click on ./sign-up
  - click on a ./name, when `registration` is none

  Does:
  - runs /planning/operations/register with `member` from `user` for
    ./sign-up, from the user of the ./name otherwise, `replacing` from the
    value `none`

  Outcomes:
  - [past]
    - ./error shows "This day is past."
  - [no-occurrence]
    - ./error shows "Something went wrong. Try again."
  - [taken]
    - ./error shows "Someone took this slot in the meantime."
  - [self], [proposed]
    - closes

- [confirm-click] On click on ./confirm:
  - runs /planning/operations/change-registration with `registration` from
    that of ./choices, `status` from the value `confirmed`

  Outcomes:
  - [forbidden]
    - ./error shows "Something went wrong. Try again."
  - [past]
    - ./error shows "This day is past."
  - [confirm]
    - closes
  - [!cancel]
    - nothing: `status` is `confirmed`

- [move-click] On click on a ./name, with a `registration`:
  - opens ./replace-dialog with `date`, `hours`, `registration`,
    `registered` from `name`, `member` from the user of the ./name, `name`
    from the member's

- [take-over-click] On click on ./take-over:
  - opens ./replace-dialog with `date`, `hours`, `registration`,
    `registered` from `name`, `member` from `user`, `name` from the value
    `none`

- [cancel-click] On click on ./cancel:
  - opens ./cancel-dialog with `registration`

- [refused] On any of:
  - refused from ./replace-dialog
  - refused from ./cancel-dialog

  Does:
  - ./error shows its `message`

- [done] On any of:
  - done from ./replace-dialog
  - done from ./cancel-dialog

  Does:
  - closes

- [icon-click] On click on an ./absent or a ./note:
  - ./text shows the text of the icon, or is hidden if it already shows it

## Dialog Replace the registration

Given:
- `date: date`
- `hours: /planning/model/hours`
- `registration: /planning/model/registration`: the one to replace.
- `registered: /core/model/name`: the name of its member.
- `member: /core/model/user`: who is to take the slot.
- `name: optional /core/model/name`: the name of `member`; none when the user
  takes the slot over.

View:
1. [question] "Give this slot to <name> instead of <registered>?", or,
   without a `name`, "Take this slot from <registered>?".
2. [confirm] Button "Yes, give it", or, without a `name`, "Yes, take it".
3. [keep] Button "Keep it", in place of "Cancel".
4. [error] Message; initially hidden.

Events:
- [confirm-click] On click on ./confirm:
  - runs /planning/operations/register with `member`, `date`, `hours`,
    `replacing` from `registration`

  Outcomes:
  - [past]
    - raises refused with `message` "This day is past."
    - closes
  - [no-occurrence]
    - ./error shows "Something went wrong. Try again."
  - [taken]
    - raises refused with `message` "Someone took this slot in the
      meantime."
    - closes
  - [self], [proposed]
    - raises done
    - closes

## Dialog Cancel the registration

Given:
- `registration: /planning/model/registration`

View:
1. [question] "Cancel this registration?"
2. [confirm] Button "Yes, cancel".
3. [keep] Button "Keep it", in place of "Cancel".
4. [error] Message; initially hidden.

Events:
- [confirm-click] On click on ./confirm:
  - runs /planning/operations/change-registration with `registration`,
    `status` from the value `cancelled`

  Outcomes:
  - [forbidden]
    - ./error shows "Something went wrong. Try again."
  - [past]
    - raises refused with `message` "This day is past."
    - closes
  - [!confirm]
    - nothing: `status` is `cancelled`
  - [cancel]
    - raises done
    - closes

## Page Shared schedule

Route:
- `/shared/<token>`, signed in or not.

View:
1. [header] Component Header, /core/ui/component-header, with `signed_out`
   from the value `true`, and `association` from that of the last
   ./show/schedule, none when ./invalid shows.
2. [content] Area; initially empty.
   1. [weeks] Component Weeks, with what the last of ./show/schedule,
      ./more-weeks/schedule and ./new-day/schedule returned, an empty
      `absences`, `today` from `today(association, now)`, with the
      `association` it returned and the `now` of its run, and `viewer` from
      the value `none`.
   2. [invalid] "This link is no longer valid."
3. [error] Message; initially hidden.

Rules:
- [status] It answers 200, the link valid or not.
- [scroll-today] Once ./show/schedule, it is scrolled as
  /planning/ui/page-schedule/scroll-today.

Events:
- [show] On arrival:
  - runs /planning/operations/get-shared-schedule with `dates` from the
    value `none`

  Outcomes:
  - [unknown]
    - ./content shows only ./invalid
  - [!long]
    - nothing: `dates` is none
  - [schedule]
    - ./content shows only ./weeks

- [more-weeks] On more from ./weeks:
  - runs /planning/operations/get-shared-schedule with `dates` from
    `more-dates(schedule.dates)`, `schedule` being that of ./weeks

  Outcomes:
  - [unknown]
    - ./content shows only ./invalid
    - ./error hidden
  - [!long]
    - nothing: ./weeks hold at most 168 dates
  - [schedule]
    - ./weeks show what it returned
    - ./error hidden

- [new-day] On every minute, while ./weeks show, when
  `today(association, now)` is no longer their `today`, `association` being
  that of the last ./show/schedule:
  - runs /planning/operations/get-shared-schedule with `dates` from those of
    the `schedule` of ./weeks

  Outcomes:
  - [unknown]
    - ./content shows only ./invalid
    - ./error hidden
  - [!long]
    - nothing: ./weeks hold at most 168 dates
  - [schedule]
    - ./weeks show what it returned

  No answer:
  - [failed]
    - ./weeks stay as they are
