# Home: UI

## My associations

Route:
- `/`, signed in.

Mockup:
- `../_design/my-associations.html`

Reads:
- /home/operations/list-my-associations

Shows:
- [list] Each association, by name as /ui/name-order: its name,
  leading to its Schedule, the user's role there, "MANAGER" or
  "VOLUNTEER", and "Schedule ›", in French "Planning ›", leading to its
  Schedule; then its Association summary.
- [none] With no association: "You are not a member of any association
  yet."
- [new] Below the list, "+ New association", leading to
  `/association/new`.

## Association summary

Statements:
- The summary of one association, as
  /home/operations/list-my-associations gives it.

Shows:
- [no-registration] First, when the association has a planning period
  that ends today or later and the user's registration count in it is
  0: "No registration yet for the planning period, <dates>." and
  "Choose your slots";
- [soon] then, its obsolete and upcoming registrations dated up to 6
  days after today, by date, then start;
- [later] then, when there are, under "Later", in French "Plus tard",
  the later ones, by date, then start;
- [obsolete] an obsolete registration is followed by "this slot no
  longer takes place." and "OK";
- [proposed] a proposed registration that is not obsolete is marked
  "?" and followed by "proposed to you, confirm or cancel it.", in
  French "proposé, à confirmer ou annuler.";
- [away] an upcoming registration that one of the user's absences
  covers is followed by "you're away that day.", in French "absence
  prévue ce jour-là.";
- [registration] each registration shows its date and times, then its
  name, then its notes, the proposed one first, and its action, if
  any, then "›";
- [until] then, with an upcoming registration, "Until <horizon>", in
  French "Jusqu'au <horizon>";
- [no-upcoming] last, when /home/ui/association-summary/no-registration
  does not show and no registration is upcoming: "No upcoming
  registration until <horizon>.", in French "Aucune inscription à
  venir jusqu'au <horizon>."
- [dates] Every date shows its year, e.g. "Thu 5 Nov 2026" for a
  registration; the period's dates write a year, or a month, they
  share once: "2–25 Nov 2026" within a month, "28 Oct – 25 Nov 2026"
  across months, "28 Dec 2026 – 8 Jan 2027" across years, and "2 Nov
  2026" for a single day.

Actions:
- [schedule-link] A registration, its "OK" excepted, leads to the
  association's Schedule at its date, start and end, as
  /planning/ui/schedule/arrive.
- [acknowledge] "OK" runs /planning/operations/change-registration on
  the registration, in its association, cancelling; it then no longer shows.
- [choose] "Choose your slots" leads to the association's Schedule at
  its planning period, as /planning/ui/schedule/period.
