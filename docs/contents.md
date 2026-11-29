# Contents

The emails. Each is sent in the interface's language, as
/ui/language/emails; the English text, then the French.

## Sign-in link email

Sent by Request access link. Goal: give the user
their lasting sign-in link, and say to keep the email.

- Subject: `Your sign-in link`.
- One line asking to sign in by opening the link, one saying to keep
  the email as the link stays valid until revoked, then the link.

```
Subject: Your sign-in link

Sign in by opening this link. Keep this email: the link stays valid
until you revoke it.

https://…/access?token=…
```

```
Subject: Votre lien de connexion

Connectez-vous en ouvrant ce lien. Conservez cet e-mail : le lien
reste valable jusqu'à ce que vous le révoquiez.

https://…/access?token=…
```

## Sign-in code email

Sent by Request sign-in code. Goal: give the user the code to type on
Sign in, say how long it lasts, and what to do if they did not ask for
it.

- Subject: `Your Gilda code: <code>`.
- The code alone on its line, then one line saying it is valid for 30
  minutes, then one saying to ignore the email if they did not ask for
  it.

```
Subject: Your Gilda code: 123456

123456

Type this code on Gilda to sign in. It is valid for 30 minutes.

If you did not ask for it, ignore this email.
```

```
Subject: Votre code Gilda : 123456

123456

Saisissez ce code sur Gilda pour vous connecter. Il est valable
30 minutes.

Si vous ne l'avez pas demandé, ignorez cet e-mail.
```
