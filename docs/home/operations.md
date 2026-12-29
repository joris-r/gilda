# Home: operations

Part:
- /common/technical/server

## List my associations

Inputs:
- `user: optional /core/model/user`
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [listed] Otherwise:
   - Result: `associations: set of /core/model/association`, those
     `user` is a member of, each `<association>` with:
     - the role and the name of `user` in it;
     - `today: date`, `today(<association>, now)`;
     - [horizon] its horizon, the last date of
       `default-dates(<association>, planning, now)`;
     - [upcoming] the upcoming registrations of `user` in it, each
       `<registration>` such that `active(<registration>, planning)`, dated
       from `today(<association>, now)` to the horizon;
     - [away] each `<registration>` of them such that
       `covers(<absence>, <registration>, planning)`, `<absence>` being an
       absence of `user`;
     - [obsolete] the registrations of `user` in it, each `<registration>`
       such that `obsolete(<registration>, planning)`, dated from
       `today(<association>, now)` to the horizon;
     - [period] the dates of its planning period and
       `registration-count(user, <association>, planning)`; none without a
       planning period.
