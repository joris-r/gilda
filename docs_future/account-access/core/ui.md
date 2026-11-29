# UI

## Sign in

× - [email-step] First the email step: Email, filled with the URL's
×   `email` parameter if any, and [Continue].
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
