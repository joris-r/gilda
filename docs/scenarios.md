# Gilda: scenarios

## A volunteer becomes manager

Start:
- Alice, Bruno, Chloé and David have no account.

Steps:
1. Alice, on Sign in, continues with her email and asks for a code. She
   types her display name and the code from her email: the dialog "Set
   a password" opens, and she chooses "Not now". She creates the
   association "Jardin partagé".
2. On its Association screen, she adds Bruno as manager, and Chloé and David
   as volunteers. She signs out.
3. Chloé, on Sign in, continues with her email and types the code from
   her email. In the dialog "Set a password", she chooses "Not now".
   My associations shows Jardin partagé, VOLUNTEER. She signs out.
4. Bruno signs in with a code the same way, chooses "Not now", opens
   the Association screen of Jardin partagé and promotes Chloé: "Chloé is now
   manager." He signs out.
5. Chloé signs in with a code. My associations shows Jardin partagé,
   MANAGER. She signs out.

## The schedule is filled

Start:
- Alice is a manager of Jardin partagé.
- Chloé and David are volunteers there.

Steps:
1. Alice adds the slots Thursday 10–13 and Saturday 10–13, and a
   closure on the Saturday of the week after next, labelled "Fête du
   quartier".
2. Chloé opens the Schedule. That Saturday shows "Closed" and "Fête du
   quartier". She signs up for next week's Thursday 10–13: her name
   shows, green.
3. Alice proposes next week's Saturday 10–13 to Chloé: it shows orange,
   with "?".
4. Chloé confirms it: it turns green. She cancels her Thursday: her name
   shows struck, red.
5. David signs up for that Thursday: his name replaces Chloé's, green.

## A forgotten password

Start:
- Alice has an account with a password, which she has forgotten.

Steps:
1. On Sign in, she continues with her email, chooses "Forgot your
   password? Get a code by email." and types the code from her email.
   In the dialog "Change my password", she chooses a new password: "Your
   password is set. Your other sessions are signed out." She signs out.
2. She signs in with her new password: My associations shows.

## A volunteer is invited

Start:
- Alice is a manager of Jardin partagé.

Steps:
1. Alice adds Chloé as a volunteer: on Association, Chloé shows "not joined
   yet". She sends Chloé an invitation: "Chloé's invitation is sent."
   She signs out.
2. Chloé opens the link of the invitation from her email: Sign in shows,
   with her email filled. She continues and types the code from her
   email. In the dialog "Set a password", she chooses "Not now": the
   Schedule of Jardin partagé shows, signed in. She signs out.
3. Alice signs in and opens Association: Chloé no longer shows "not joined
   yet".

## A password is chosen

Start:
- Alice is a member of Jardin partagé, added by a manager; she has never
  signed in.

Steps:
1. On Sign in, she continues with her email and types the code from her
   email. In the dialog "Set a password", she chooses a password: "Your
   password is set. Your other sessions are signed out." She signs out.
2. On Sign in, she continues with her email: the password step shows.
   She signs in with her password: My associations shows.
3. From the menu, she changes her password, giving her current one.
   She signs out.
4. She signs in with her old password: "Wrong password." With her new
   one: My associations shows. She signs out.

## A password set later

Start:
- Alice has an account without a password.
- It is noon in Paris.

Steps:
1. On Sign in, she continues with her email and types the code from her
   email. In the dialog "Set a password", she chooses "Not now".
2. Twenty minutes later, she reloads My associations. From the menu,
   she opens "Set a password" and chooses "Send me a code". She types the code from her email and a
   new password: "Your password is set. Your other sessions are signed
   out." She signs out.
3. She signs in with her password: My associations shows.

## The schedule is shared

Start:
- Alice is a manager of Jardin partagé.

Steps:
1. Alice adds the slot Thursday 10–13 and signs up for next week's
   Thursday.
2. In Slots, she creates a share link and copies it. She
   signs out.
3. Signed out, she opens the link: the Schedule of Jardin partagé shows
   her name on next week's Thursday.
4. She signs in and revokes the share link in Slots. She
   signs out.
5. She opens the link: "This link is no longer valid."

## A shared computer

Start:
- Alice has an account without a password, and has signed in before.
- It is noon in Paris.

Steps:
1. On Sign in, she checks "Shared computer (temporary sign-in)",
   continues with her email and types the code from her email: My
   associations shows.
2. Five hours later, she reloads My associations: it still shows.
3. Two hours later, she reloads it: Sign in shows.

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
