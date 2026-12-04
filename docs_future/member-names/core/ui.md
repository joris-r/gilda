# UI

## Header

- [menu] Signed in, at the right, the user's display name, opening a …
  menu with the language selector, "Set a password" when the user has …
× none or "Change my password" when they have one, "Delete my account"
×   and "Sign out".
  none or "Change my password" when they have one, "Change my name",
  "Delete my account" and "Sign out".
  Sign in. …
- [change-name] "Change my name" opens the dialog "Change my name": Display
  name, filled with the user's display name, and "Save", enabled only
  when Display name is not blank. "Save" with a Display name whose
  trimmed form is the user's display name, letter for letter, closes
  the dialog and changes nothing; with another, it runs
  /core/operations/change-display-name with Display name:
  - [changed] success: the header shows the new display name, and
    "You are now <name>.", with the name as stored;
  - [taken] /core/operations/change-display-name/taken: "Another member
    of <association> already has this name, or one too close to it.",
    with the association's name it answers.

## Members

Shows: …
× - [list] the members, managers first, then by display name; each with
×   their display name, email and role.
- [list] the members, managers first, then by member name; each with
  their member name, email and role.
- [manager] To a manager: "+ Add a member", an edit icon "Edit …
  <name>" on each member, then "Rename the association", "Change the …
  association identifier" and "Delete the association". …
- [own] To every member, on their own line: an icon "Change my name
  here".
Actions: …
- [names] A member's <name> in this screen's labels, messages and
  questions is their member name, as it is after the operation; for an
  operation that ends their membership, as it was before.
× - [edit] The edit icon opens the dialog titled with the member's
×   display name: their email; Role and "Save"; "Send an invitation";
×   then "Remove from the association".
- [edit] The edit icon opens the dialog titled with the member's
  member name: their email; Role and "Save"; "Send an
  invitation"; then "Remove from the association".
- [same-role] Clicking "Save" with the same role closes the dialog …
  and changes nothing. …
    association's name when it was deleted. …
- [local-name] "Change my name here" opens the dialog "My name in
  <association>": "Other members see this name here.", Name, filled
  with the user's member name, and "Save", enabled only
  when Name is not blank; with a local name, also "Use my display name
  (<display name>)".
  - [local-saved] "Save" with a Name whose trimmed form is other than
    the user's member name, letter for letter, runs
    /core/operations/set-local-name with Name; "Use my display name"
    runs it without a name. On success, the list shows the user's new
    member name, and "You are <name> here.", with the name as stored.
  - [local-same] "Save" with a Name whose trimmed form is the user's
    member name, letter for letter, closes the dialog and
    changes nothing.
  - [local-taken] /core/operations/set-local-name/taken: "Another
    member already has this name here, or one too close to it."
