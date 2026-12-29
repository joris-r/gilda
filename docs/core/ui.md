# Core: ui

Part:
- /common/technical/page

Default outcomes:
- [manager], [member], [not-member]
  - ./error shows "Something went wrong. Try again."

## Component Header

Given:
- `association: optional /core/model/association`: the one of the page;
  none unless the page gives one.
- `signed_out: boolean`: whether it shows as signed out, signed in or not;
  `false` unless the page gives it.

View:
1. [brand] Link: the logo, then "Gilda" when neither ./path nor ./shared
   shows.
2. [path] Area; initially hidden:
   1. [home] Link "My associations".
   2. [name] With an `association`: link, its name.
   3. [new] On Page New association: "New association".
3. [shared] When `signed_out`, with an `association`: its name.
4. [language] Selector "English" or "Français": the language of the page;
   in ./menu when ./menu shows.
5. [menu] Menu, named by the user's display name, closed; initially hidden.
   1. [password-entry] Button "Set a password" when the user has no
      password, "Change my password" otherwise.
   2. [name-entry] Button "Change my name".
   3. [delete-entry] Button "Delete my account".
   4. [sign-out] Button "Sign out".
6. [tabs] When ./path shows, with an `association`: links "Schedule", "My
   availability", "Slots" and "Association", in French "Planning", "Mes
   disponibilités", "Créneaux" and "Association"; the one of the page is
   highlighted.
7. [notice] Message; initially hidden.
8. [error] Message; initially hidden.
9. [password] Dialog Password, closed.
10. [change-name] Dialog Change my name, closed.
11. [delete] Dialog Delete my account, closed.

Rules:
- [single] A page shows one message of success: that of ./notice replaces
  that of the page, and the reverse.

### show

On:
- arrival

Does:
- calls /core/api-server/show-account with `signed_out`

Outcomes:
- [signed-out]
  - ./path hidden
  - ./menu hidden
- [shown]
  - ./path shown
  - ./menu shows the display name returned
  - ./password-entry shows "Change my password" if `has_password`, "Set a
    password" otherwise

No answer:
- [!failed]
  - nothing: the answer comes with the page

### home-click

On:
- click on ./brand
- click on ./home

Does:
- goes to `/`

### name-click

On:
- click on ./name

Does:
- goes to `/association/<slug>`, `<slug>` being that of `association`

### tabs-click

On:
- click on one of ./tabs

Does:
- goes to `/association/<slug>`, `/association/<slug>/availability`,
  `/association/<slug>/slots` or `/association/<slug>/association`, in
  the order of ./tabs, `<slug>` being that of `association`

### language-change

On:
- change of ./language

Does:
- calls /core/api-server/choose-language with `language` from ./language

Invalid:
- [language]
  - goes to the page of the URL

Outcomes:
- [chosen]
  - goes to the page of the URL, in that language

### password-click

On:
- click on ./password-entry

Does:
- opens ./password with `email` and `has_password` from the last
  ./show/shown, `has_password` `true` once ./password-done or once
  /core/ui/dialog-password/submit/no-proof returned it so; `granted` from
  the last ./show/shown, `false` once ./password-done or once
  /core/ui/dialog-password/submit/no-proof came; `offered` `false`;
  `code_sent` whether /core/ui/dialog-password/send-code/sent came since the
  page opened

### offer

On:
- ./show/shown

Does:
- if `offered` of that answer is `true`: opens ./password with `email`,
  `has_password` and `granted` from it, `offered` `true`, `code_sent`
  `false`

### password-done

On:
- done from ./password

Does:
- ./notice shows "Your password is set. Your other sessions are signed
  out."
- ./password-entry shows "Change my password"

### name-entry-click

On:
- click on ./name-entry

Does:
- opens ./change-name with `display_name` from the name ./menu shows

### name-done

On:
- done from ./change-name

Does:
- ./notice shows "You are now <name>.", `<name>` being the
  `display_name` raised
- ./menu shows that name

### delete-entry-click

On:
- click on ./delete-entry

Does:
- opens ./delete

### sign-out-click

On:
- click on ./sign-out

Does:
- calls /core/api-server/sign-out

## Dialog Password

Given:
- `email: /core/model/email`: the user's.
- `has_password: boolean`: whether the user has a password.
- `granted: boolean`: whether the session needs no proof.
- `offered: boolean`: whether it opens by itself, after a sign-in.
- `code_sent: boolean`: whether a code was already sent from this page.

View:
1. [title] Title "Change my password" when `has_password`, "Set a password"
   otherwise.
2. [proof] Area; initially empty when `granted`, else ./current when
   `has_password`, else ./sent when `code_sent`, ./ask otherwise.
   1. [current] Password field "Current password".
   2. [ask] "To confirm it's you, we will send a code to <email>.",
      `<email>` being `email`.
      1. [send] Button "Send me a code".
   3. [sent] "We are sending a 6-digit code to <email>. It is valid for 30
      minutes.", `<email>` being `email`.
      1. [code] Field "Code".
      2. [send-again] Button "Send a new code".
      3. [resent] "We are sending you a new code."; initially hidden.
3. [password] Password field "New password".
4. [error] Message; initially hidden.
5. [save] Button "Save".
6. [cancel] Button "Not now" when `offered`, "Cancel" otherwise.

Rules:
- [focus] It opens with the focus on ./send when ./ask shows.

### send-code

On:
- click on ./send
- click on ./send-again

Does:
- ./error hidden
- ./resent hidden
- calls /core/api-server/request-password-code

Invalid:
- [email]
  - goes to `/`

Outcomes:
- [!not-invited]
  - nothing: the user has the email
- [too-many]
  - ./error shows "Too many codes were sent to <email>. Try again in an
    hour.", `<email>` being `email`
- [sent]
  - ./proof shows only ./sent
  - ./resent shown, after a click on ./send-again
  - the focus is on ./code

### submit

On:
- submit of ./save

Does:
- calls /core/api-server/set-password with `password` from ./password,
  `current_password` from ./current, none when it is hidden, `code` from
  ./code, none when it is hidden

Outcomes:
- [short-password]
  - ./error shows "Use at least 8 characters."
- [long-password]
  - ./error shows "Use at most 128 characters."
- [common-password]
  - ./error shows "This password is too common. Choose another."
- [no-proof]
  - ./proof shows only ./current if the `has_password` returned is
    `true`, ./ask otherwise
  - ./error shows "Confirm it's you to continue."
- [paused]
  - ./error shows "Too many wrong passwords. Sign in again with a code,
    or try again in 15 minutes."
- [wrong-password]
  - ./error shows "Wrong password."
- [invalid]
  - ./error shows "This code is no longer valid. Send a new code."
- [wrong-code]
  - ./error shows "Wrong code."
- [granted], [proved]
  - raises done
  - closes

## Dialog Change my name

Given:
- `display_name: /core/model/name`: the user's.

View:
1. [title] Title "Change my name".
2. [name] Field "Display name"; initially `display_name`.
3. [error] Message; initially hidden.
4. [save] Button "Save"; disabled while ./name is blank.

### submit

On:
- submit of ./save

Does:
- calls /core/api-server/change-display-name with `display_name` from
  ./name

Outcomes:
- [taken]
  - ./error shows "Another member of <association> already has this
    name.", `<association>` being the name of the one returned
- [same], [changed]
  - raises done with the `display_name` returned
  - closes

## Dialog Delete my account

View:
1. [question] "Delete your account? You leave all your associations and
   your upcoming registrations are cancelled. This cannot be undone."
2. [confirm] Button "Delete my account".
3. [error] Message; initially hidden.

### confirm-click

On:
- click on ./confirm

Does:
- calls /core/api-server/delete-account

Outcomes:
- [deleted]
  - goes to `/`

## Page Sign in

Route:
- The route of every page, signed out, but `/shared/<token>` and a path
  that leads nowhere.
- `/access`, where the sign-in links of earlier versions lead.

View:
1. [header] Component Header.
2. [title] Title "Sign in or create an account".
3. [retired] At `/access`: "Sign-in links are replaced by codes sent by
   email."
4. [step] Area; initially ./email-step.
   1. [email-step] The first step:
      1. [email] Field "Email"; initially the `email` parameter of the URL,
         empty without one.
      2. [shared] Checkbox "Shared computer (temporary sign-in)"; initially
         unchecked.
      3. [open] "No account uses <email> yet. We will send a code to create
         one."; initially hidden.
         1. [send] Button "Send me a code".
      4. [continue] Button "Continue".
   2. [password-step] The step of a user with a password:
      1. [password-email] `<email>`, then button "Change".
      2. [password] Password field "Password"; initially empty.
      3. [sign-in] Button "Sign in".
      4. [forgot] Button "Forgot your password? Get a code by email."
   3. [code-step] The step of a code sent:
      1. [sent] "We are sending a 6-digit code to <email>. It is valid for
         30 minutes."
      2. [code-email] `<email>`, then button "Change".
      3. [display-name] Field "Display name"; initially hidden.
      4. [code] Field "Code"; initially empty.
      5. [code-sign-in] Button "Sign in".
      6. [send-again] Button "Send a new code".
      7. [resent] "We are sending you a new code."; initially hidden.
5. [error] Message, above the button "Sign in" of the step that has one;
   initially hidden.

Rules:
- [looked-up] `<email>` is `normal-email(<typed>)`, `<typed>` being ./email
  when it was last sent.
- [access] Signed in, `/access` shows the page of `/`.
- [status] `/access` answers 200.
- [!shared-password] With ./shared checked, the browser is not offered to
  remember the password.

### show

On:
- arrival

Does:
- the focus is on ./email

### email-change

On:
- change of ./email

Does:
- ./open hidden
- ./continue shown
- ./error hidden

### email-submit

On:
- submit of ./continue

Does:
- ./error hidden
- calls /core/api-server/look-up-email with `email` from ./email

Outcomes:
- [password]
  - ./step shows only ./password-step
  - ./display-name hidden
  - the focus is on ./password
- [no-password]
  - ./display-name hidden
- [open]
  - ./open shown
  - ./continue hidden
  - ./display-name shown
- [not-invited]
  - ./error shows "No account uses <email>. This site is by invitation
    only: ask a manager of your association to add you as a member, then
    sign in again."

### send-code

On:
- ./email-submit/no-password
- click on ./send
- click on ./forgot
- click on ./send-again

Does:
- ./error hidden
- ./resent hidden
- calls /core/api-server/request-sign-in-code with `email` from `<email>`

Outcomes:
- [not-invited]
  - ./error shows the message of ./email-submit/not-invited
- [too-many]
  - ./error shows "Too many codes were sent to <email>. Try again in an
    hour."
- [sent]
  - ./step shows only ./code-step
  - ./resent shown, after a click on ./send-again
  - the focus is on ./display-name when it shows and ./send-again was
    not clicked, on ./code otherwise

### change-click

On:
- click on "Change" of ./password-email
- click on "Change" of ./code-email

Does:
- ./step shows only ./email-step
- ./open hidden
- ./continue shown
- ./error hidden
- the focus is on ./email

### password-submit

On:
- submit of ./sign-in

Does:
- ./error hidden
- calls /core/api-server/sign-in with `email` from `<email>`, `password`
  from ./password, `shared` from ./shared

Outcomes:
- [no-account], [long-password], [wrong]
  - ./error shows "Wrong password."
- [paused]
  - ./error shows "Too many wrong passwords. Sign in with a code, or try
    again in 15 minutes."
- [signed-in]
  - goes to the page of the URL, signed in

### code-submit

On:
- submit of ./code-sign-in

Does:
- ./error hidden
- calls /core/api-server/sign-in-by-code with `email` from `<email>`,
  `code` from ./code, `display_name` from ./display-name, none when it is
  hidden, `shared` from ./shared

Invalid:
- [display_name]
  - ./error shows "Give your display name."

Outcomes:
- [invalid]
  - ./error shows "This code is no longer valid. Send a new code."
- [wrong]
  - ./error shows "Wrong code."
- [not-invited]
  - ./error shows the message of ./email-submit/not-invited
- [no-name]
  - ./display-name shown
  - ./error shows "Give your display name."
- [created], [existing]
  - goes to the page of the URL, signed in

## Page New association

Route:
- `/association/new`, signed in.

View:
1. [header] Component Header.
2. [name] Field "Name"; initially empty.
3. [slug] Field "Association identifier", after `/association/`: until the
   user edits it, `derived-slug(<name>)`, `<name>` being
   `trim(<typed>)` and `<typed>` ./name; empty while ./name is blank.
4. [error] Message; initially hidden.
5. [create] Button "Create association"; disabled while ./name is blank or
   ./slug empty.
6. [cancel] Link "Cancel".

### submit

On:
- submit of ./create

Does:
- ./error hidden
- calls /core/api-server/create-association with `name` from ./name,
  `slug` from ./slug

Invalid:
- [slug]
  - ./error shows "Use only lowercase letters, digits and hyphens,
    starting and ending with a letter or a digit."

Outcomes:
- [taken]
  - ./error shows "This association identifier is already taken."
- [created]
  - goes to `/association/<slug>`, `<slug>` being that of the new
    association

### cancel-click

On:
- click on ./cancel

Does:
- goes to `/`

## Page Association

Route:
- `/association/<slug>/association`, signed in.

View:
1. [header] Component Header, with `association` from that of the last
   ./show/shown.
2. [add] To a manager: button "+ Add a member".
3. [members] Members, managers first, then by `sort-key(<member>.name)`:
   the first 5 until a click on ./show-all, all of them after it; initially
   empty.
   1. [member] A member: their name, their email, and their role, "Manager"
      or "Volunteer".
      1. [not-joined] When their email is not confirmed: "not joined yet".
      2. [own] On the user's own: icon "Change my name here".
      3. [edit] To a manager: icon "Edit <name>", `<name>` being the
         member's.
4. [show-all] With more than 5 members, until it is clicked: button "Show
   all <n> members", `<n>` being their number.
5. [rename] To a manager: button "Rename the association".
6. [change-slug] To a manager: button "Change the association identifier".
7. [delete] To a manager: button "Delete the association".
8. [notice] Message; initially hidden.
9. [add-dialog] Dialog Add a member, closed.
10. [member-dialog] Dialog Member, closed.
11. [name-dialog] Dialog My name here, closed.
12. [rename-dialog] Dialog Rename the association, closed.
13. [slug-dialog] Dialog Change the association identifier, closed.
14. [delete-dialog] Dialog Delete the association, closed.

Rules:
- [current] `association` and `own` are those of the last ./show/shown, and
  a manager is the user when the role of `own` is `manager`.

### show

On:
- arrival
- /core/api-server/add-member: existing-user, new-user
- /core/api-server/change-role: changed
- /core/api-server/remove-member: removed
- /core/api-server/set-local-name: set
- /core/api-server/use-display-name: set
- /core/api-server/rename-association: changed

Does:
- calls /core/api-server/show-association with `slug` from the route

Outcomes:
- [unknown]
  - goes to Page Unknown association, at the same URL
- [shown]
  - ./members show the members returned

No answer:
- [!failed]
  - nothing: the answer comes with the page, or with the answer it follows

### show-all-click

On:
- click on ./show-all

Does:
- ./members show all the members

### add-click

On:
- click on ./add

Does:
- opens ./add-dialog with `association`

### edit-click

On:
- click on an ./edit

Does:
- opens ./member-dialog with `association`, `membership` and `email` from
  those of the ./member

### own-click

On:
- click on ./own

Does:
- opens ./name-dialog with `association`, `membership` from `own`,
  `display_name` from that of the last ./show/shown

### rename-click

On:
- click on ./rename

Does:
- opens ./rename-dialog with `association`

### change-slug-click

On:
- click on ./change-slug

Does:
- opens ./slug-dialog with `association`

### delete-click

On:
- click on ./delete

Does:
- opens ./delete-dialog with `association`, `name` from that of the last
  ./show/shown

### done

On:
- done from ./add-dialog
- done from ./member-dialog
- done from ./name-dialog
- done from ./rename-dialog

Does:
- ./notice shows its `message`

## Dialog Add a member

Given:
- `association: /core/model/association`

View:
1. [title] Title "Add a member".
2. [display-name] Field "Display name"; initially empty.
3. [email] Field "Email"; initially empty.
4. [role] Selector "Role", "Volunteer" or "Manager"; initially
   "Volunteer".
5. [error] Message; initially hidden.
6. [add] Button "Add member".

### submit

On:
- submit of ./add

Does:
- calls /core/api-server/add-member with `association`, `display_name`
  from ./display-name, `email` from ./email, `role` from ./role

Outcomes:
- [already]
  - ./error shows "<name> is already a member.", `<name>` being the one
    returned
- [existing-user], [new-user]
  - raises done with `message` "<name> added.", `<name>` being that of
    the new membership
  - closes

## Dialog Member

Given:
- `association: /core/model/association`
- `membership: /core/model/membership`: that of the member.
- `email: /core/model/email`: the member's.

View:
1. [title] Title: the name of `membership`.
2. [email] `email`.
3. [role] Selector "Role", "Volunteer" or "Manager"; initially that of
   `membership`.
4. [error] Message; initially hidden.
5. [save] Button "Save".
6. [invite] Button "Send an invitation".
7. [remove] Button "Remove from the association".
8. [invite-dialog] Dialog Invite a member, closed.
9. [remove-dialog] Dialog Remove a member, closed.

### submit

On:
- submit of ./save

Does:
- calls /core/api-server/change-role with `association`, `member` from the
  user of `membership`, `role` from ./role

Outcomes:
- [last-manager]
  - ./error shows "An association keeps at least one manager."
- [changed]
  - raises done with `message` "<name> is now <role>.", `<name>` being
    that of `membership` and `<role>` "volunteer" or "manager"
  - closes

### invite-click

On:
- click on ./invite

Does:
- opens ./invite-dialog with `association`, `membership`

### remove-click

On:
- click on ./remove

Does:
- opens ./remove-dialog with `association`, `membership`

### confirmed

On:
- done from ./invite-dialog
- done from ./remove-dialog

Does:
- raises done with its `message`
- closes

## Dialog Invite a member

Given:
- `association: /core/model/association`
- `membership: /core/model/membership`: that of the member.

View:
1. [question] "Send <name> an invitation to <association> by email?",
   `<name>` being that of `membership` and `<association>` that of
   `association`.
2. [confirm] Button "Send".
3. [error] Message; initially hidden.

### confirm-click

On:
- click on ./confirm

Does:
- calls /core/api-server/send-invitation with `association`, `member` from
  the user of `membership`

Outcomes:
- [sent]
  - raises done with `message` "We are sending <name> an invitation.",
    `<name>` being that of `membership`
  - closes

## Dialog Remove a member

Given:
- `association: /core/model/association`
- `membership: /core/model/membership`: that of the member.

View:
1. [question] "Remove <name> from the association? Their upcoming
   registrations are cancelled.", `<name>` being that of `membership`.
2. [confirm] Button "Remove".
3. [error] Message; initially hidden.

### confirm-click

On:
- click on ./confirm

Does:
- calls /core/api-server/remove-member with `association`, `member` from
  the user of `membership`

Outcomes:
- [last-manager]
  - ./error shows "An association keeps at least one manager."
- [left]
  - goes to `/`
- [removed]
  - raises done with `message` "<name> is removed.", `<name>` being the
    one returned
  - closes

## Dialog My name here

Given:
- `association: /core/model/association`
- `membership: /core/model/membership`: that of the user.
- `display_name: /core/model/name`: the user's display name.

View:
1. [title] Title "My name in <association>", `<association>` being the name
   of `association`.
2. [hint] "Other members see this name here."
3. [name] Field "Name"; initially the name of `membership`.
4. [error] Message; initially hidden.
5. [save] Button "Save"; disabled while ./name is blank.
6. [use-display-name] When the name of `membership` is not
   `display_name`, letter for letter: button "Use my display name (<name>)",
   `<name>` being `display_name`.

### submit

On:
- submit of ./save

Does:
- calls /core/api-server/set-local-name with `association`, `name` from
  ./name

Outcomes:
- [taken]
  - ./error shows "Another member already has this name here."
- [same], [set]
  - raises done with `message` "You are <name> here.", `<name>` being the
    one returned
  - closes

### use-display-name-click

On:
- click on ./use-display-name

Does:
- calls /core/api-server/use-display-name with `association`

Invalid:
- [name]
  - goes to `/`

Outcomes:
- [taken]
  - ./error shows "Another member already has this name here."
- [same], [set]
  - raises done with `message` "You are <name> here.", `<name>` being the
    one returned
  - closes

## Dialog Rename the association

Given:
- `association: /core/model/association`

View:
1. [title] Title "Rename the association".
2. [name] Field "Name"; initially the name of `association`.
3. [error] Message; initially hidden.
4. [save] Button "Save"; disabled while ./name is blank.

### submit

On:
- submit of ./save

Does:
- calls /core/api-server/rename-association with `association`, `name` from
  ./name

Outcomes:
- [!taken]
  - nothing: `slug` is none
- [changed]
  - raises done with `message` "The association is now <name>.", `<name>`
    being that of the one returned
  - closes

## Dialog Change the association identifier

Given:
- `association: /core/model/association`

View:
1. [title] Title "Change the association identifier".
2. [slug] Field "Association identifier", after `/association/`; initially
   the slug of `association`.
3. [error] Message; initially hidden.
4. [save] Button "Save"; disabled while ./slug is empty.

### submit

On:
- submit of ./save

Does:
- calls /core/api-server/change-identifier with `association`, `slug` from
  ./slug

Invalid:
- [slug]
  - ./error shows "Use only lowercase letters, digits and hyphens,
    starting and ending with a letter or a digit."

Outcomes:
- [taken]
  - ./error shows "This association identifier is already taken."
- [changed]
  - goes to Page Association, `<slug>` being that of the one returned

## Dialog Delete the association

Given:
- `association: /core/model/association`
- `name: /core/model/name`: its name, as the page shows it.

View:
1. [question] "Delete <name>? Its schedule and its members' registrations
   are erased. This cannot be undone.", `<name>` being `name`.
2. [typed] Field "Type the association's name to confirm"; initially empty.
3. [confirm] Button "Delete"; disabled unless ./typed is exactly `name`.
4. [error] Message; initially hidden.

Rules:
- [focus] It opens with the focus on ./typed.

### confirm-click

On:
- click on ./confirm

Does:
- calls /core/api-server/delete-association with `association`

Outcomes:
- [manager]
  - goes to Page Association, at the same URL
- [deleted]
  - goes to `/`

## Page Unknown association

Route:
- The URL of any page of an association, `/association/<slug>` and those
  under it, signed in, when no association of the user has `<slug>`.

View:
1. [header] Component Header.
2. [message] "This association does not exist or you are not a member."
3. [back] Link "Back to My associations".

Rules:
- [status] It answers 200.
- [in-place] When the URL opens, it shows in place of the page asked for:
  only its own header calls /core/api-server/show-account.

### back-click

On:
- click on ./back

Does:
- goes to `/`
