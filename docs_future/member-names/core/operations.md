# Operations

## General

× - [malformed] An input other than `user` and `association` missing or
×   not of its type, a display name or a name whose trimmed form is not
×   a /core/model/name, or an email that is not valid or is longer than
×   /core/model/user/email-long allows: refused.
- [malformed] An input other than `user` and `association` missing or
  not of its type, a display name, a local name or a name whose
  trimmed form is not a /core/model/name, or an email that is not
  valid or is longer than /core/model/user/email-long allows: refused.
× - [trimmed] A display name or a name given is stored as its trimmed
×   form.
- [trimmed] A display name, a local name or a name given is stored as
  its trimmed form.
- [not-member] In an operation that applies it, a `member` who is not …
  a member of the association: refused. …
- [suffixes] In an operation that applies it, a member gets a member
  name in an association where another member has the same member
  name, or another member whose display name is the same has a variant
  of it as member name: each other member who has the same member name
  gets as local name their member name followed by `-<n>`, then the
  member does. The member name is first cut to its longest start that,
  followed by `-<n>`, fits /core/model/name/long, and trimmed; each
  `<n>` is the smallest number from 1 such that no member there has a
  member name the same as the result. The order among those members is left free.

## Add member

× 3. [existing-user] A user has this email: that user becomes a member
×    with the role, their display name unchanged.
× 4. [new-user] Otherwise: a user without a password is stored with the
×    display name and email, email not verified, and becomes a member
×    with the role.
3. [existing-user] A user has this email: that user becomes a member
   with the role, their display name unchanged; their local name is
   the display name given, unless it is their display name letter for
   letter.
4. [new-user] Otherwise: a user without a password is stored with the
   display name and email, email not verified, and becomes a member
   with the role, without a local name.

Then:
- [suffixes] After /core/operations/add-member/existing-user or
  /core/operations/add-member/new-user:
  /core/operations/general/suffixes applies.

## Set local name

Sets or clears the user's local name in the association.

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `local_name: optional string`

The new name is the local name given, else the user's display name.

Cases:
1. [member] /core/operations/general/member applies.
2. [same] The new name is the user's member name there, letter
   for letter: nothing changes.
3. [taken] The new name is the member name of another member there,
   or a variant of another member's display name: refused.
4. [set] Otherwise: the user's local name there is the local name
   given, or none when none is given or it is their display name,
   letter for letter.

## Change display name

Inputs:
- `user: /core/model/user`
- `display_name: string`

Cases:
1. [same] The display name given is the user's, letter for letter:
   nothing changes.
2. [taken] In an association where the user has no local name, the
   display name given is the member name of another member there, or a
   variant of another member's display name: refused; it
   answers that association's name, the first by name, as
   /ui/name-order.
3. [changed] Otherwise: the user's display name is the one given.

## Migrate member names

Trigger: once, when members got a member name in each association.

Cases:
- [existing] Each membership has no local name; then, in each
  association, for each group of several members whose member names
  are the same, /core/operations/general/suffixes applies to one of
  them, left free.
