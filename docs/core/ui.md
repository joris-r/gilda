# Core: ui

Part:
- /technical/page

Inputs:
- `session`: the session of this browser, if any.
- `user`: the user of `session`.
- `config`: as the server started with it.
- `now`: the time of the run.

Outcomes:
- [signed-out]
  - goes to `/`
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
2. [path] Signed in, unless `signed_out`:
   1. [home] Link "My associations".
   2. [name] With an `association`: link, its name.
   3. [new] On Page New association: "New association".
3. [shared] When `signed_out`, with an `association`: its name.
4. [language] Selector "English" or "Français": the language of the page;
   in ./menu when ./menu shows.
5. [menu] Signed in, unless `signed_out`: menu, named by the user's
   display name, closed.
   1. [password-entry] Button "Set a password" when the user has none,
      "Change my password" otherwise.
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

Events:
- [home-click] On any of:
  - click on ./brand
  - click on ./home

  Does:
  - goes to `/`

- [name-click] On click on ./name:
  - goes to `/association/<slug>`, `<slug>` being that of `association`

- [tabs-click] On click on one of ./tabs:
  - goes to `/association/<slug>`, `/association/<slug>/availability`,
    `/association/<slug>/slots` or `/association/<slug>/association`, in
    the order of ./tabs, `<slug>` being that of `association`

- [language-change] On change of ./language:
  - the `language` cookie holds the language chosen, for a year
  - the page shows in that language

- [password-click] On click on ./password-entry:
  - opens ./password with `user`, `granted` as
    /core/operations/use-session gave it when the page opened, `false`
    once ./password-done, `offered` `false`, `code_sent` whether
    /core/ui/dialog-password/send-code/sent came since the page opened

- [offer] On any of:
  - /core/ui/page-sign-in/code-submit/created
  - /core/ui/page-sign-in/code-submit/existing

  Does:
  - in the header of the page then shown signed in, if `first` or
    `has_password` of that answer is `true`: opens ./password with `user`,
    `granted` `true`, `offered` `true`, `code_sent` `false`

- [password-done] On done from ./password:
  - ./notice shows "Your password is set. Your other sessions are signed
    out."
  - ./password-entry shows "Change my password"

- [name-entry-click] On click on ./name-entry:
  - opens ./change-name with `user`

- [name-done] On done from ./change-name:
  - ./notice shows "You are now <name>.", `<name>` being the user's display
    name
  - ./menu shows that name

- [delete-entry-click] On click on ./delete-entry:
  - opens ./delete

- [sign-out-click] On click on ./sign-out:
  - runs /core/operations/sign-out

## Dialog Password

Given:
- `user: /core/model/user`
- `granted: boolean`: whether the session needs no proof.
- `offered: boolean`: whether it opens by itself, after a sign-in.
- `code_sent: boolean`: whether a code was already sent from this page.

View:
1. [title] Title "Set a password" when `user` has none, "Change my
   password" otherwise.
2. [proof] Area; initially empty when `granted`, else ./current when `user`
   has a password, else ./sent when `code_sent`, ./ask otherwise.
   1. [current] Password field "Current password".
   2. [ask] "To confirm it's you, we will send a code to <email>.",
      `<email>` being that of `user`.
      1. [send] Button "Send me a code".
   3. [sent] "We are sending a 6-digit code to <email>. It is valid for 30
      minutes.", `<email>` being that of `user`.
      1. [code] Field "Code".
      2. [send-again] Button "Send a new code".
      3. [resent] "We are sending you a new code."; initially hidden.
3. [password] Password field "New password".
4. [error] Message; initially hidden.
5. [save] Button "Save".
6. [cancel] Button "Not now" when `offered`, "Cancel" otherwise.

Rules:
- [focus] It opens with the focus on ./send when ./ask shows.

Events:
- [send-code] On any of:
  - click on ./send
  - click on ./send-again

  Does:
  - ./error hidden
  - ./resent hidden
  - runs /core/operations/request-sign-in-code with `email` from that of
    `user`

  Invalid:
  - [email]
    - goes to `/`

  Outcomes:
  - [!not-invited]
    - nothing: `user` has the email
  - [too-many]
    - ./error shows "Too many codes were sent to <email>. Try again in an
      hour.", `<email>` being that of `user`
  - [sent]
    - ./proof shows only ./sent
    - ./resent shown, after a click on ./send-again
    - the focus is on ./code

- [submit] On submit of ./save:
  - runs /core/operations/set-password with `password` from ./password,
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
    - ./proof shows only ./current if `user` now has a password, ./ask
      otherwise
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
- `user: /core/model/user`

View:
1. [title] Title "Change my name".
2. [name] Field "Display name"; initially the display name of `user`.
3. [error] Message; initially hidden.
4. [save] Button "Save"; disabled while ./name is blank.

Events:
- [submit] On submit of ./save:
  - runs /core/operations/change-display-name with `display_name` from
    ./name

  Outcomes:
  - [taken]
    - ./error shows "Another member of <association> already has this
      name.", `<association>` being the name of the one returned
  - [same], [changed]
    - raises done
    - closes

## Dialog Delete my account

View:
1. [question] "Delete your account? You leave all your associations and
   your upcoming registrations are cancelled. This cannot be undone."
2. [confirm] Button "Delete my account".
3. [error] Message; initially hidden.

Events:
- [confirm-click] On click on ./confirm:
  - runs /core/operations/delete-account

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

Events:
- [show] On arrival:
  - the focus is on ./email

- [email-change] On change of ./email:
  - ./open hidden
  - ./continue shown
  - ./error hidden

- [email-submit] On submit of ./continue:
  - ./error hidden
  - runs /core/operations/look-up-email with `email` from ./email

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

- [send-code] On any of:
  - ./email-submit/no-password
  - click on ./send
  - click on ./forgot
  - click on ./send-again

  Does:
  - ./error hidden
  - ./resent hidden
  - runs /core/operations/request-sign-in-code with `email` from `<email>`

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

- [change-click] On any of:
  - click on "Change" of ./password-email
  - click on "Change" of ./code-email

  Does:
  - ./step shows only ./email-step
  - ./open hidden
  - ./continue shown
  - ./error hidden
  - the focus is on ./email

- [password-submit] On submit of ./sign-in:
  - ./error hidden
  - runs /core/operations/sign-in with `email` from `<email>`, `password`
    from ./password, `shared` from ./shared

  Outcomes:
  - [no-account], [long-password], [wrong]
    - ./error shows "Wrong password."
  - [paused]
    - ./error shows "Too many wrong passwords. Sign in with a code, or try
      again in 15 minutes."
  - [signed-in]
    - goes to the page of the URL, signed in

- [code-submit] On submit of ./code-sign-in:
  - ./error hidden
  - runs /core/operations/sign-in-by-code with `email` from `<email>`,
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

Events:
- [submit] On submit of ./create:
  - ./error hidden
  - runs /core/operations/create-association with `name` from ./name,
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

- [cancel-click] On click on ./cancel:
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
9. [error] Message; initially hidden.
10. [add-dialog] Dialog Add a member, closed.
11. [member-dialog] Dialog Member, closed.
12. [name-dialog] Dialog My name here, closed.
13. [rename-dialog] Dialog Rename the association, closed.
14. [slug-dialog] Dialog Change the association identifier, closed.
15. [delete-dialog] Dialog Delete the association, closed.

Rules:
- [current] `association` is that of the last ./show/shown, and a manager
  the user whose membership in it has that role.

Events:
- [show] On any of:
  - arrival
  - /core/ui/dialog-add-a-member/submit/existing-user
  - /core/ui/dialog-add-a-member/submit/new-user
  - /core/ui/dialog-member/submit/changed
  - /core/ui/dialog-remove-a-member/confirm-click/removed
  - /core/ui/dialog-my-name-here/submit/set
  - /core/ui/dialog-rename-the-association/submit/changed

  Does:
  - runs /core/operations/show-association with `slug` from the route

  Outcomes:
  - [unknown]
    - goes to Page Unknown association, at the same URL
  - [shown]
    - ./members show the members returned
    - ./error hidden

- [show-all-click] On click on ./show-all:
  - ./members show all the members

- [add-click] On click on ./add:
  - opens ./add-dialog with `association`

- [edit-click] On click on an ./edit:
  - opens ./member-dialog with `association`, `membership` from that of the
    ./member

- [own-click] On click on ./own:
  - opens ./name-dialog with `association`, `membership` from the user's

- [rename-click] On click on ./rename:
  - opens ./rename-dialog with `association`

- [change-slug-click] On click on ./change-slug:
  - opens ./slug-dialog with `association`

- [delete-click] On click on ./delete:
  - opens ./delete-dialog with `association`, `name` from that of the last
    ./show/shown

- [done] On any of:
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

Events:
- [submit] On submit of ./add:
  - runs /core/operations/add-member with `association`, `display_name`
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

View:
1. [title] Title: the name of `membership`.
2. [email] The member's email.
3. [role] Selector "Role", "Volunteer" or "Manager"; initially that of
   `membership`.
4. [error] Message; initially hidden.
5. [save] Button "Save".
6. [invite] Button "Send an invitation".
7. [remove] Button "Remove from the association".
8. [invite-dialog] Dialog Invite a member, closed.
9. [remove-dialog] Dialog Remove a member, closed.

Events:
- [submit] On submit of ./save:
  - runs /core/operations/change-role with `association`, `member` from the
    user of `membership`, `role` from ./role

  Outcomes:
  - [last-manager]
    - ./error shows "An association keeps at least one manager."
  - [changed]
    - raises done with `message` "<name> is now <role>.", `<name>` being
      that of `membership` and `<role>` "volunteer" or "manager"
    - closes

- [invite-click] On click on ./invite:
  - opens ./invite-dialog with `association`, `membership`

- [remove-click] On click on ./remove:
  - opens ./remove-dialog with `association`, `membership`

- [confirmed] On any of:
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

Events:
- [confirm-click] On click on ./confirm:
  - runs /core/operations/send-invitation with `association`, `member` from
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

Events:
- [confirm-click] On click on ./confirm:
  - runs /core/operations/remove-member with `association`, `member` from
    the user of `membership`

  Outcomes:
  - [last-manager]
    - ./error shows "An association keeps at least one manager."
  - [removed]
    - raises done with `message` "<name> is removed.", `<name>` being the
      one returned
    - closes
    - goes to `/`, if the member is `user`

## Dialog My name here

Given:
- `association: /core/model/association`
- `membership: /core/model/membership`: that of the user.

View:
1. [title] Title "My name in <association>", `<association>` being the name
   of `association`.
2. [hint] "Other members see this name here."
3. [name] Field "Name"; initially the name of `membership`.
4. [error] Message; initially hidden.
5. [save] Button "Save"; disabled while ./name is blank.
6. [use-display-name] When the name of `membership` is not the user's
   display name, letter for letter: button "Use my display name (<name>)",
   `<name>` being that display name.

Events:
- [submit] On any of:
  - submit of ./save
  - click on ./use-display-name

  Does:
  - runs /core/operations/set-local-name with `association`, `name` from
    ./name, or from the user's display name after a click on
    ./use-display-name

  Outcomes:
  - [taken]
    - ./error shows "Another member already has this name here."
  - [same], [set]
    - raises done with `message` "You are <name> here.", `<name>` being the
      user's name in `association`
    - closes

## Dialog Rename the association

Given:
- `association: /core/model/association`

View:
1. [title] Title "Rename the association".
2. [name] Field "Name"; initially the name of `association`.
3. [error] Message; initially hidden.
4. [save] Button "Save"; disabled while ./name is blank.

Events:
- [submit] On submit of ./save:
  - runs /core/operations/update-association with `association`, `name` from
    ./name, `slug` from the value none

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

Events:
- [submit] On submit of ./save:
  - runs /core/operations/update-association with `association`, `name` from
    the value none, `slug` from ./slug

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

Events:
- [confirm-click] On click on ./confirm:
  - runs /core/operations/delete-association with `association`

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

Events:
- [back-click] On click on ./back:
  - goes to `/`
