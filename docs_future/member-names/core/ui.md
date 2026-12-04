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
