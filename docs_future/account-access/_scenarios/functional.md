# Functional scenarios

## A volunteer becomes manager

× Alice, Bruno, Chloé and David have no account.

× - Alice creates her account and opens the confirmation link from her
×   email, then creates the association "Jardin partagé".
× - On its Members page, she adds Bruno as manager, and Chloé and David
×   as volunteers. She signs out.
× - Chloé creates her account with her email and opens the confirmation
×   link. My associations shows Jardin partagé, VOLUNTEER. She signs
×   out.
× - Bruno creates his account with his email, opens the confirmation
×   link, then the Members of
×   Jardin partagé and promotes Chloé: "Chloé is now manager." He signs
×   out.
× - Chloé signs in. My associations shows Jardin partagé, MANAGER. She
×   signs out.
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
  the Members of Jardin partagé and promotes Chloé: "Chloé is now manager." He signs out.
- Chloé signs in with a code. My associations shows Jardin partagé,
  MANAGER. She signs out.

## A forgotten password

× Alice has an account.

× - On Sign in, she follows "Forgot your password?" and asks for a reset
×   link.
× - She opens the link from her email and chooses a new password: My
×   associations shows, signed in. She signs out.
× - She signs in with her new password; her old one shows "Wrong email
×   or password."

Alice has an account with a password, which she has forgotten.

- On Sign in, she continues with her email, chooses "Forgot your
  password? Get a code by email." and types the code from her email.
  In the dialog "Change my password", she chooses a new password: "Your
  password is set. Your other sessions are signed out." She signs out.
- She signs in with her new password: My associations shows.

## A volunteer signs in by link

× Alice is a manager of Jardin partagé.

× - Alice adds Chloé as a volunteer: on Members, Chloé shows "not joined
×   yet". Alice signs out.
× - Chloé, on Sign in, follows "Sign in with an email link" and asks for
×   a link. She opens the link from her email: My associations shows
×   Jardin partagé, VOLUNTEER. She signs out.
× - She opens the link again: My associations shows, signed in. She
×   signs out.
× - Alice signs in and opens Members: Chloé no longer shows "not joined
×   yet". Alice revokes Chloé's link: "Chloé's sign-in link is revoked."
× - Chloé opens the link: "This link is no longer valid."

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

## A volunteer is invited

Alice is a manager of Jardin partagé.

- Alice adds Chloé as a volunteer: on Members, Chloé shows "not joined
  yet". She sends Chloé an invitation: "Chloé's invitation is sent."
  She signs out.
- Chloé opens the link of the invitation from her email: Sign in shows,
  with her email filled. She continues and types the code from her
  email: the Schedule of Jardin partagé shows, signed in. She signs
  out.
- Alice signs in and opens Members: Chloé no longer shows "not joined
  yet".


## A shared computer

Alice has an account without a password, and has signed in before. It
is noon in Paris.

- On Sign in, she checks "Shared computer (temporary sign-in)", continues with her email
  and types the code from her email: My associations shows.
- Five hours later, she reloads My associations: it still shows.
- Two hours later, she reloads it: Sign in shows.
