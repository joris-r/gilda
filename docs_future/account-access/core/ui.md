# UI

## Access

× - [signed-out] Signed out, every page but `/signup`, `/verify-email`,
×   `/forgot-password`, `/reset-password`, `/sign-in-link`, `/access`,
×   `/shared/<token>` and Not found shows Sign in.
- [signed-out] Signed out, every page but `/access`, `/shared/<token>`
  and Not found shows Sign in, at its own URL.
- [action] Signed out, an action of a screen, refused as …
  /core/operations/general/signed-out, leads to Sign in. …
- [return] Signing in on Sign in shows the page of its URL, signed in.
- [leads] Leading to Sign in leads to `/`, signed out.

## Header

× - [menu] Signed in, at the right, the user's display name, opening a
×   menu with the language selector, "Revoke my sign-in link" when the
×   user has an AccessLink, "Delete my account" and "Sign out".
- [menu] Signed in, at the right, the user's display name, opening a
  menu with the language selector, "Set a password" when the user has
  none or "Change my password" when they have one, "Delete my account"
  and "Sign out".

× - [revoke] "Revoke my sign-in link" asks "Revoke your sign-in link?
×   Sessions opened with it are signed out." with [Confirm]; confirming
×   runs /core/operations/revoke-my-access-link:
×   - [revoked] it shows "Your sign-in link is revoked.";
×   - [none] /core/operations/revoke-my-access-link/none, a success: it
×     shows "You have no sign-in link.";
×   - [leaves] after either, "Revoke my sign-in link" leaves the menu at
×     once;
×   - [this-session] when this session was opened with the link, it
×     leads to Sign in.
- [password] "Set a password" and "Change my password" open the dialog
  of that name: New password and [Save], which runs
  /core/operations/set-password with the field:
  - [set] success: "Your password is set. Your other sessions are
    signed out."; the menu then has "Change my password";
  - [short] /core/operations/set-password/short-password: "Use at
    least 8 characters."

## Sign in

× At `/`, signed out; mockup in `_design/sign-in.html`.
On every page signed out, as /core/ui/access/signed-out; mockup in
`_design/sign-in.html`. Titled "Sign in or create an account", it has
an email step, then a password step or a code step.

Shows:
× - [form] Email, Password and [Sign in]; then "Forgot your password?"
×   and "Sign in with an email link"; then "No account yet? Create an
×   account".
- [email-step] First the email step: Email, filled with the URL's `email` parameter if any, "Shared
  computer (temporary sign-in)", unchecked, and [Continue].
- [password-step] The password step: the email, with "Change", leading
  back to the email step with Email kept; Password and [Sign in]; then
  "Forgot your password? Get a code by email."
- [code-step] The code step: "We sent a 6-digit code to <email>. It is
  valid for 30 minutes.", the email with "Change", as on the password
  step; Display name, when the email has no account; Code and
  [Sign in]; then "Send a new code".
- [shared-password] With "Shared computer (temporary sign-in)" checked, the browser is not
  offered to remember the password (not testable).

Actions:
× - [sign-in] [Sign in] runs /core/operations/sign-in with the fields:
×   - [signed-in] success: My associations shows;
×   - [wrong] /core/operations/sign-in/wrong: "Wrong email or password."
×     above [Sign in].
× - [create] "Create an account" leads to `/signup`.
× - [forgot] "Forgot your password?" leads to `/forgot-password`.
× - [link] "Sign in with an email link" leads to `/sign-in-link`.
- [continue] [Continue] runs /core/operations/look-up-email with
  Email:
  - [password] /core/operations/look-up-email/password: the password
    step;
  - [no-password] /core/operations/look-up-email/no-password: it sends
    a code, as /core/ui/sign-in/send;
  - [open] /core/operations/look-up-email/open: "No account uses
    <email> yet. We will send a code to create one." with
    [Send me a code], which sends a code, as /core/ui/sign-in/send;
  - [not-invited] /core/operations/look-up-email/not-invited: "No
    account uses <email>. This site is by invitation only: ask a
    manager of your association to add you as a member, then sign in
    again."
- [send] "Forgot your password? Get a code by email.", [Send me a code], the code sent on
  [Continue] and "Send a new code" run
  /core/operations/request-sign-in-code with the email:
  - [sent] success: the code step, with "A new code has been sent."
    after "Send a new code";
  - [too-many] /core/operations/request-sign-in-code/too-many: "Too
    many codes were sent to <email>. Try again in an hour.";
  - [not-sent] /core/operations/request-sign-in-code/not-sent: "We
    couldn't send the code. Try again later.";
  - [send-not-invited] /core/operations/request-sign-in-code/not-invited:
    as /core/ui/sign-in/not-invited.
- [sign-in] [Sign in] on the password step runs
  /core/operations/sign-in with the email, Password and "Shared
  computer (temporary sign-in)":
  - [signed-in] success: as /core/ui/access/return;
  - [wrong] /core/operations/sign-in/wrong: "Wrong password." above
    [Sign in];
  - [paused] /core/operations/sign-in/paused: "Too many wrong
    passwords. Sign in with a code, or try again in 15 minutes."
- [code-sign-in] [Sign in] on the code step runs
  /core/operations/sign-in-by-code with the email, Code, Display name
  when shown, and "Shared computer (temporary sign-in)":
  - [code-signed-in] success: as /core/ui/access/return;
  - [offer] success, on the first sign-in of a user without a password,
    as /core/operations/sign-in-by-code/first: the page then opens the
    dialog "Set a password" of /core/ui/header/password, with "Not
    now" in place of Cancel;
  - [change-offer] success, for a user with a password, as
    /core/operations/sign-in-by-code/has-password: the page then opens
    the dialog "Change my password" of /core/ui/header/password, with
    "Not now" in place of Cancel;
  - [no-name] /core/operations/sign-in-by-code/no-name, or an empty
    Display name: "Give your display name.";
  - [wrong-code] /core/operations/sign-in-by-code/wrong: "Wrong code.";
  - [invalid] /core/operations/sign-in-by-code/invalid: "This code is
    no longer valid. Send a new code.";
  - [code-not-invited] /core/operations/sign-in-by-code/not-invited:
    as /core/ui/sign-in/not-invited.

## Sign-in link

× At `/sign-in-link`; mockup in `_design/sign-in-link.html`.

× Shows:
× - [form] Email and [Send me a link]; then "Back to Sign in", leading to
×   Sign in.

× Actions:
× - [send] [Send me a link] runs /core/operations/request-access-link
×   with the field, then shows "If <email> is known here, a sign-in link has been sent
×   to it." instead of the form.

## Access link

× At `/access?token=<token>`, opened from the access link; mockup in
× `_design/access-link.html`.
At `/access?token=<token>`, opened from a sign-in link sent before
sign-in codes; mockup in `_design/sign-in.html`.

× - [signed-in] It runs /core/operations/sign-in-by-access-link with
×   the token; on success, My associations shows, signed in.
× - [running] While it runs, on opening or after [Try again]: "Signing
×   you in…", and nothing else under the header.
× - [failed] It failing, on the server or on the way to it: the generic
×   error of /ui/errors/generic, with [Try again], which runs
×   /core/operations/sign-in-by-access-link again with the token.
× - [invalid] /core/operations/sign-in-by-access-link/invalid: "This
×   link is no longer valid.", with a way to `/sign-in-link` to request
×   a new one.
× - [no-token] Without a token: as /core/ui/access-link/invalid.
× - [fetched] Fetching the link without running the page signs no one
×   in.
- [retired] Signed out: Sign in, its Email filled with the email
  /core/operations/look-up-access-link returns for the token, if any,
  and "Sign-in links are replaced by codes sent by email." above it.
- [signed-in] Signed in: My associations.
- [status] It answers 200, the link valid or not. …

## Forgot password

× At `/forgot-password`; mockup in `_design/forgot-password.html`.

× Shows:
× - [form] Email and [Send a reset link]; then "Back to Sign in".

× Actions:
× - [send] [Send a reset link] runs
×   /core/operations/request-password-reset with the field, then shows "If <email> has
×   an account, a reset link has been sent to it." instead of the form.

## Reset password

× At `/reset-password?token=<token>`, opened from the reset link;
× mockup in `_design/reset-password.html`.

× Shows:
× - [form] New password and [Set password].
× - [invalid-on-open] Opening the page runs
×   /core/operations/check-reset-token with the token; invalid: the
×   message of /core/ui/reset-password/invalid, in place of the form.
× - [usable] Opening the page leaves the token usable.
× - [no-token] Without a token, on opening or on [Set password]: as
×   with an invalid one.

× Actions:
× - [set] [Set password] runs /core/operations/reset-password with the
×   token and the field:
×   - [reset] success: My associations shows, signed in;
×   - [invalid] /core/operations/reset-password/invalid: "This link is
×     no longer valid.", with a way to `/forgot-password` to request a
×     new one.

## Create an account

× At `/signup`; mockup in `_design/create-an-account.html`.

× Shows:
× - [form] Display name, Email, Password and [Create account]; then
×   "Already have an account? Sign in".

× Actions:
× - [create] [Create account] runs /core/operations/create-account with
×   the fields:
×   - [check-email] success: "Check <email> for a confirmation link."
×     instead of the form, not signed in, with "Resend the email" below
×     it;
×   - [exists] /core/operations/create-account/exists: "An account
×     already exists for this email. Sign in instead.";
×   - [not-invited] /core/operations/create-account/not-invited: "This
×     email has not been invited. Ask a manager of your association to
×     add you as a member.";
×   - [not-sent] /core/operations/create-account/not-sent: "We couldn't
×     send the confirmation email. Try again later."
× - [resend] "Resend the email" runs
×   /core/operations/resend-confirmation with the email and shows "Email
×   sent."

## Confirm email

× At `/verify-email?token=<token>`, opened from the confirmation link;
× mockup in `_design/confirm-email.html`.

× - [confirmed] It runs /core/operations/confirm-email with the token;
×   on success, My associations shows, signed in.
× - [running] While it runs, on opening or after [Try again]:
×   "Confirming your email…", and nothing else under the header.
× - [failed] It failing, on the server or on the way to it: the generic
×   error of /ui/errors/generic, with [Try again], which runs
×   /core/operations/confirm-email again with the token.
× - [fetched] Fetching the link without running the page leaves the
×   token usable.
× - [invalid] /core/operations/confirm-email/invalid: "This link is no
×   longer valid.", with a way back to `/signup` to request a new one.
× - [no-token] Without a token: as /core/ui/confirm-email/invalid.
× - [status] It answers 200, the link valid or not.

## Members

× - [edit] The edit icon opens the dialog titled with the member's
×   display name: their email; Role and [Save]; under "SIGN-IN LINK",
×   [Send link] and "Revoke link"; then "Remove from the association".
- [edit] The edit icon opens the dialog titled with the member's
  display name: their email; Role and [Save]; [Send an invitation];
  then "Remove from the association".
× - [revoke-link] "Revoke link" shows only for a member with an access
×   link; it asks "Revoke <name>'s sign-in link?" with [Revoke];
×   confirming runs /core/operations/revoke-access-link for the member:
×   - [revoked] success: "<name>'s sign-in link is revoked.";
×   - [none] /core/operations/revoke-access-link/none, a success:
×     "<name> has no sign-in link.";
×   - [link-leaves] after either, the member's dialog, opened again,
×     has no "Revoke link".
× - [send-link] "Send link" asks "Send <name>'s sign-in link by email?"
×   with [Send]; confirming runs /core/operations/send-access-link for
×   the member:
×   - [sent] success: "<name>'s sign-in link is sent.";
×   - [not-sent] /core/operations/send-access-link/not-sent: "We
×     couldn't send <name>'s sign-in link. Try again later."
- [invite] "Send an invitation" asks "Send <name> an invitation to
  <association> by email?" with [Send]; confirming runs
  /core/operations/send-invitation for the member:
  - [sent] success: "<name>'s invitation is sent.";
  - [not-sent] /core/operations/send-invitation/not-sent: "We couldn't
    send <name>'s invitation. Try again later."
