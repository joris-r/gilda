# Operations

## List my associations

Cases:…
× - [listed] The associations the user is a member of, each
×   with their role there, their upcoming and obsolete registrations,
×   and its planning period, if any.
×   - [upcoming] The upcoming registrations are the user's registrations
×     dated today or later and not obsolete, sorted by date, then start:
×     - every proposed one;
×     - the confirmed ones up to the later of 27 days after today and,
×       when the association has a planning period, its last date.
×   - [obsolete] The obsolete registrations are the user's obsolete
×     registrations dated today or later, sorted by date, then start.
- [listed] The associations the user is a member of, each with their
  role there, its horizon, their upcoming and obsolete registrations,
  and its planning period, if any.
  - [horizon] The horizon is the last date of
    /planning/operations/get-schedule/default for the association.
  - [upcoming] The upcoming registrations are the user's registrations
    dated from today to the horizon, `proposed` or `confirmed` and not
    obsolete, sorted by date, then start.
  - [obsolete] The obsolete registrations are the user's obsolete
    registrations dated from today to the horizon, sorted by date,
    then start.
  - [away] Each upcoming registration says whether one of the user's
    absences covers it, as /planning/model/absence defines it.
