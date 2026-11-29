# Abuse scenarios

## A member's account is claimed

Plays /security/threats/claim-takeover.

Alice is a manager of Jardin partagé. Mallory, an anonymous attacker,
knows Chloé's email.

- Alice adds Chloé as a volunteer and signs out. Chloé, on Sign in,
  follows "Sign in with an email link", asks for a link and opens it
  from her email. She signs out.
- Mallory creates an account with Chloé's email and a password of
  their own, then signs in with it, without opening any link: My
  associations shows Jardin partagé, VOLUNTEER.
- Chloé, on Sign in, follows "Forgot your password?" and asks for a
  reset link. She opens it from her email and chooses a new password:
  My associations shows, signed in.
- Mallory reloads My associations: it still shows Jardin partagé,
  signed in.
