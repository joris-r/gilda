# Home: ui

Part:
- /common/technical/page

## Page My associations

Route:
- `/`, signed in.

View:
1. [header] Component Header, /core/ui/component-header.
2. [associations] The associations of the last ./show/listed, in the
   alphabetical order of `sort-key(<association>.name)`.
   1. [association] An association.
      1. [name] Link: its name.
      2. [role] The user's role: "MANAGER" or "VOLUNTEER".
      3. [open-schedule] Link "Schedule ›", in French "Planning ›".
      4. [no-registration] When it has a planning period whose last date
         is not before the `today` of the association, and the registration
         count is 0: "No registration yet for the planning period,
         <dates>."
         1. [choose] Link "Choose your slots".
      5. [soon] Its obsolete and upcoming registrations dated up to 6
         days after the `today` of the association, by date, then start.
         1. [registration] A registration: its date and hours, the user's
            name in the association, its notes, its button, then "›".
         2. [acknowledge] On an obsolete registration: button "OK".
      6. [later] When there are, under "Later", in French "Plus tard":
         those dated later, by date, then start, each shown as in ./soon.
      7. [until] With an upcoming registration: "Until <horizon>", in
         French "Jusqu'au <horizon>".
      8. [no-upcoming] When ./no-registration does not show and no
         registration is upcoming: "No upcoming registration until
         <horizon>.", in French "Aucune inscription à venir jusqu'au
         <horizon>."
3. [none] When the last ./show/listed has no association: "You are not a
   member of any association yet."
4. [new] Link "+ New association".
5. [error] Message, in the association of the ./acknowledge clicked when
   it was refused, below ./new otherwise; initially hidden.

Rules:
- [obsolete] The note of an obsolete registration: "this slot no longer
  takes place."
- [proposed] A proposed registration that is not obsolete is marked "?",
  with the note "proposed to you, confirm or cancel it.", in French
  "proposé, à confirmer ou annuler."
- [away] The note of an upcoming registration that an absence covers:
  "you're away that day.", in French "absence prévue ce jour-là."; after
  that of ./proposed, "You're away that day.", in French "Absence prévue ce
  jour-là."
- [dates] Every date shows its year, e.g. "Thu 5 Nov 2026" for a
  registration; the dates of a period write once the year, or the month,
  they share: "2–25 Nov 2026", "28 Oct – 25 Nov 2026", "28 Dec 2026 – 8
  Jan 2027", and "2 Nov 2026" for a single day.

### show

On:
- arrival
- ./acknowledge-click/already
- ./acknowledge-click/cancel

Does:
- calls /home/api-server/list-my-associations

Outcomes:
- [listed]
  - ./associations show its associations

No answer:
- [!failed]
  - nothing: the answer comes with the page, or with the answer it follows

### schedule-click

On:
- click on a ./name
- click on an ./open-schedule

Does:
- goes to /planning/ui/page-schedule of the association

### registration-click

On:
- click on a ./registration, but on its
  ./acknowledge

Does:
- goes to /planning/ui/page-schedule of the association, at the date,
  the start and the end of the registration

### choose-click

On:
- click on a ./choose

Does:
- goes to /planning/ui/page-schedule of the association, at its planning
  period

### new-click

On:
- click on ./new

Does:
- goes to /core/ui/page-new-association

### acknowledge-click

On:
- click on an ./acknowledge

Does:
- calls /planning/api-server/change-registration with `association` from
  the association of the ./registration, `registration` from the
  ./registration, `status` from the value `cancelled`

Outcomes:
- [member], [unknown], [forbidden], [past]
  - ./error shows "Something went wrong. Try again."
- [!confirm], [!other]
  - nothing: `status` is `cancelled`
- [already], [cancel]
  - ./error hidden
