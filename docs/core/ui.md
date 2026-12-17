# Core: UI

## Access

Statements:
- [signed-out] Signed out, every page but `/access`, `/shared/<token>`
  and Not found shows Sign in, at its own URL.
- [action] Signed out, an action of a screen, refused as
  /core/operations/general/signed-out, leads to Sign in.
- [return] Signing in on Sign in shows the page of its URL, signed in.
- [leads] Leading to Sign in leads to `/`, signed out.

## Header

Route:
- Every page.

Mockup:
- `../_design/header.html`

Shows:
- [!logo] the logo, leading to `/`;
- [name] when neither a path nor an association's name shows to the
  right of the logo, "Gilda" next to it, leading to `/`;
- [location] signed in, to the right of the logo, the path to where
  the user is: "My associations", leading to `/`, then:
  - My associations, Unknown association: nothing more;
  - Schedule, My availability, Slots, Association: the
    association's name, leading to its Schedule;
  - New association: "New association".
- [tabs] On Schedule, My availability, Slots and Association,
  under the path: "Schedule", "My availability", "Slots" and
  "Association", in French "Planning", "Mes disponibilités",
  "Créneaux" and "Association", leading to those screens; the current
  screen's tab is highlighted.
- [shared] On Shared schedule with a valid link, signed in or not: the
  association's name, leading nowhere, and the language selector alone
  at its right; no tabs.
- [title] Signed in, the path and the tabs stand for the screen's
  title; screens have no back link, except Unknown association and
  Not found.
- [menu] Signed in, at the right, the user's display name, opening a
  menu with the language selector, "Set a password" when the user has
  none or "Change my password" when they have one, "Change my name",
  "Delete my account" and "Sign out".
- [signed-out] Signed out, at the right, the language selector alone.

Actions:
- [language] The language selector switches between English and
  French; the choice is kept in the browser across visits and wins
  over /ui/language/default.
- [password] "Set a password" and "Change my password" open the dialog
  of that name: its proof, unless the request's session was granted
  when the page was shown, then New password and "Save". The proof:
  - [current] for a user with a password, Current password;
  - [code] for a user without one, "To confirm it's you, we will send
    a code to <email>." with "Send me a code"; once a code is sent,
    "We sent a 6-digit code to <email>. It is valid for 30 minutes.",
    Code and "Send a new code" in their place.
- [password-focus] When the dialog offers "Send me a code", it opens
  with the focus on it.
- [code-focus] Once a code is sent from the dialog, the focus is on
  Code.
- [send-code] "Send me a code" and "Send a new code" run
  /core/operations/request-sign-in-code with the user's email:
  - [code-sent] success: as /core/ui/header/code once a code is sent,
    with "A new code has been sent." after "Send a new code";
  - [code-too-many] /core/operations/request-sign-in-code/too-many:
    "Too many codes were sent to <email>. Try again in an hour.";
  - [code-not-sent] /core/operations/request-sign-in-code/not-sent:
    "We couldn't send the code. Try again later."
- [save] "Save" runs /core/operations/set-password with New password,
  and Current password or Code when shown:
  - [set] success: "Your password is set. Your other sessions are
    signed out."; the menu then has "Change my password", whose dialog
    shows Current password;
  - [short] /core/operations/set-password/short-password: "Use at
    least 8 characters.";
  - [long] /core/operations/set-password/long-password: "Use at most
    128 characters.";
  - [common] /core/operations/set-password/common-password: "This
    password is too common. Choose another.";
  - [no-proof] /core/operations/set-password/no-proof: the dialog
    shows the proof for the user as they are then, with "Confirm it's
    you to continue." above "Save";
  - [wrong-password] /core/operations/set-password/wrong-password:
    "Wrong password.";
  - [paused] /core/operations/set-password/paused: "Too many wrong
    passwords. Sign in again with a code, or try again in 15
    minutes.";
  - [invalid] /core/operations/set-password/invalid: "This code is no
    longer valid. Send a new code.";
  - [wrong-code] /core/operations/set-password/wrong-code: "Wrong
    code."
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
- [delete] "Delete my account" asks "Delete your account? You leave
  all your associations and your upcoming registrations are cancelled.
  This cannot be undone." with "Delete my account"; confirming runs
  /core/operations/delete-account and leads to Sign in.
- [sign-out] "Sign out" runs /core/operations/sign-out and leads to
  Sign in.

## Sign in

Route:
- Every page, signed out, as /core/ui/access/signed-out.

Mockup:
- `../_design/sign-in.html`

Statements:
- [title] Titled "Sign in or create an account".
- It has an email step, then a password step or a code step.

Shows:
- [email-step] First the email step: Email, filled with the URL's
  `email` parameter if any, "Shared computer (temporary sign-in)",
  unchecked, and "Continue".
- [password-step] The password step: the email, with "Change", leading
  back to the email step with Email and "Shared computer (temporary
  sign-in)" kept; Password and "Sign in"; then "Forgot your password?
  Get a code by email."
- [code-step] The code step: "We sent a 6-digit code to <email>. It is
  valid for 30 minutes.", the email with "Change", as on the password
  step; Display name, when the email has no account; Code and
  "Sign in"; then "Send a new code".
- [email-focus] The email step has the focus on Email, when the page
  opens and after "Change".
- [password-focus] The password step shows with the focus on Password.
- [code-focus] The code step shows with the focus on Display name when
  it is shown, else on Code; once "Send a new code" has sent one, on
  Code.
- [!shared-password] With "Shared computer (temporary sign-in)" checked,
  the browser is not offered to remember the password.

Actions:
- [continue] Clicking "Continue" runs /core/operations/look-up-email
  with Email:
  - [password] /core/operations/look-up-email/password: the password
    step;
  - [no-password] /core/operations/look-up-email/no-password: it sends
    a code, as /core/ui/sign-in/send;
  - [open] /core/operations/look-up-email/open: "No account uses
    <email> yet. We will send a code to create one." with
    "Send me a code", which sends a code, as /core/ui/sign-in/send;
  - [not-invited] /core/operations/look-up-email/not-invited: "No
    account uses <email>. This site is by invitation only: ask a
    manager of your association to add you as a member, then sign in
    again."
- [send] "Forgot your password? Get a code by email.", "Send me a
  code", the code sent on "Continue" and "Send a new code" run
  /core/operations/request-sign-in-code with the email:
  - [sent] success: the code step, with "A new code has been sent."
    after "Send a new code";
  - [too-many] /core/operations/request-sign-in-code/too-many: "Too
    many codes were sent to <email>. Try again in an hour.";
  - [not-sent] /core/operations/request-sign-in-code/not-sent: "We
    couldn't send the code. Try again later.";
  - [send-not-invited] /core/operations/request-sign-in-code/not-invited:
    as /core/ui/sign-in/not-invited.
- [sign-in] Clicking "Sign in" on the password step runs
  /core/operations/sign-in with the email, Password and "Shared
  computer (temporary sign-in)":
  - [signed-in] success: as /core/ui/access/return;
  - [wrong] /core/operations/sign-in/wrong or
    /core/operations/sign-in/long-password: "Wrong password." above
    "Sign in";
  - [paused] /core/operations/sign-in/paused: "Too many wrong
    passwords. Sign in with a code, or try again in 15 minutes." in
    the same place.
- [code-sign-in] Clicking "Sign in" on the code step runs
  /core/operations/sign-in-by-code with the email, Code, Display name
  when shown, and "Shared computer (temporary sign-in)":
  - [code-signed-in] success: as /core/ui/access/return;
  - [offer] success, on the first sign-in of a user without a password,
    as /core/operations/sign-in-by-code/first: the page then opens the
    dialog "Set a password" of /core/ui/header/password, with "Not
    now" in place of "Cancel";
  - [change-offer] success, for a user with a password, as
    /core/operations/sign-in-by-code/has-password: the page then opens
    the dialog "Change my password" of /core/ui/header/password, with
    "Not now" in place of "Cancel";
  - [no-name] /core/operations/sign-in-by-code/no-name, or a blank
    Display name: "Give your display name.";
  - [wrong-code] /core/operations/sign-in-by-code/wrong: "Wrong code.";
  - [invalid] /core/operations/sign-in-by-code/invalid: "This code is
    no longer valid. Send a new code.";
  - [code-not-invited] /core/operations/sign-in-by-code/not-invited:
    as /core/ui/sign-in/not-invited.

## Access link

Route:
- `/access?token=<token>`, opened from a sign-in link sent before
  sign-in codes.

Mockup:
- `../_design/sign-in.html`

Shows:
- [retired] Signed out: Sign in, with "Sign-in links are replaced by
  codes sent by email." above it; with a token, its Email is filled
  with the email /core/operations/look-up-access-link returns for it,
  if any.
- [signed-in] Signed in: My associations.
- [status] It answers 200, the link valid or not.

## New association

Route:
- `/association/new`

Mockup:
- `../_design/new-association.html`

Shows:
- [form] Name, Association identifier (the slug, after
  `/association/`), "Create association" and "Cancel".
- [follows] Until the user edits Association identifier, it holds the
  slug derived from Name, as /core/model/association defines it.
- [enabled] The button "Create association" is enabled only when Name
  is not blank and Association identifier is not empty.

Actions:
- [create] Clicking "Create association" runs
  /core/operations/create-association with the fields:
  - [created] success: the new association's Schedule shows;
  - [malformed] /core/operations/create-association/malformed-slug:
    "Use only lowercase letters, digits and hyphens, starting and
    ending with a letter or a digit.";
  - [taken] /core/operations/create-association/taken: "This
    association identifier is already taken."
- [cancel] "Cancel" leads to My associations.

## Association

Route:
- `/association/<slug>/association`

Mockup:
- `../_design/association.html`

Statements:
- [names] A member's <name> in this screen's labels, messages and
  questions is their member name, as it is after the operation; for an
  operation that ends their membership, as it was before.

Shows:
- [list] the members, managers first, then by member name; each with
  their member name, email and role.
- [not-joined] A member whose email is not confirmed shows "not joined
  yet".
- [first-five] With more than 5 members, the first 5 show, then "Show
  all <n> members", which shows the others; with 5 or fewer, all show,
  without the link.
- [manager] To a manager: "+ Add a member", an edit icon "Edit
  <name>" on each member, then "Rename the association", "Change the
  association identifier" and "Delete the association".
- [volunteer] To a volunteer: the members and their roles, without
  "Add a member", the edit icons, "Rename the association", "Change
  the association identifier" and "Delete the association".
- [own] To every member, on their own line: an icon "Change my name
  here".

Actions:
- [add] "Add a member" opens the dialog "Add a member": Display name,
  Email, Role (Volunteer by default), "Add member". It runs
  /core/operations/add-member with the fields:
  - [added] success: "<name> added.";
  - [already] /core/operations/add-member/already: "<name> is already
    a member.", <name> being the existing member's member name.
- [edit] The edit icon opens the dialog titled with the member's
  member name: their email; Role and "Save"; "Send an invitation";
  then "Remove from the association".
- [save] Clicking "Save" with another role runs
  /core/operations/change-role for the member, with Role:
  - [changed] success: "<name> is now <role>.";
  - [last-manager] /core/operations/change-role/last-manager: "An
    association keeps at least one manager."
- [same-role] Clicking "Save" with the same role closes the dialog
  and changes nothing.
- [invite] "Send an invitation" asks "Send <name> an invitation to
  <association> by email?" with "Send"; confirming runs
  /core/operations/send-invitation for the member:
  - [sent] success: "<name>'s invitation is sent.";
  - [not-sent] /core/operations/send-invitation/not-sent: "We couldn't
    send <name>'s invitation. Try again later."
- [remove] "Remove from the association" asks "Remove <name> from the
  association? Their upcoming registrations are cancelled." with
  "Remove"; confirming runs /core/operations/remove-member for the
  member:
  - [removed] success: "<name> is removed.";
  - [remove-last-manager] /core/operations/remove-member/last-manager: "An
    association keeps at least one manager.";
  - [themself] a manager who removes themself is led to My
    associations.
- [rename] "Rename the association" opens the dialog "Rename the
  association": Name, filled with the name, and "Save", enabled only
  when Name is not blank.
  - [renamed] A Name whose trimmed form is other than the association's
    current name runs /core/operations/update-association
    with Name alone;
    on success, the header shows the new name, and "The association is
    now <name>.", with the name as stored.
  - [same-name] A Name whose trimmed form is the association's current
    name closes the dialog and changes nothing.
- [change-slug] "Change the association identifier" opens the dialog
  "Change the association identifier": Association identifier, filled
  with the slug, and "Save", enabled only when it is not empty.
  - [slug-changed] A slug other than the association's current one
    runs /core/operations/update-association
    with Association identifier alone;
    on success, the screen moves to the new URL and shows "The
    association identifier is now <slug>."
  - [same-slug] The association's current slug closes the dialog and
    changes nothing.
  - [refused] A malformed or taken slug shows the message of
    /core/ui/new-association/malformed or
    /core/ui/new-association/taken.
- [delete] "Delete the association" asks "Delete <name>? Its schedule
  and its members' registrations are erased. This cannot be undone."
  with a field "Type the association's name to confirm" and "Delete",
  enabled only when the field holds exactly the <name> of the
  question, the name the screen shows, even when the association was
  renamed since the screen opened.
  Confirming runs /core/operations/delete-association, leads to My
  associations and shows "<name> is deleted."
  - [delete-focus] It opens with the focus on that field.
  - [delete-refused] Refused: Association shows again, as it now is.
  - [deleted-name] The <name> of "<name> is deleted." is the
    association's name when it was deleted.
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

## Unknown association

Mockup:
- `../_design/unknown-association.html`

Shows:
- [shown] A screen of an association whose slug is unknown, or of
  which the user is not a member, shows "This association does not
  exist or you are not a member.", then "Back to My associations",
  leading to My associations.
- [status] It answers 200.
