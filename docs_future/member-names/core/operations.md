# Operations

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
