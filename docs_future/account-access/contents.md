# Contents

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
