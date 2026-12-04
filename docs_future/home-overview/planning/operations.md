# Operations

## Add absence

Then:…
× - [added] After no refusal: an absence is stored as the user's, with
×   the dates and an id no absence has.
- [added] After no refusal: an absence is stored as the user's, with
  the dates and an id no absence has; returns it, and the
  registrations it covers dated today or later, sorted by date, then
  start.

## Edit absence

Then:…
× - [edited] After no refusal: the absence takes the dates.
- [edited] After no refusal: the absence takes the dates; returns the
  registrations it covers dated today or later that it did not cover
  before, sorted by date, then start.

## Delete absence

## Cancel absence registrations

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `absence: /planning/model/absence`

Cases:
1. [member] /core/operations/general/member applies.
2. [unknown] The absence is not the user's in this association:
   refused.

Then:
- [cancelled] After no refusal: each registration the absence covers
  dated today or later becomes `cancelled`.
