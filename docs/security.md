# Security

## Assets

- The schedule of each association: who may read it, and who may
  change it.
- The users' emails.
- The availability of the service.

## Actors

- An anonymous attacker on the internet.
- A signed-in user of another association.
- A volunteer acting beyond their role.
- A former member of an association.
- The holder of a share link it was not meant for.
- Someone with access to a user's inbox or browser.
- Someone with access to the server or its backups.

The managers of an association trust each other.

## Boundaries

- Public: the public pages and actions, for anyone, signed in or not.
- Share link: the shared schedule, for whoever holds the link.
- Signed-in: the pages and actions of a signed-in user, for any user.
- Association: the pages and actions of an association, for its
  members, as volunteer or manager.
- Inbox: the email inbox, which receives the sign-in codes and the
  invitations, for whoever can read it.
- Browser: the browser of a signed-in user, for whoever can use it.
- Database: the stored data, for whoever can copy it.

## Threats

### Public

- [guess] An attacker guesses a token or a session id.
  - Mitigated: tokens and session ids too long to guess.
    - /technical/identifiers-and-security
- [enumeration] Someone who knows an email learns whether it has an
  account.
  - Accepted: Sign in tells whether it has an account, with or without
    a password, and, invitation only, whether it may create one.
- [password-guess] An attacker tries passwords against an email.
  - Mitigated: password sign-in pauses for an email after 10 wrong
    passwords in 15 minutes; the code still signs its user in.
    - /core/operations/sign-in/paused
    - /core/operations/set-password/paused
    - /core/operations/sign-in-by-code
  - Accepted: 10 tries every 15 minutes for each email, against
    passwords of at least 8 characters, Sign in and Set password
    together; an attacker keeps an email's password sign-in and
    password change paused; its user signs in with a code, which lets
    them change it.
- [login-csrf] Another site signs a browser in as the attacker.
  - Mitigated: the actions refuse requests from other sites.
    - /ui/actions/cross-site
- [code-guess] An attacker tries sign-in codes against an email.
  - Mitigated: a code lasts 30 minutes and 5 wrong tries, and an email
    gets at most 5 codes an hour.
    - /core/operations/sign-in-by-code/invalid
    - /core/operations/request-sign-in-code/too-many
  - Accepted: 5 codes an hour, 5 tries each, for each email, against a
    million codes.
- [claim-takeover] An attacker who knows the email of a member added
  by a manager signs in as that member.
  - Mitigated: an account without a password is reached only with a
    code sent to its email, and a password is set only once signed in;
    a member who signs in by code and sets a password replaces one set
    by another, and signs out the other's sessions.
    - /core/operations/sign-in-by-code
    - /core/operations/general/signed-out
    - /core/operations/set-password/set
    - /core/model/user/verified-password
    - /core/operations/migrate-accounts/unverified
- [flood] An attacker floods the public requests that send emails.
  - Mitigated: an email gets at most 5 codes an hour.
    - /core/operations/request-sign-in-code/too-many
  - Accepted: 5 emails an hour to each address, without limit on the
    addresses; only to a user's or the superuser's when invitation
    only.

### Share link

- [share-forwarded] A share link reaches someone it was not meant for.
  - Mitigated: a manager revokes the link, or replaces it with a new
    one.
    - /planning/operations/revoke-share-link/revoked
    - /planning/operations/create-share-link/created
  - Accepted: the association's Schedule, as a member sees it, until
    the link is revoked or replaced.
- [flood-shared] The holder of a share link floods the requests of the
  shared schedule that build many weeks.
  - Accepted: as many requests as sent, without limit, each building
    the weeks up to the one after the planning period's end, which a
    manager sets without limit, or a little over 520 weeks for More
    weeks and the refresh on a new day.

### Signed-in

- [csrf] Another site makes a signed-in user's browser run an action.
  - Mitigated: the actions refuse requests from other sites.
    - /ui/actions/cross-site

### Association

- [other-association] A user who is not a member reads or changes an
  association, or a member reaches the data of another association
  through its ids.
  - Mitigated: every page and operation of an association, but the
    shared schedule, refuses non-members, and the ids given lead only
    to that association's data.
    - /core/ui/unknown-association/shown
    - /core/operations/general/member
    - /core/operations/general/manager
    - /core/operations/general/not-member
    - /planning/operations/general/unknown
    - /planning/operations/edit-absence/unknown
    - /planning/operations/delete-absence/unknown
- [volunteer] A volunteer runs an operation of the managers.
  - Mitigated: the managers' operations refuse volunteers, who act
    only for themselves.
    - /core/operations/general/manager
    - /planning/operations/general/other
    - /planning/operations/change-registration/forbidden
- [former-member] A removed member keeps reaching the association with
  their session.
  - Mitigated: removal ends the membership, which the mitigations of
    /security/threats/other-association then refuse.
    - /core/operations/remove-member
- [injection] A user's text runs as HTML or script in another user's
  browser.
  - Mitigated: templates escape every value they show.
    - /technical/identifiers-and-security
- [flood-weeks] A member floods the requests that build many weeks.
  - Accepted: as many requests as sent, without limit, each building
    the weeks up to the one after the planning period's end, which a
    manager sets without limit, or a little over 520 weeks for More
    weeks and the refresh on a new day.
- [flood-invitations] A manager floods the invitation emails.
  - Accepted: one email per request, without limit, to the members of
    their associations, who are any address the manager adds, each
    email holding the association's name the manager chose.

### Inbox

- [inbox-code] Someone with access to the inbox signs in with a code
  from it.
  - Mitigated: a code lasts 30 minutes and one sign-in, and an
    invitation signs no one in.
    - /core/operations/request-sign-in-code/sent
    - /core/operations/sign-in-by-code/signed-in
    - /core/ui/access/signed-out
  - Accepted: the user's account, by asking for a code while reading
    the inbox, until the session ends as
    /security/threats/stolen-session says.

### Browser

- [stolen-session] Someone with access to the browser takes over its
  session.
  - Mitigated: a session opened as on a shared computer ends after 6
    hours; setting a password asks for the current one, or for a code
    sent to the email when there is none, but in the 15 minutes after
    a sign-in by code; a wrong current password counts as on Sign in;
    and setting a password signs out the user's other sessions.
    - /core/operations/general/shared-expiry
    - /core/operations/sign-in-by-code/grant
    - /core/operations/set-password/no-proof
    - /core/operations/set-password/paused
    - /core/operations/set-password/wrong-password
    - /core/operations/set-password/invalid
    - /core/operations/set-password/wrong-code
    - /core/operations/set-password/set
  - Accepted: the user's account, until the session is signed out,
    unused for 14 days, 6 hours old when shared, replaced by a sign-in
    in that browser, or the user sets a password or deletes their
    account; and, through a password the attacker sets from the
    session in the 15 minutes after a sign-in by code, until the user
    sets a password.
- [stolen-manager] A stolen manager session deletes an association
  for good.
  - Accepted: every association the user manages.

### Database

- [database-theft] An attacker copies the database.
  - Mitigated: passwords are stored hashed.
    - /technical/identifiers-and-security
  - Accepted: the password hashes, to guess offline, against Argon2
    and passwords of at least 8 characters; everything else, the
    session ids and codes included, stored in clear: with them it acts
    as each user with a live session or unexpired code, and reads each
    shared schedule.
