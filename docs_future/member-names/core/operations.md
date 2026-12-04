# Operations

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
