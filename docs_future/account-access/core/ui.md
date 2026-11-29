# UI

## Access

× - [signed-out] Signed out, every page but `/sign-in-link`, `/access`,
×   `/shared/<token>` and Not found shows Sign in, at its own URL.
- [signed-out] Signed out, every page but `/access`, `/shared/<token>`
  and Not found shows Sign in, at its own URL.

## Header

× - [menu] Signed in, at the right, the user's display name, opening a
×   menu with the language selector, "Set a password" when the user has
×   none or "Change my password" when they have one, "Revoke my sign-in
×   link" when the user has an AccessLink, "Delete my account" and "Sign
×   out".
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

## Sign in

× - [email-step] First the email step: Email and [Continue]; then "Sign
×   in with an email link".
- [email-step] First the email step: Email, filled with the URL's
  `email` parameter if any, "Shared computer (temporary sign-in)",
  unchecked, and [Continue].
- [code-step] The code step: "We sent a 6-digit code to <email>. It is …
  valid for 30 minutes.", the email with "Change", as on the password …
  step; Display name, when the email has no account; Code and …
  [Sign in]; then "Send a new code". …
- [shared-password] With "Shared computer (temporary sign-in)" checked,
  the browser is not offered to remember the password (not testable).
×   /core/operations/sign-in with the email and Password:
  /core/operations/sign-in with the email, Password and "Shared
  computer (temporary sign-in)":
  - [signed-in] success: as /core/ui/access/return; …
×   - [wrong] /core/operations/sign-in/wrong: "Wrong password." above
×     [Sign in].
  - [wrong] /core/operations/sign-in/wrong: "Wrong password." above
    [Sign in];
  - [paused] /core/operations/sign-in/paused: "Too many wrong
    passwords. Sign in with a code, or try again in 15 minutes."
×   /core/operations/sign-in-by-code with the email, Code, and Display
×   name when shown:
  /core/operations/sign-in-by-code with the email, Code, Display name
  when shown, and "Shared computer (temporary sign-in)":
× - [link] "Sign in with an email link" leads to `/sign-in-link`.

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
