# Model

## Membership

- `role: one of manager, volunteer` …
- `local_name: optional /core/model/name`, the member's member name in
  the association when it is not their display name.
- [manager] An association with at least one member has at least one …
  manager. …
- [distinct-names] No two members of an association have the same
  member name in it.

A manager of an association is a user with a `manager` membership in …
it; a member, a user with any membership in it. …
A user's member name in an association is their local name there, if
any, else their display name. Two names are the same when they are equal
ignoring case. A variant of a name is a name the same as it, alone or
followed by `-` and digits, e.g. `Alice`, `alice` or `Alice-2`.
