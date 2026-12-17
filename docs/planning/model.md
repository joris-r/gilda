# Planning: model

## Time zone

Meaning:
- The dates and times of an association's slots, closures, planning
  period and registrations are in its timezone.

Definitions:
- Today: the current date in the association's timezone.

## Slot

Meaning:
- A regular weekly opening of an association.

Fields:
- `id: /core/model/id`
- `association: /core/model/association`
- `weekday: one of monday, tuesday, wednesday, thursday, friday,
  saturday, sunday`
- `start: time`, a time of day, to the minute.
- `end: time`, a time of day, to the minute.

Invariants:
- [order] Start before end.
- [single] At most one per association, weekday, start and end.

## Closure

Meaning:
- A period of whole days when an association is closed.

Fields:
- `id: /core/model/id`
- `association: /core/model/association`
- `first: date`
- `last: date`
- `label: string`, empty when it has none.
  - [label-long] At most 200 characters (Unicode code points).
  - [label-line] No line break (/core/model/name).

Invariants:
- [order] Last on or after first.

## Planning period

Meaning:
- The dates the managers ask the members to fill.

Fields:
- `association: /core/model/association`
- `first: date`
- `last: date`

Invariants:
- [order] Last on or after first.
- [single] At most one per association.

## Occurrence

Meaning:
- Not stored: a slot on a date of its weekday, unless a closure of the
  association covers that date.

Fields:
- `association: /core/model/association`
- `date: date`
- `start: time`
- `end: time`

Definitions:
- Identity of an occurrence: its association, date, start and end.
- Slot of an occurrence: the slot of its weekday, start and end.

## Preference

Meaning:
- A member's choice on a slot; a member without one on a slot has
  stated none.

Fields:
- `user: /core/model/user`
- `slot: /planning/model/slot`
- `value: one of preferred, possible, unavailable`

Invariants:
- [member] `user` is a member of the slot's association.
- [single] At most one per member and slot.

## Absence

Meaning:
- A period of whole days when a member is away.

Fields:
- `id: /core/model/id`
- `association: /core/model/association`
- `user: /core/model/user`
- `first: date`
- `last: date`

Invariants:
- [member] `user` is a member of the association.
- [order] Last on or after first.

Definitions:
- Registrations an absence covers: its user's registrations in its
  association, `proposed` or `confirmed` and not obsolete, dated from
  its first to its last date.

## Note

Meaning:
- A member's standing instructions for the managers.

Fields:
- `association: /core/model/association`
- `user: /core/model/user`
- `text: string`
  - [text] Neither blank nor starting or ending with a blank character
    (/core/model/name), on one line (/core/model/name/line), at most
    200 characters (Unicode code points).

Invariants:
- [member] `user` is a member of the association.
- [single] At most one per member and association.

## Registration

Meaning:
- The state of a member's commitment on an occurrence.

Fields:
- `id: /core/model/id`
- `association: /core/model/association`
- `user: /core/model/user`, a member of the association when the
  registration was created.
- `date: date`, that of the occurrence.
- `start: time`, that of the occurrence.
- `end: time`, that of the occurrence.
- `status: one of proposed, confirmed, cancelled`:
  - `proposed`: asked of the member, not yet confirmed;
  - `confirmed`: the member is committed;
  - `cancelled`: the commitment is withdrawn; the occurrence is free
    again.
- `created_at: /core/model/instant`

Invariants:
- [single] An occurrence holds at most one registration that is not
  cancelled.

Definitions:
- Obsolete registration: a registration that is not cancelled, when no
  occurrence has its date, start and end.
- Registration count of a member: the number of their registrations
  dated within the planning period, both dates included, `proposed` or
  `confirmed`, and not obsolete.
- Name of a registration: the member name of its user in the
  association while they are a member of it, else their display name.

## ShareLink

Meaning:
- An association's read-only link to its Schedule.

Fields:
- `association: /core/model/association`
- `token: string`, random.
  - [token] Unique.

Invariants:
- [single] At most one per association.
- [!lasting] It does not expire.

## State

Meaning:
- What planning adds to /core/model/state for the software to store.

Fields:
- `slots: set of /planning/model/slot`
- `closures: set of /planning/model/closure`
- `planning_periods: set of /planning/model/planning-period`
- `preferences: set of /planning/model/preference`
- `absences: set of /planning/model/absence`
- `notes: set of /planning/model/note`
- `registrations: set of /planning/model/registration`
- `share_links: set of /planning/model/sharelink`
