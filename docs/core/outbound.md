# Core: outbound

Part:
- /common/technical/server

Format:
- [language] An email is in the language of the page it was asked from, as
  /common/ui/general/language.

Default failure:
- [logged] Any error, or no answer within 30 seconds: logged with its
  traceback, not sent again.

## Sign-in code

After:
- /core/operations/request-sign-in-code/sent

Request:
- [email] An email to the email of the sign-in code, its subject "Your
  Gilda code: <code>", in French "Votre code Gilda : <code>", its text
  /core/contents/sign-in-code-email, showing `<code>`, the code of the
  sign-in code.

Answers:
- [accepted] The mail server takes it: nothing.

## Invitation

After:
- /core/operations/send-invitation/sent

Request:
- [email] An email to the member's email, its subject "<association>: your
  volunteer schedule", in French "<association> : votre planning de
  bénévoles", its text /core/contents/invitation-email, showing
  `<association>`, the name of the association, and the link
  `/association/<slug>?email=<email>` on the site, `<slug>` being that of
  the association and `<email>` the member's email.

Answers:
- [accepted] The mail server takes it: nothing.
