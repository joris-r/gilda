# UI

## My associations

The summary of an association shows: …
× - [obsolete] first, its obsolete registrations, each followed by
×   "this slot no longer takes place." and "OK";
× - [upcoming] then its upcoming registrations; a proposed one is marked
×   "?" and has "Confirm";
- [soon] first, its obsolete and upcoming registrations dated up to 6
  days after today, by date, then start;
- [later] then, when there are, under "Later", in French "Plus tard",
  the later ones, by date, then start;
- [obsolete] an obsolete registration is followed by "this slot no
  longer takes place." and "OK";
- [proposed] a proposed registration is marked "?" and followed by
  "proposed to you, confirm or cancel it.", in French "proposé, à
  confirmer ou annuler.";
- [away] an upcoming registration that one of the user's absences
  covers is followed by "you're away that day.", in French "absence
  prévue ce jour-là.";
× - [registration] each registration shows its date and times, then its
×   name, then its action;
- [registration] each registration shows its date and times, then its
  name, then its notes, the proposed one first, and its action, if
  any, then "›";
- [until] then, with an upcoming registration, "Until <horizon>", in
  French "Jusqu'au <horizon>";
× - [no-upcoming] otherwise, with no upcoming registration: "No upcoming
×   registration."
- [no-upcoming] otherwise, with no upcoming registration: "No upcoming
  registration until <horizon>.", in French "Aucune inscription à
  venir jusqu'au <horizon>."

Actions: …
× - [confirm] "Confirm" runs /planning/operations/change-registration on
×   the registration, in its association, confirming.
- [schedule-link] A registration, its "OK" excepted, leads to the
  association's Schedule at its date, start and end, as
  /planning/ui/schedule/arrive.
