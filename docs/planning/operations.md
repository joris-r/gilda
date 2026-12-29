# Planning: operations

Part:
- /common/technical/server

Initial state:
- [empty] Planning stores nothing.

## Show slots

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [shown] Otherwise:
   - Result:
     - `association: /core/model/association`, `association`;
     - `manages: boolean`,
       `is-manager(user, association, core.memberships)`;
     - `period: optional /planning/model/date-range`, the dates of its
       planning period;
     - `closures: set of /planning/model/closure`, those of
       `association` whose last date is not before
       `today(association, now)`;
     - `slots: set of /planning/model/slot`, those of `association`;
     - [link] `token: optional string`, that of its share link; none
       when not `is-manager(user, association, core.memberships)`.

## Add slot

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `weekday: /planning/model/weekday`
- `hours: /planning/model/hours`

Cases:
1. [signed-out] When `user` is none.
2. [manager] When not
   `is-manager(user, association, core.memberships)`.
3. [exists] When a slot of `association` has `weekday` and `hours`.
4. [added] Otherwise:
   - Effect: a new slot: `association`, `weekday`, `hours`.

## Edit slot

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `slot: /planning/model/slot`
- `weekday: /planning/model/weekday`
- `hours: /planning/model/hours`

Cases:
1. [signed-out] When `user` is none.
2. [manager] When not
   `is-manager(user, association, core.memberships)`.
3. [unknown] When `slot` is not a slot of `association`.
4. [exists] When another slot of `association` has `weekday` and
   `hours`.
5. [edited] Otherwise:
   - Effect:
     - `slot.weekday` is `weekday`;
     - `slot.hours` is `hours`.

## Delete slot

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `slot: /planning/model/slot`

Cases:
1. [signed-out] When `user` is none.
2. [manager] When not
   `is-manager(user, association, core.memberships)`.
3. [unknown] When `slot` is not a slot of `association`.
4. [deleted] Otherwise:
   - Effect: `slot` and its preferences are deleted.

## Add closure

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `dates: /planning/model/date-range`
- `label: /planning/model/label`
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [manager] When not
   `is-manager(user, association, core.memberships)`.
3. [past] When `dates.last` is before `today(association, now)`.
4. [added] Otherwise:
   - Effect: a new closure: `association`, `dates`, `label`.

## Edit closure

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `closure: /planning/model/closure`
- `dates: /planning/model/date-range`
- `label: /planning/model/label`
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [manager] When not
   `is-manager(user, association, core.memberships)`.
3. [unknown] When `closure` is not a closure of `association`.
4. [past] When `dates.last` is before `today(association, now)`.
5. [edited] Otherwise:
   - Effect:
     - `closure.dates` is `dates`;
     - `closure.label` is `label`.

## Delete closure

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `closure: /planning/model/closure`

Cases:
1. [signed-out] When `user` is none.
2. [manager] When not
   `is-manager(user, association, core.memberships)`.
3. [unknown] When `closure` is not a closure of `association`.
4. [deleted] Otherwise:
   - Effect: `closure` is deleted.

## Set planning period

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `dates: /planning/model/date-range`

Cases:
1. [signed-out] When `user` is none.
2. [manager] When not
   `is-manager(user, association, core.memberships)`.
3. [set] Otherwise:
   - Effect:
     - the planning period of `association`, if any, is deleted;
     - a new planning period: `association`, `dates`.

## Clear planning period

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`

Cases:
1. [signed-out] When `user` is none.
2. [manager] When not
   `is-manager(user, association, core.memberships)`.
3. [cleared] Otherwise:
   - Effect: the planning period of `association`, if any, is deleted.

## Show members' preferences

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`

Cases:
1. [signed-out] When `user` is none.
2. [manager] When not
   `is-manager(user, association, core.memberships)`.
3. [shown] Otherwise:
   - Result:
     - `members: set of /core/model/membership`, those of `association`;
     - `slots: set of /planning/model/slot`, those of `association`;
     - `preferences: set of /planning/model/preference`, those on these
       slots.

## Show availability

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [shown] Otherwise:
   - Result:
     - `association: /core/model/association`, `association`;
     - `viewer: /core/model/user`, `user`;
     - `slots: set of /planning/model/slot`, those of `association`;
     - `preferences: set of /planning/model/preference`, those of `user`
       on these slots;
     - `absences: set of /planning/model/absence`, those of `user` in
       `association` whose last date is not before
       `today(association, now)`;
     - `note: optional /planning/model/note-text`, that of the note of
       `user` in `association`.

## Set preference

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `member: /core/model/user`
- `slot: /planning/model/slot`
- `value: optional one of preferred, possible, unavailable`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [other]
   - When all of:
     - `member` is not `user`;
     - not `is-manager(user, association, core.memberships)`.
4. [unknown] When `slot` is not a slot of `association`.
5. [not-member] When not
   `is-member(member, association, core.memberships)`.
6. [deleted] When `value` is none:
   - Effect: the preference of `member` on `slot`, if any, is deleted.
7. [set] Otherwise:
   - Effect:
     - the preference of `member` on `slot`, if any, is deleted;
     - a new preference: `member`, `slot`, `value`.

## Add absence

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `dates: /planning/model/date-range`
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [past] When `dates.last` is before `today(association, now)`.
4. [overlap] When an absence of `user` in `association` shares with
   `dates` a date that is not before `today(association, now)`.
5. [added] Otherwise:
   - Effect: a new absence: `association`, `user`, `dates`.
   - Result: `registrations: set of /planning/model/registration`, each
     registration `<registration>` of `user` in `association` such that
     `active(<registration>, planning)` and
     `within(<registration>.date, dates)`, dated not before
     `today(association, now)`.

## Edit absence

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `absence: /planning/model/absence`
- `dates: /planning/model/date-range`
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [unknown] When `absence` is not an absence of `user` in
   `association`.
4. [past] When `dates.last` is before `today(association, now)`.
5. [overlap] When another absence of `user` in `association` shares with
   `dates` a date that is not before `today(association, now)`.
6. [edited] Otherwise:
   - Effect: `absence.dates` is `dates`.
   - Result: `registrations: set of /planning/model/registration`, each
     registration `<registration>` of `user` in `association` such that
     `active(<registration>, planning)`,
     `within(<registration>.date, dates)` and not
     `within(<registration>.date, absence.dates)`, dated not before
     `today(association, now)`.

## Delete absence

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `absence: /planning/model/absence`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [unknown] When `absence` is not an absence of `user` in
   `association`.
4. [deleted] Otherwise:
   - Effect: `absence` is deleted.

## Cancel registrations

Cancels several of the user's registrations at once.

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `registrations: set of /planning/model/registration`
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [not-own] When one of `registrations` is not a registration of `user`
   in `association`.
4. [cancelled] Otherwise:
   - Effect: the status of each of `registrations` dated not before
     `today(association, now)` is `cancelled`.

## Set note

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `text: /planning/model/note-text`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [set] Otherwise:
   - Effect:
     - the note of `user` in `association`, if any, is deleted;
     - a new note: `association`, `user`, `text`.

## Delete note

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [deleted] Otherwise:
   - Effect: the note of `user` in `association`, if any, is deleted.

## Get schedule

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `dates: optional /planning/model/date-range`
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [long] When `dates` is not none and holds more than 168 dates.
4. [schedule] Otherwise:
   - Result:
     - `association: /core/model/association`, `association`;
     - `today: date`, `today(association, now)`;
     - `viewer: /core/model/user`, `user`;
     - `schedule: /planning/model/schedule`,
       `schedule-of(association, <dates>, planning)`, `<dates>` being
       `dates`, or `default-dates(association, planning, now)` when it is
       none;
     - `registrations: map from /planning/model/occurrence to /planning/model/registration`,
       to each occurrence `<occurrence>` of `schedule`, any registration
       `<registration>` such that
       `stands-for(<registration>, <occurrence>, planning)`; an
       occurrence without one is left out;
     - `names: map from /planning/model/registration to /core/model/name`,
       to each registration `<registration>` of `registrations` and of
       `schedule.obsolete`, `registration-name(<registration>, core)`;
     - `absences: map from /planning/model/registration to /planning/model/absence`,
       to each registration `<registration>` of `user` in
       `registrations`, any absence `<absence>` such that
       `covers(<absence>, <registration>, planning)`; a registration
       without one is left out.

## Show occurrence

What may be done with an occurrence or an obsolete registration.

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `date: date`
- `hours: /planning/model/hours`
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [past] When `date` is before `today(association, now)`.
4. [no-occurrence]
   - When all of:
     - not `occurs(<occurrence>, planning)`, `<occurrence>` being the
       occurrence with `association`, `date` and `hours`;
     - no registration of `association` that is not `cancelled` has
       `date` and `hours`.
5. [volunteer] When not
   `is-manager(user, association, core.memberships)`:
   - Result:
     - `occurs: boolean`, `occurs(<occurrence>, planning)`,
       `<occurrence>` being the occurrence with `association`, `date` and
       `hours`;
     - `registration: optional /planning/model/registration`, the one of
       `association` that is not `cancelled` with `date` and `hours`;
     - `name: optional /core/model/name`,
       `registration-name(<registration>, core)`, `<registration>` being
       that registration, if any.
6. [manager] Otherwise:
   - Result:
     - `occurs`, `registration` and `name`, as
       /planning/operations/show-occurrence/volunteer gives them;
     - `members: set of /core/model/membership`, those of `association`,
       each `<membership>` with:
       - [count] `registration-count(<membership>.user, association, planning)`;
         none without a planning period;
       - [preference] the value of its user's preference on
         `slot-of(<occurrence>, planning)`, `<occurrence>` being the
         occurrence with `association`, `date` and `hours`; none without
         one;
       - [absence] the dates of any absence `<absence>` of its user in
         `association` such that `within(date, <absence>.dates)`; none
         without one;
       - [note] the text of its user's note in `association`; none
         without one.

## Register

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `member: /core/model/user`
- `date: date`
- `hours: /planning/model/hours`
- `replacing: optional /planning/model/registration`, the one it is to
  replace; it may name none, which replaces nothing.
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [other]
   - When all of:
     - `member` is not `user`;
     - not `is-manager(user, association, core.memberships)`.
4. [not-member] When not
   `is-member(member, association, core.memberships)`.
5. [past] When `date` is before `today(association, now)`.
6. [no-occurrence] When not `occurs(<occurrence>, planning)`,
   `<occurrence>` being the occurrence with `association`, `date` and
   `hours`.
7. [held] When a registration of `association` that is not `cancelled` has
   `member`, `date` and `hours`.
8. [taken] When a registration of `association` that is not `cancelled` and
   is not `replacing` has `date` and `hours`.
9. [self] When `member` is `user`:
   - Effect:
     - the registration of `association` that is not `cancelled` with
       `date` and `hours`, if any, becomes `cancelled`;
     - a new registration: `association`, `member`, `date`, `hours`,
       `confirmed`, `created_at` `now`.
10. [proposed] Otherwise:
    - Effect:
      - the registration of `association` that is not `cancelled` with
        `date` and `hours`, if any, becomes `cancelled`;
      - a new registration: `association`, `member`, `date`, `hours`,
        `proposed`, `created_at` `now`.

## Change registration

Confirms or cancels a registration.

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `registration: /planning/model/registration`
- `status: one of confirmed, cancelled`
- `now: time`

Cases:
1. [signed-out] When `user` is none.
2. [member] When not
   `is-member(user, association, core.memberships)`.
3. [unknown] When `registration` is not a registration of `association`.
4. [forbidden]
   - When all of:
     - `registration.user` is not `user`;
     - not `is-manager(user, association, core.memberships)`.
5. [past] When `registration.date` is before `today(association, now)`.
6. [already] When `registration.status` is `status`.
7. [confirm]
   - When all of:
     - `status` is `confirmed`;
     - `registration.status` is `proposed`;
     - `active(registration, planning)`.
   - Effect: `registration.status` is `confirmed`.
8. [cancel] When `status` is `cancelled`:
   - Effect: `registration.status` is `cancelled`.
9. [other] Otherwise.

## Create share link

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`

Cases:
1. [signed-out] When `user` is none.
2. [manager] When not
   `is-manager(user, association, core.memberships)`.
3. [created] Otherwise:
   - Effect:
     - the share link of `association`, if any, is deleted;
     - a new share link: `association`, any `token` that no share link
       has.

## Revoke share link

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`

Cases:
1. [signed-out] When `user` is none.
2. [manager] When not
   `is-manager(user, association, core.memberships)`.
3. [revoked] Otherwise:
   - Effect: the share link of `association`, if any, is deleted.

## Get shared schedule

Inputs:
- `token: string`
- `dates: optional /planning/model/date-range`
- `now: time`

Cases:
1. [unknown] When no share link has `token`.
2. [long] When `dates` is not none and holds more than 168 dates.
3. [schedule] Otherwise:
   - Result:
     - `association: /core/model/association`, `<association>`, that of
       the share link with `token`;
     - `today: date`, `today(<association>, now)`;
     - `schedule: /planning/model/schedule`,
       `schedule-of(<association>, <dates>, planning)`, `<dates>` being
       `dates`, or `default-dates(<association>, planning, now)` when it
       is none;
     - `registrations: map from /planning/model/occurrence to /planning/model/registration`,
       to each occurrence `<occurrence>` of `schedule`, any registration
       `<registration>` such that
       `stands-for(<registration>, <occurrence>, planning)`; an
       occurrence without one is left out;
     - `names: map from /planning/model/registration to /core/model/name`,
       to each registration `<registration>` of `registrations` and of
       `schedule.obsolete`, `registration-name(<registration>, core)`.

## Remove member

Refines:
- /core/operations/remove-member

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`
- `member: /core/model/user`
- `now: time`

Cases:
1. [signed-out] /core/operations/remove-member/signed-out applies.
2. [manager] /core/operations/remove-member/manager applies.
3. [not-member] /core/operations/remove-member/not-member applies.
4. [last-manager] /core/operations/remove-member/last-manager applies.
5. [left] /core/operations/remove-member/left applies, and:
   - Effect:
     - each registration of `member` in `association` dated not before
       `today(association, now)` becomes `cancelled`;
     - the preferences of `member` on the slots of `association` are
       deleted;
     - the absences and the note of `member` in `association` are deleted.
6. [removed] /core/operations/remove-member/removed applies, and:
   - Effect:
     - each registration of `member` in `association` dated not before
       `today(association, now)` becomes `cancelled`;
     - the preferences of `member` on the slots of `association` are
       deleted;
     - the absences and the note of `member` in `association` are deleted.

## Delete account

Refines:
- /core/operations/delete-account

Inputs:
- `user: optional /core/model/user`
- `now: time`

Cases:
1. [signed-out] /core/operations/delete-account/signed-out applies.
2. [deleted] /core/operations/delete-account/deleted applies, and:
   - Effect:
     - each registration `<registration>` of `user` dated not before
       `today(<registration>.association, now)` becomes `cancelled`;
     - the preferences, the absences and the notes of `user` are deleted.

## Delete association

Refines:
- /core/operations/delete-association

Inputs:
- `user: optional /core/model/user`
- `association: /core/model/association`

Cases:
1. [signed-out] /core/operations/delete-association/signed-out applies.
2. [manager] /core/operations/delete-association/manager applies.
3. [deleted] /core/operations/delete-association/deleted applies, and:
   - Effect: the slots of `association`, their preferences, and the
     closures, planning period, absences, notes, registrations and share
     link of `association` are deleted.
