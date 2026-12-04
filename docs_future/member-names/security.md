# Security

## Threats

### Association …

- [flood-invitations] A manager floods the invitation emails. …
  - Accepted: one email per request, without limit, to the members of …
    their associations, who are any address the manager adds, each …
    email holding the association's name the manager chose. …
- [impersonation] A member takes a name that passes for another
  member's.
  - Mitigated: a member's local name, or their display name where it
    is their member name, cannot be another member's member name, nor a variant of another member's display name.
    - /core/operations/set-local-name/taken
    - /core/operations/change-display-name/taken
  - Accepted: a name that looks like another, in other characters, or
    a variant of another member's local name; a name a manager gives
    in Add a member, suffixed when it is another member's; the past
    registrations of a former member, which show their display name,
    whatever they change it to; the Members list shows each member's
    email. A refusal tells whether a name is a variant of another
    member's display name, even one the association does not show.
