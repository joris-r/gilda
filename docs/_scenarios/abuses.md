# Gilda: abuses

## A member's account is claimed

Threat:
- /security/public/claim-takeover

Start:
- Alice is a manager of Jardin partagé.
- Mallory, an anonymous attacker, knows Chloé's email.

Steps:
1. Alice adds Chloé as a volunteer and signs out.
2. Mallory, on Sign in, continues with Chloé's email: the code step
   shows, the code sent to Chloé.
3. Mallory types five wrong codes: "Wrong code." each time.
4. Mallory types the right code, as if guessed: "This code is no
   longer valid. Send a new code."

## A password is guessed

Threat:
- /security/public/password-guess

Start:
- Alice has an account with a password.
- Mallory, an anonymous attacker, knows her email.

Steps:
1. Mallory, on Sign in, continues with Alice's email and types ten
   wrong passwords: "Wrong password." each time.
2. Mallory types Alice's password: "Too many wrong passwords. Sign in
   with a code, or try again in 15 minutes."
3. Alice, on Sign in, continues with her email, chooses "Forgot your
   password? Get a code by email." and types the code from her email.
   In the dialog "Change my password", she chooses "Not now": My
   associations shows.

## A session left open

Threat:
- /security/own-browser/stolen-session

Start:
- Alice has an account with a password, and signed in with it on her
  computer, then left it.
- Mallory uses that computer.

Steps:
1. Mallory, from the menu, opens "Change my password" and types a new
   password with ten wrong current passwords: "Wrong password." each
   time.
2. Mallory types the right current password, as if guessed, and a new
   one: "Too many wrong passwords. Sign in again with a code, or try
   again in 15 minutes."
