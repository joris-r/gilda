# Gilda: security

Assets:
- The schedule of each association: who may read it, and who may
  change it.
- The users' emails.
- The availability of the service.

## Public

Statements:
- The public pages and actions, for anyone, signed in or not.

Actors:
- An anonymous attacker on the internet.

Threats:
- [guess] An attacker guesses a token or a session id.
  - Mitigated: tokens and session ids too long to guess.
    - /technical/identifiers-and-security/token
- [enumeration] Someone who knows an email learns whether it has an
  account.
  - Accepted: Sign in tells whether it has an account, with or without
    a password, and, invitation only, whether it may create one.
- [password-guess] An attacker tries passwords against an email.
  - Mitigated: password sign-in pauses for an email after 10 wrong
    passwords in 15 minutes; the code still signs its user in; a
    common password is refused.
    - /core/operations/sign-in/paused
    - /core/operations/set-password/paused
    - /core/operations/sign-in-by-code
    - /core/operations/set-password/common-password
  - Accepted: 10 tries every 15 minutes for each email, Sign in and
    Set password together, against passwords of at least 8 characters,
    none of the common ones except those set before they were refused;
    an attacker keeps an email's password sign-in and password change
    paused; its user signs in with a code, which lets them change it.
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
- [oversized] An attacker sends an oversized password to make the server
  hash it, or an oversized email.
  - Mitigated: a password of more than 128 characters and an email of
    more than 320 are refused before any hashing or storage.
    - /core/operations/sign-in/long-password
    - /core/operations/set-password/long-password
    - /core/operations/general/malformed
  - Accepted: the size of the request itself, which no limit bounds.
- [access-link-email] The holder of an old sign-in link learns its
  user's email.
  - Accepted: the email, on Access link, as long as the user's account
    exists.

## Share link

Statements:
- The shared schedule, for whoever holds the link.

Actors:
- The holder of a share link it was not meant for.

Threats:
- [share-forwarded] A share link reaches someone it was not meant for.
  - Mitigated: a manager revokes the link, or replaces it with a new
    one.
    - /planning/operations/revoke-share-link/revoked
    - /planning/operations/create-share-link/created
  - Accepted: the association's Schedule, as a member sees it, until
    the link is revoked or replaced.
- [flood-shared] The holder of a share link floods the requests of the
  shared schedule that build many weeks.
  - Mitigated: each request builds 168 days at most.
    - /planning/operations/get-schedule/long
    - /planning/operations/get-schedule/default
  - Accepted: as many requests as sent, without limit.

## Signed-in

Statements:
- The pages and actions of a signed-in user, for any user.

Actors:
- An anonymous attacker on the internet, through another site the user
  opens.

Threats:
- [csrf] Another site makes a signed-in user's browser run an action.
  - Mitigated: the actions refuse requests from other sites.
    - /ui/actions/cross-site

## Association

Statements:
- The pages and actions of an association, for its members, as volunteer
  or manager.
- The managers of an association trust each other.

Actors:
- A signed-in user of another association.
- A volunteer acting beyond their role.
- A former member of an association.
- A member of an association, acting within their role, against the
  other members.
- A manager of an association, against the people they add as members.

Threats:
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
    - /planning/operations/register/replacing-none
    - /planning/operations/edit-absence/unknown
    - /planning/operations/delete-absence/unknown
    - /planning/operations/cancel-absence-registrations/unknown
    - /planning/operations/cancel-absence-registrations/not-own
- [other-member] A member changes another member's absences, or
  cancels their registrations, through the absence's id.
  - Mitigated: the absence operations take only the user's own
    absences.
    - /planning/operations/edit-absence/unknown
    - /planning/operations/delete-absence/unknown
    - /planning/operations/cancel-absence-registrations/unknown
    - /planning/operations/cancel-absence-registrations/not-own
- [volunteer] A volunteer runs an operation of the managers.
  - Mitigated: the managers' operations refuse volunteers, who act
    only for themselves.
    - /core/operations/general/manager
    - /planning/operations/general/other
    - /planning/operations/change-registration/forbidden
- [former-member] A removed member keeps reaching the association with
  their session.
  - Mitigated: removal ends the membership, which the mitigations of
    /security/association/other-association then refuse.
    - /core/operations/remove-member
- [injection] A user's text runs as HTML or script in another user's
  browser.
  - Mitigated: templates escape every value they show, and write as a
    JavaScript literal every value inside a Datastar expression.
    - /technical/identifiers-and-security/escape
    - /technical/identifiers-and-security/js-literal
- [flood-weeks] A member floods the requests that build many weeks.
  - Mitigated: each request builds 168 days at most.
    - /planning/operations/get-schedule/long
    - /planning/operations/get-schedule/default
  - Accepted: as many requests as sent, without limit.
- [flood-invitations] A manager floods the invitation emails.
  - Accepted: one email per request, without limit, to the members of
    their associations, who are any address the manager adds, each
    email holding the association's name the manager chose.
- [header-injection] A manager puts a line break in an association's
  name to alter the subject of the invitation emails.
  - Mitigated: a name holds no line break.
    - /core/model/name/line
    - /core/operations/general/malformed
- [impersonation] A member takes a name that passes for another
  member's.
  - Mitigated: a member's local name, or their display name where it
    is their member name, cannot be another member's member name, nor
    a variant of another member's display name.
    - /core/operations/set-local-name/taken
    - /core/operations/change-display-name/taken
    - /core/model/name/line
  - Accepted: a name that looks like another, in other characters, or
    a variant of another member's local name; a name a manager gives
    in Add a member, suffixed when it is another member's; the past
    registrations of a former member, which show their display name,
    whatever they change it to; the
    Association screen shows each member's email. A refusal tells whether a
    name is a variant of another member's display name, even one the
    association does not show.

## Inbox

Statements:
- The email inbox, which receives the sign-in codes and the invitations,
  for whoever can read it.

Actors:
- Someone with access to a user's inbox.

Threats:
- [inbox-code] Someone with access to the inbox signs in with a code
  from it.
  - Mitigated: a code lasts 30 minutes and one sign-in, and an
    invitation signs no one in.
    - /core/operations/request-sign-in-code/sent
    - /core/operations/sign-in-by-code/signed-in
    - /core/ui/access/signed-out
  - Accepted: the user's account, by asking for a code while reading
    the inbox, until the session ends as
    /security/own-browser/stolen-session says.

## Own browser

Statements:
- The browser of a signed-in user, for whoever can use it.

Actors:
- Someone with access to a user's own browser.

Threats:
- [stolen-session] Someone with access to the browser takes over its
  session.
  - Mitigated: setting a password asks for the current one, or for a
    code sent to the email when there is none, but in the 15 minutes
    after a sign-in by code; a wrong current password counts as on
    Sign in; and setting a password signs out the user's other
    sessions.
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

## Shared computer

Statements:
- A browser a user signed in on, for whoever uses it after them.

Actors:
- Someone using a shared computer after a user.

Threats:
- [left-open] The next user of the computer takes over a session left
  open.
  - Mitigated: a session opened with "Shared computer (temporary
    sign-in)" ends 6 hours after the sign-in, and its cookie when the
    browser closes.
    - /core/operations/general/shared-expiry
    - /technical/identifiers-and-security/cookie
  - Accepted: the user's account, as
    /security/own-browser/stolen-session says, the session lasting at most
    those 6 hours.
- [unchecked] A user signs in without checking "Shared computer
  (temporary sign-in)", and leaves the session open.
  - Accepted: the user's account, as
    /security/own-browser/stolen-session says.
- [saved-password] The browser saves the password, and the next user
  signs in with it.
  - Mitigated: with "Shared computer (temporary sign-in)" checked, the
    browser is not offered to remember the password.
    - /core/ui/sign-in/shared-password
  - Accepted: the user's account, through a browser that saves the
    password anyway, or saves one set or changed in the header's
    dialogs.
- [after-sign-out] The next user reads what the browser kept after
  sign-out.
  - Accepted: the last pages seen, through Back, until the browser
    drops them; the URLs in the history, invitation and old sign-in
    links included, with their user's email; the email suggested on
    Sign in.
- [secret-in-url] The next user reads in the history what a form put
  in its URL, a password or a code included.
  - Mitigated: a form is never sent by the browser itself.
    - /ui/forms/native

## Database

Statements:
- The stored data and the server's logs, for whoever can copy them.

Actors:
- Someone with access to the server or its backups.

Threats:
- [database-theft] An attacker copies the database.
  - Mitigated: passwords are stored hashed; a common password is
    refused.
    - /technical/identifiers-and-security/hashed
    - /technical/identifiers-and-security/common-passwords
    - /core/operations/set-password/common-password
  - Accepted: the password hashes, to guess offline, against Argon2
    and passwords of at least 8 characters, none of the common ones
    except those set before they were refused; everything else, the
    session ids and codes included, stored in clear: with them it acts
    as each user with a live session or unexpired code, and reads each
    shared schedule.
- [logged-email] Someone with access to the server's logs reads the
  emails in the URLs opened.
  - Accepted: the email of each user who opened an invitation or Sign
    in with an email in its URL, as long as the logs keep it, after
    the account's deletion included.
- [logged-secret] Someone with access to the server's logs reads what
  a form put in its URL, a password or a code included.
  - Mitigated: a form is never sent by the browser itself.
    - /ui/forms/native
- [logged-error] Someone with access to the server's logs reads users'
  data and secrets in the traceback of an error.
  - Mitigated: a logged database error leaves out the list of its
    query's parameters.
    - /technical/deployment-and-local-development/query-values
  - Accepted: what the error's own message holds, as long as the logs
    keep it: the values or the whole row PostgreSQL names, session ids,
    codes, share links and password hashes included; the email a
    sign-in code could not be sent to; and the path of the request, a
    share link's included.
- [logged-share-link] Someone with access to the server's logs reads a
  share link in the URLs opened.
  - Accepted: the association's Schedule, as long as the logs keep the
    link, until it is revoked or replaced.
