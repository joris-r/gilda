# Abuse scenarios

## A member's account is claimed

× Plays /security/threats/claim-takeover.

× Alice is a manager of Jardin partagé. Mallory, an anonymous attacker,
× knows Chloé's email.

× - Alice adds Chloé as a volunteer and signs out. Chloé, on Sign in,
×   follows "Sign in with an email link", asks for a link and opens it
×   from her email. She signs out.
× - Mallory creates an account with Chloé's email and a password of
×   their own, then signs in with it, without opening any link: My
×   associations shows Jardin partagé, VOLUNTEER.
× - Chloé, on Sign in, follows "Forgot your password?" and asks for a
×   reset link. She opens it from her email and chooses a new password:
×   My associations shows, signed in.
× - Mallory reloads My associations: it still shows Jardin partagé,
×   signed in.
Plays /security/threats/claim-takeover.

Alice is a manager of Jardin partagé. Mallory, an anonymous attacker,
knows Chloé's email.

- Alice adds Chloé as a volunteer and signs out.
- Mallory, on Sign in, continues with Chloé's email: the code step
  shows, the code sent to Chloé.
- Mallory types five wrong codes: "Wrong code." each time.
- Mallory types the right code, as if guessed: "This code is no longer valid. Send a
  new code."

## A password is guessed

Plays /security/threats/password-guess.

Alice has an account with a password. Mallory, an anonymous attacker,
knows her email.

- Mallory, on Sign in, continues with Alice's email and types ten
  wrong passwords: "Wrong password." each time.
- Mallory types Alice's password: "Too many wrong passwords. Sign in
  with a code, or try again in 15 minutes."
- Alice, on Sign in, continues with her email, chooses "Forgot your
  password? Get a code by email." and types the code from her email.
  In the dialog "Change my password", she chooses "Not now": My
  associations shows.
