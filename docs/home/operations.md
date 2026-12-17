# Home: operations

Statements:
- The statements, the rules of `All operations:` and the shared rules
  of /core/operations hold here too.

## List my associations

Inputs:
- `user: /core/model/user`

Cases:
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
  - [period] With a planning period, the user's registration count, as
    /planning/model/registration defines it.
