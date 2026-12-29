# Planning: model

## Planning

Part:
- /common/technical/server

State:
- `slots: set of /planning/model/slot`, each deleted with its association.
- `closures: set of /planning/model/closure`, each deleted with its
  association.
- `planning_periods: set of /planning/model/planning-period`, each deleted
  with its association.
- `preferences: set of /planning/model/preference`, each deleted with its
  slot.
- `absences: set of /planning/model/absence`, each deleted with its
  association.
- `notes: set of /planning/model/note`, each deleted with its association.
- `registrations: set of /planning/model/registration`, each deleted with
  its association.
- `share_links: set of /planning/model/sharelink`, each deleted with its
  association.

Invariants:
- [slot-single] No two slots have the same `association`, `weekday` and
  `hours`.
- [period-single] No two planning periods have the same `association`.
- [preference-single] No two preferences have the same `user` and
  `slot`.
- [preference-member] The `user` of a preference is a member of its
  slot's association.
- [absence-member] The `user` of an absence is a member of its
  association.
- [note-single] No two notes have the same `user` and `association`.
- [note-member] The `user` of a note is a member of its association.
- [registration-single] No two registrations that are not `cancelled`
  have the same `association`, `date` and `hours`.
- [link-single] No two share links have the same `association`.
- [link-token] No two share links have the same `token`.

## Date range

Whole days, the first and the last included, in the association's
timezone.

Fields:
- `first: date`
- `last: date`

Invariants:
- [order] `last` is not before `first`.

Definitions:
- [within]
  `within(date: date, dates: /planning/model/date-range): boolean`:
  `date` is neither before `dates.first` nor after `dates.last`.

## Weekday

One of:
- `monday`
- `tuesday`
- `wednesday`
- `thursday`
- `friday`
- `saturday`
- `sunday`

## Time of day

A time of day, to the minute, in the association's timezone.

Fields:
- `hour: integer`, 0 to 23.
- `minute: integer`, 0 to 59.

## Hours

Fields:
- `start: /planning/model/time-of-day`
- `end: /planning/model/time-of-day`

Invariants:
- [order] `start` is before `end`.

## Slot

A regular weekly opening of an association.

Entity:
- `association: /core/model/association`
- `weekday: /planning/model/weekday`
- `hours: /planning/model/hours`

## Closure

Days when an association is closed.

Entity:
- `association: /core/model/association`
- `dates: /planning/model/date-range`
- `label: /planning/model/label`

## Label

Why the association is closed; empty when not said.

Subset of:
- `string`

Invariants:
- [long] At most 200 characters (Unicode code points).
- [line] No line break.

## Planning period

The dates the managers ask the members to fill.

Fields:
- `association: /core/model/association`
- `dates: /planning/model/date-range`

## Occurrence

A slot on one date; not stored.

Fields:
- `association: /core/model/association`
- `date: date`, in the association's timezone.
- `hours: /planning/model/hours`

Definitions:
- [slot-of]
  `slot-of(occurrence: /planning/model/occurrence, planning: /planning/model/planning): optional /planning/model/slot`:
  the one of `planning.slots` with the association and the hours of `occurrence`,
  on the weekday of its date; none when there is none.
- [occurs]
  `occurs(occurrence: /planning/model/occurrence, planning: /planning/model/planning): boolean`:
  all of:
  - `slot-of(occurrence, planning)` is not none;
  - no `closure` of `planning.closures` has both
    `occurrence.association` and `within(occurrence.date, closure.dates)`.

## Preference

What a member says of a slot; without one, they have said nothing.

Fields:
- `user: /core/model/user`
- `slot: /planning/model/slot`
- `value: one of preferred, possible, unavailable`

## Absence

Days when a member is away.

Entity:
- `association: /core/model/association`
- `user: /core/model/user`
- `dates: /planning/model/date-range`

Definitions:
- [covers]
  `covers(absence: /planning/model/absence, registration: /planning/model/registration, planning: /planning/model/planning): boolean`:
  all of:
  - `registration` has the association and the user of `absence`;
  - `within(registration.date, absence.dates)`;
  - `active(registration, planning)`.

## Note

A member's standing instructions for the managers.

Fields:
- `association: /core/model/association`
- `user: /core/model/user`
- `text: /planning/model/note-text`

## Note text

Subset of:
- `string`

Invariants:
- [trimmed] Neither empty nor starting or ending with a blank
  character.
- [line] No line break.
- [long] At most 200 characters (Unicode code points).

## Registration

A member's commitment on an occurrence.

Entity:
- `association: /core/model/association`
- `user: /core/model/user`, who may have left the association since.
- `date: date`, in the association's timezone.
- `hours: /planning/model/hours`
- `status: /planning/model/status`
- `created_at: time`

Definitions:
- [obsolete]
  `obsolete(registration: /planning/model/registration, planning: /planning/model/planning): boolean`:
  `registration` is not `cancelled`, and
  `occurs(o, planning)` is `false`, `o` being the occurrence with its
  association, date and hours.
- [active]
  `active(registration: /planning/model/registration, planning: /planning/model/planning): boolean`:
  `registration` is neither `cancelled` nor obsolete.
- [registration-count]
  `registration-count(user: /core/model/user, association: /core/model/association, planning: /planning/model/planning): integer`:
  how many of `planning.registrations` have `user` and `association`,
  are active, and are dated within the dates of the association's
  planning period; 0 without one.
- [registration-name]
  `registration-name(registration: /planning/model/registration, core: /core/model/core): /core/model/name`:
  the `name` of the one of `core.memberships` with its user and association;
  without one, `registration.user.display_name`.

## Status

One of:
- `proposed`, asked of the member, not yet confirmed.
- `confirmed`, the member is committed.
- `cancelled`, withdrawn: the occurrence is free again.

## ShareLink

An association's read-only link to its Schedule.

Fields:
- `association: /core/model/association`
- `token: string`, what the link holds; it does not expire.

## Schedule

What an association's Schedule holds between two dates; not stored.

Fields:
- `dates: /planning/model/date-range`
- `occurrences: set of /planning/model/occurrence`
- `obsolete: set of /planning/model/registration`, those that no longer
  have an occurrence.
- `closures: set of /planning/model/closure`
- `closed_days: set of date`, the days that a closure leaves without
  their occurrences.
- `period: optional /planning/model/date-range`, the planning period.

Definitions:
- [schedule-of]
  `schedule-of(association: /core/model/association, dates: /planning/model/date-range, planning: /planning/model/planning): /planning/model/schedule`:
  - `dates`: `dates`;
  - `occurrences`: each occurrence `<occurrence>` of `association` such
    that `within(<occurrence>.date, dates)` and
    `occurs(<occurrence>, planning)`;
  - `obsolete`: each of `planning.registrations` of `association`,
    `<registration>`, such that `within(<registration>.date, dates)` and
    `obsolete(<registration>, planning)`;
  - `closures`: each of `planning.closures` of `association` whose dates
    share a date with `dates`;
  - `closed_days`: each date of `dates` that is within the dates of a
    closure of `association` and on the weekday of one of its slots;
  - `period`: the dates of the planning period of `association`; none
    without one.
- [default-dates]
  `default-dates(association: /core/model/association, planning: /planning/model/planning, now: time): /planning/model/date-range`:
  whole weeks, from Monday to Sunday:
  - the first is the week before that of `today(association, now)`;
  - the last is the sixth, or, when it is later, the week after the one
    that holds the last date of the planning period of `association`,
    but never later than the 24th.
- [more-dates]
  `more-dates(dates: /planning/model/date-range): /planning/model/date-range`:
  the first is `dates.first`; the last is 28 days after `dates.last`, but
  never later than 167 days after `dates.first`.
- [stands-for]
  `stands-for(registration: /planning/model/registration, occurrence: /planning/model/occurrence, planning: /planning/model/planning): boolean`:
  all of:
  - `registration` has the association, the date and the hours of
    `occurrence`;
  - any of:
    - `registration` is not `cancelled`;
    - each of `planning.registrations` with them is `cancelled`, and none
      has a later `created_at`.
