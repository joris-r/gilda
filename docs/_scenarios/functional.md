# Functional scenarios

## A volunteer becomes manager

Alice, Bruno, Chloé and David have no account.

- Alice, on Sign in, continues with her email and asks for a code. She
  types her display name and the code from her email: the dialog "Set
  a password" opens, and she chooses "Not now". She creates the
  association "Jardin partagé".
- On its Members page, she adds Bruno as manager, and Chloé and David
  as volunteers. She signs out.
- Chloé, on Sign in, continues with her email and types the code from
  her email. In the dialog "Set a password", she chooses "Not now".
  My associations shows Jardin partagé, VOLUNTEER. She signs out.
- Bruno signs in with a code the same way, chooses "Not now", opens
  the Members of Jardin partagé and promotes Chloé: "Chloé is now
  manager." He signs out.
- Chloé signs in with a code. My associations shows Jardin partagé,
  MANAGER. She signs out.

## The schedule is filled

Alice is a manager of Jardin partagé; Chloé and David are volunteers
there.

- Alice adds the slots Thursday 10–13 and Saturday 10–13, and a
  closure on the Saturday of the week after next, labelled "Fête du
  quartier".
- Chloé opens the Schedule. That Saturday shows "Closed" and "Fête du
  quartier". She signs up for next week's Thursday 10–13: her name
  shows, green.
- Alice proposes next week's Saturday 10–13 to Chloé: it shows orange,
  with "?".
- Chloé confirms it: it turns green. She cancels her Thursday: her name
  shows struck, red.
- David signs up for that Thursday: his name replaces Chloé's, green.

## A forgotten password

Alice has an account with a password, which she has forgotten.

- On Sign in, she continues with her email, chooses "Forgot your
  password? Get a code by email." and types the code from her email.
  In the dialog "Change my password", she chooses a new password: "Your
  password is set. Your other sessions are signed out." She signs out.
- She signs in with her new password: My associations shows.

## A volunteer signs in by link

Alice is a manager of Jardin partagé.

- Alice adds Chloé as a volunteer: on Members, Chloé shows "not joined
  yet". Alice signs out.
- Chloé, on Sign in, follows "Sign in with an email link" and asks for
  a link. She opens the link from her email: My associations shows
  Jardin partagé, VOLUNTEER. She signs out.
- She opens the link again: My associations shows, signed in. She
  signs out.
- Alice signs in and opens Members: Chloé no longer shows "not joined
  yet". Alice revokes Chloé's link: "Chloé's sign-in link is revoked."
- Chloé opens the link: "This link is no longer valid."

## A password is chosen

Alice is a member of Jardin partagé, added by a manager; she has never
signed in.

- On Sign in, she continues with her email and types the code from her
  email. In the dialog "Set a password", she chooses a password: "Your
  password is set. Your other sessions are signed out." She signs out.
- On Sign in, she continues with her email: the password step shows.
  She signs in with her password: My associations shows.
- From the menu, she changes her password. She signs out.
- She signs in with her old password: "Wrong password." With her new
  one: My associations shows. She signs out.

## The schedule is shared

Alice is a manager of Jardin partagé.

- Alice adds the slot Thursday 10–13 and signs up for next week's
  Thursday.
- In Schedule settings, she creates a share link and copies it. She
  signs out.
- Signed out, she opens the link: the Schedule of Jardin partagé shows
  her name on next week's Thursday.
- She signs in and revokes the share link in Schedule settings. She
  signs out.
- She opens the link: "This link is no longer valid."
