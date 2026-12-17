# Gilda: contents

Statements:
- The emails and the notices.
- Each email is sent in the interface's language, as /ui/language/emails;
  its examples give the English text, then the French.

## Invitation email

Goal:
- Invite the member to their association's schedule, and say how they
  sign in.

Structure:
1. Subject: `<association>: your volunteer schedule`.
2. One line inviting them to the association's schedule.
3. The link.
4. One line saying they sign in with this email and a code sent to it,
   or their password if they chose one.

Example:
- English:
    ```
    Subject: Jardin partagé: your volunteer schedule

    You are invited to the volunteer schedule of Jardin partagé:

    https://…/association/jardin-partage?email=chloe@example.org

    Sign in with this email: a code will be sent to it, or use your
    password if you have chosen one.
    ```
- French:
    ```
    Subject: Jardin partagé : votre planning de bénévoles

    Vous êtes invité·e au planning des bénévoles de Jardin partagé :

    https://…/association/jardin-partage?email=chloe@example.org

    Connectez-vous avec cet e-mail : un code vous y sera envoyé, ou
    utilisez votre mot de passe si vous en avez choisi un.
    ```

## Sign-in code email

Goal:
- Give the user the code to type on Gilda, to sign in or to set a
  password, say how long it lasts, and what to do if they did not ask
  for it.

Structure:
1. Subject: `Your Gilda code: <code>`.
2. The code alone on its line.
3. One line saying it is valid for 30 minutes.
4. One line saying to ignore the email if they did not ask for it.

Example:
- English:
    ```
    Subject: Your Gilda code: 123456

    123456

    Type this code on Gilda. It is valid for 30 minutes.

    If you did not ask for it, ignore this email.
    ```
- French:
    ```
    Subject: Votre code Gilda : 123456

    123456

    Saisissez ce code sur Gilda. Il est valable 30 minutes.

    Si vous ne l'avez pas demandé, ignorez cet e-mail.
    ```

## No JavaScript notice

Goal:
- Tell a visitor whose browser runs no scripts that Gilda cannot work,
  and what to do.

Structure:
1. One sentence saying that Gilda needs JavaScript.
2. One asking to enable it in the browser.

Constraints:
- In the interface's language.
- English: "Gilda needs JavaScript to work. Please enable it in your
  browser."
- French: "Gilda a besoin de JavaScript pour fonctionner. Veuillez
  l'activer dans votre navigateur."

## Not started notice

Goal:
- Tell a visitor whose browser runs scripts but could not start Gilda's
  that Gilda cannot work, and what to do.

Structure:
1. One sentence saying that Gilda could not start.
2. One asking to reload the page and, if it happens again, to check
   that nothing in the browser blocks its scripts.

Constraints:
- In the interface's language.
- English: "Gilda could not start. Reload the page; if this keeps
  happening, check that nothing in your browser blocks its scripts."
- French: "Gilda n'a pas pu démarrer. Rechargez la page ; si cela se
  reproduit, vérifiez que rien dans votre navigateur ne bloque ses
  scripts."
