# Contents

## Confirmation email

× Sent by Create account. Goal: have the
× user confirm their email by opening the link.

× - Subject: `Confirm your email`.
× - One line asking to confirm by opening the link, then the link.

× ```
× Subject: Confirm your email

× Confirm your email by opening this link:

× https://…/verify-email?token=…
× ```

× ```
× Subject: Confirmez votre adresse e-mail

× Confirmez votre adresse e-mail en ouvrant ce lien :

× https://…/verify-email?token=…
× ```

## Password reset email

× Sent by Request password reset. Goal: let the
× user choose a new password, and say how long the link lasts.

× - Subject: `Reset your password`.
× - One line asking to choose a new password by opening the link, valid
×   for one hour, then the link.

× ```
× Subject: Reset your password

× Choose a new password by opening this link, valid for one hour:

× https://…/reset-password?token=…
× ```

× ```
× Subject: Réinitialisez votre mot de passe

× Choisissez un nouveau mot de passe en ouvrant ce lien, valable une heure :

× https://…/reset-password?token=…
× ```

## Sign-in link email

× Sent by Request access link. Goal: give the user
× their lasting sign-in link, and say to keep the email.

× - Subject: `Your sign-in link`.
× - One line asking to sign in by opening the link, one saying to keep
×   the email as the link stays valid until revoked, then the link.

× ```
× Subject: Your sign-in link

× Sign in by opening this link. Keep this email: the link stays valid
× until you revoke it.

× https://…/access?token=…
× ```

× ```
× Subject: Votre lien de connexion

× Connectez-vous en ouvrant ce lien. Conservez cet e-mail : le lien
× reste valable jusqu'à ce que vous le révoquiez.

× https://…/access?token=…
× ```

## Sign-in code email

Sent by Request sign-in code. Goal: give the user the code to type on
Sign in, say how long it lasts, and what to do if they did not ask for
it.

- Subject: `Your Gilda code: <code>`.
- The code alone on its line, then one line saying it is valid for 10
  minutes, then one saying to ignore the email if they did not ask for
  it.

```
Subject: Your Gilda code: 123456

123456

Type this code on Gilda to sign in. It is valid for 10 minutes.

If you did not ask for it, ignore this email.
```

```
Subject: Votre code Gilda : 123456

123456

Saisissez ce code sur Gilda pour vous connecter. Il est valable
10 minutes.

Si vous ne l'avez pas demandé, ignorez cet e-mail.
```

## Invitation email

Sent by Send invitation. Goal: invite the member to their
association's schedule, and say how they sign in.

- Subject: `<association>: your volunteer schedule`.
- One line inviting them to the association's schedule, then the link,
  then one line saying they sign in with this email and a code sent to
  it, or their password if they chose one.

```
Subject: Jardin partagé: your volunteer schedule

You are invited to the volunteer schedule of Jardin partagé:

https://…/association/jardin-partage?email=chloe@example.org

Sign in with this email: a code will be sent to it, or use your
password if you have chosen one.
```

```
Subject: Jardin partagé : votre planning de bénévoles

Vous êtes invité·e au planning des bénévoles de Jardin partagé :

https://…/association/jardin-partage?email=chloe@example.org

Connectez-vous avec cet e-mail : un code vous y sera envoyé, ou
utilisez votre mot de passe si vous en avez choisi un.
```
