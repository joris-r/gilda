# Gilda: security

Assets:
- Accounts: acting as a user, with all they may read and change; reached by
  their password, a code or a session.
- Schedules: what an association holds: its name and identifier, its members
  and their names, its slots, closures and planning period, their
  preferences, absences, notes and registrations, and its share link.
- Emails: the users' email addresses.
- Service: its availability.

Actors:
- Anonymous: anyone on the internet, also through another site that a user
  opens.
- Link holder: someone who holds a share link that was not meant for them.
- User: a signed-in user, against the associations they are not a member of.
- Former member: a signed-in user, against an association they were removed
  from.
- Member: a member of an association, volunteer or manager, against the
  others.
- Manager: a manager of an association, against the people they add to it.
- Inbox reader: someone with access to a user's email inbox.
- Browser user: someone with access to a user's own browser.
- Next user: someone who uses a shared computer after a user.
- Server reader: someone who can copy the server's data, logs or backups.

Trust:
- Manager: Schedules, those of the associations they manage.

## Public

Exposes:
- Accounts, Schedules, Emails, Service, for Anonymous: the pages and the
  actions, those of a signed-in user included.

Threats:
- [!guess] Someone guesses a token of a share link or a session id.
  - Mitigated: they are too long to guess.
    - /common/technical/server/token
- [!no-session] Someone without a session opens a page of a signed-in user,
  or runs one of their actions.
  - Mitigated: every operation that needs a user refuses.
    - /home/operations/list-my-associations/signed-out
    - /core/operations/show-association/signed-out
    - /core/operations/update-association/signed-out
    - /core/operations/delete-association/signed-out
    - /core/operations/add-member/signed-out
    - /core/operations/change-role/signed-out
    - /core/operations/remove-member/signed-out
    - /core/operations/send-invitation/signed-out
    - /core/operations/set-local-name/signed-out
    - /core/operations/create-association/signed-out
    - /core/operations/change-display-name/signed-out
    - /core/operations/set-password/signed-out
    - /core/operations/delete-account/signed-out
    - /planning/operations/show-slots/signed-out
    - /planning/operations/add-slot/signed-out
    - /planning/operations/edit-slot/signed-out
    - /planning/operations/delete-slot/signed-out
    - /planning/operations/add-closure/signed-out
    - /planning/operations/edit-closure/signed-out
    - /planning/operations/delete-closure/signed-out
    - /planning/operations/set-planning-period/signed-out
    - /planning/operations/clear-planning-period/signed-out
    - /planning/operations/show-members-preferences/signed-out
    - /planning/operations/show-availability/signed-out
    - /planning/operations/set-preference/signed-out
    - /planning/operations/add-absence/signed-out
    - /planning/operations/edit-absence/signed-out
    - /planning/operations/delete-absence/signed-out
    - /planning/operations/cancel-registrations/signed-out
    - /planning/operations/set-note/signed-out
    - /planning/operations/delete-note/signed-out
    - /planning/operations/get-schedule/signed-out
    - /planning/operations/show-occurrence/signed-out
    - /planning/operations/register/signed-out
    - /planning/operations/change-registration/signed-out
    - /planning/operations/create-share-link/signed-out
    - /planning/operations/revoke-share-link/signed-out
- [!enumeration] Someone who knows an email learns whether it has an
  account.
  - Accepted: Sign in tells whether it has an account, with or without a
    password, and, invitation only, whether it may create one.
- [password-guess] Someone tries passwords against an email.
  - Mitigated: 10 wrong passwords in 15 minutes pause the password sign-in
    of the email, and a common password cannot be chosen.
    - /core/operations/sign-in/paused
    - /core/operations/sign-in/wrong
    - /core/operations/set-password/common-password
  - Accepted: 10 tries every 15 minutes for each email, Sign in and Set
    password together, against passwords of at least 8 characters, none of
    the common ones except those set before they were refused.
- [!lock-out] Someone who knows an email keeps its user from signing in.
  - Accepted: the user cannot sign in, by password nor by code, as long as
    the attacker goes on: wrong passwords pause the one, and asking for the
    codes of each hour and spending their tries uses up the other. The
    sessions already open go on, but set or change no password meanwhile,
    except in the 15 minutes after a sign-in by code.
- [!login-csrf] Another site signs a browser in as the attacker.
  - Mitigated: the actions refuse requests from other sites.
    - /common/api-server/general/cross-site
- [!code-guess] Someone tries sign-in codes against an email.
  - Mitigated: a code lasts 30 minutes and 5 wrong tries, and an email gets
    at most 5 codes an hour.
    - /core/operations/sign-in-by-code/invalid
    - /core/operations/sign-in-by-code/wrong
    - /core/operations/request-sign-in-code/sent
    - /core/operations/request-sign-in-code/too-many
  - Accepted: 5 codes an hour, 5 tries each, for each email, against a
    million codes.
- [claim-takeover] Someone who knows the email of a member added by a
  manager signs in as that member, before or after them.
  - Mitigated: an account has no password until its email is confirmed, and
    without one it opens only with a code sent to that email, which 5 wrong
    tries spend.
    - /core/model/user/verified-password
    - /core/operations/sign-in/no-account
    - /core/operations/sign-in-by-code/invalid
    - /core/operations/sign-in-by-code/wrong
  - Accepted: the tries that /security/public/code-guess leaves, and, once
    the member has a password, /security/public/password-guess.
- [!flood] Someone floods the public requests, those that send emails or
  check a password included.
  - Mitigated: an email gets at most 5 codes an hour.
    - /core/operations/request-sign-in-code/too-many
  - Accepted: as many requests, and as much data, as sent, without limit; 5
    emails an hour to each address, without limit on the addresses, but only
    to a user's or the superuser's when invitation only.
- [!oversized] Someone sends an oversized password to make the server hash
  it, or an oversized email.
  - Mitigated: a password of more than 128 characters and an email of more
    than 320 are refused before any hashing or storage.
    - /core/operations/sign-in/long-password
    - /core/operations/set-password/long-password
    - /common/technical/server/hashed
    - /core/model/email/long
    - /common/api-server/general/malformed
  - Accepted: the size of the request itself, which no limit bounds.

## Share link

Exposes:
- Schedules, Service, for Link holder and Former member: the shared schedule.

Threats:
- [!share-forwarded] A share link reaches someone it was not meant for, or
  stays with a manager since removed.
  - Mitigated: a manager revokes the link, or replaces it with a new one,
    and the old one then shows nothing.
    - /planning/operations/revoke-share-link/revoked
    - /planning/operations/create-share-link/created
    - /planning/operations/get-shared-schedule/unknown
  - Accepted: the association's Schedule, as a member sees it, until the
    link is revoked or replaced.
- [!flood-shared] The holder of a share link floods the requests of the
  shared schedule.
  - Mitigated: each request builds 168 days at most.
    - /planning/operations/get-shared-schedule/long
    - /planning/operations/get-shared-schedule/schedule
  - Accepted: as many requests as sent, without limit.

## Signed-in

Exposes:
- Accounts, for Anonymous: the actions of a signed-in user, through another
  site they open.
- Schedules, Service, for User: the pages and the actions of any signed-in
  user.

Threats:
- [!csrf] Another site makes a signed-in user's browser run an action.
  - Mitigated: the actions refuse requests from other sites, and a page of
    Gilda framed in another site does not get the session cookie.
    - /common/api-server/general/cross-site
    - /core/api-server/general/cookie
- [!identifier] A user learns that an association has an identifier.
  - Accepted: whether an identifier is taken, by giving it to an association
    they create or manage.
- [!flood-user] A user floods the requests, or fills the database.
  - Accepted: as many requests, and as many associations, with all they
    hold, as sent, without limit.

## Association

Exposes:
- Schedules, Emails, for User, Former member, Member and Manager: the pages
  and the actions of an association.
- Accounts, for Former member, Member and Manager: the names and the texts
  that others see, and the adding of a member.
- Service, for Member and Manager: the pages and the actions of an
  association.

Threats:
- [!outsider] Someone who is not a member, or no longer, reads or changes an
  association, or a member reaches another association through its ids.
  - Mitigated: every operation of an association, but the shared schedule,
    refuses who is not a member, or gives only the associations the user is
    a member of, and the ids given lead only to what is of that association.
    - /home/operations/list-my-associations/listed
    - /core/operations/update-association/manager
    - /core/operations/delete-association/manager
    - /core/operations/add-member/manager
    - /core/operations/change-role/manager
    - /core/operations/remove-member/manager
    - /core/operations/send-invitation/manager
    - /core/operations/set-local-name/member
    - /planning/operations/show-slots/member
    - /planning/operations/add-slot/manager
    - /planning/operations/edit-slot/manager
    - /planning/operations/delete-slot/manager
    - /planning/operations/add-closure/manager
    - /planning/operations/edit-closure/manager
    - /planning/operations/delete-closure/manager
    - /planning/operations/set-planning-period/manager
    - /planning/operations/clear-planning-period/manager
    - /planning/operations/show-members-preferences/manager
    - /planning/operations/show-availability/member
    - /planning/operations/set-preference/member
    - /planning/operations/add-absence/member
    - /planning/operations/edit-absence/member
    - /planning/operations/delete-absence/member
    - /planning/operations/cancel-registrations/member
    - /planning/operations/set-note/member
    - /planning/operations/delete-note/member
    - /planning/operations/get-schedule/member
    - /planning/operations/show-occurrence/member
    - /planning/operations/register/member
    - /planning/operations/change-registration/member
    - /planning/operations/create-share-link/manager
    - /planning/operations/revoke-share-link/manager
    - /core/operations/show-association/unknown
    - /core/operations/change-role/not-member
    - /core/operations/remove-member/not-member
    - /core/operations/send-invitation/not-member
    - /planning/operations/edit-slot/unknown
    - /planning/operations/delete-slot/unknown
    - /planning/operations/edit-closure/unknown
    - /planning/operations/delete-closure/unknown
    - /planning/operations/set-preference/unknown
    - /planning/operations/set-preference/not-member
    - /planning/operations/edit-absence/unknown
    - /planning/operations/delete-absence/unknown
    - /planning/operations/cancel-registrations/not-own
    - /planning/operations/register/not-member
    - /planning/operations/register/taken
    - /planning/operations/register/self
    - /planning/operations/register/proposed
    - /planning/operations/change-registration/unknown
- [!role] A volunteer runs an operation of the managers, or reads what only
  they see, or a member acts for another without being a manager.
  - Mitigated: the managers' operations refuse volunteers, who are given
    neither the preferences, the absences and the notes of others, nor the
    share link; a volunteer acts only for themselves, and an absence is
    changed, and its registrations cancelled, only by its own member.
    - /core/operations/update-association/manager
    - /core/operations/delete-association/manager
    - /core/operations/add-member/manager
    - /core/operations/change-role/manager
    - /core/operations/remove-member/manager
    - /core/operations/send-invitation/manager
    - /planning/operations/add-slot/manager
    - /planning/operations/edit-slot/manager
    - /planning/operations/delete-slot/manager
    - /planning/operations/add-closure/manager
    - /planning/operations/edit-closure/manager
    - /planning/operations/delete-closure/manager
    - /planning/operations/set-planning-period/manager
    - /planning/operations/clear-planning-period/manager
    - /planning/operations/show-members-preferences/manager
    - /planning/operations/set-preference/other
    - /planning/operations/register/other
    - /planning/operations/change-registration/forbidden
    - /planning/operations/create-share-link/manager
    - /planning/operations/revoke-share-link/manager
    - /planning/operations/show-occurrence/volunteer
    - /planning/operations/show-slots/link
    - /planning/operations/show-availability/shown
    - /planning/operations/get-schedule/schedule
    - /planning/operations/edit-absence/unknown
    - /planning/operations/delete-absence/unknown
    - /planning/operations/cancel-registrations/not-own
- [!member-emails] A member gathers the emails of the other members.
  - Accepted: the email of each member of their associations, which
    Association shows to all of them.
- [!injection] A user's text runs as HTML or script in another user's
  browser.
  - Mitigated: templates escape every value they show, and write as a
    JavaScript literal every value inside a Datastar expression.
    - /common/technical/server/escape
    - /common/technical/server/js-literal
- [!impersonation] A member takes a name that passes for another member's.
  - Mitigated: a name that is another member's in the association, ignoring
    case, is refused, or followed by a number when a manager adds the
    member.
    - /core/operations/set-local-name/taken
    - /core/operations/change-display-name/taken
    - /core/operations/add-member/existing-user
    - /core/operations/add-member/new-user
  - Accepted: a name that looks like another's, e.g. `Dana-2` for `Dana`, or
    in other characters; the display name of a member known by another name
    there; the registrations of a former member, the cancelled ones on
    coming days included, which show their display name, whatever they
    change it to. Association shows the email of each member.
- [!added] A manager adds someone without their agreement.
  - Accepted: the person sees the association on My associations, its
    members see their email, whether it is confirmed, and the name the
    manager typed, and a manager may propose them for slots; they leave only
    when a manager removes them, or by deleting their account. Once they
    left, their registrations there show their display name.
- [!flood-association] A member floods the requests of an association, or
  fills the database.
  - Mitigated: each request of the Schedule builds 168 days at most.
    - /planning/operations/get-schedule/long
    - /planning/operations/get-schedule/schedule
  - Accepted: as many requests, and as much data, as sent, without limit.
- [!flood-invitations] A manager floods the invitation emails.
  - Accepted: one email per request, without limit, to the members of their
    associations, who are any address the manager adds, each email holding
    the association's name the manager chose.
- [!header-injection] A manager puts a line break in an association's name
  to alter the headers of the invitation emails.
  - Mitigated: a name holds no line break.
    - /core/model/name/line
    - /common/api-server/general/malformed

## Inbox

Exposes:
- Accounts, Schedules, for Inbox reader: the sign-in codes and the
  invitations.

Threats:
- [!inbox-code] Someone with access to the inbox signs in with a code from
  it.
  - Mitigated: a code lasts 30 minutes and one sign-in, and an invitation
    signs no one in.
    - /core/operations/request-sign-in-code/sent
    - /core/operations/sign-in-by-code/invalid
    - /core/operations/sign-in-by-code/created
    - /core/operations/sign-in-by-code/existing
    - /core/outbound/invitation/email
  - Accepted: the user's account, by asking for a code while reading the
    inbox, as /security/own-browser/stolen-session and
    /security/own-browser/stolen-deletion say; and the name and the
    identifier of the association of each invitation.

## Own browser

Exposes:
- Accounts, for Browser user: the session of a signed-in user.

Threats:
- [stolen-session] Someone with access to the browser takes over its
  session.
  - Mitigated: setting a password asks for the current one, or for a code
    sent to the email when there is none, but in the 15 minutes after a
    sign-in by code; 10 wrong current passwords in 15 minutes pause it; and
    setting a password signs out the user's other sessions.
    - /core/operations/sign-in-by-code/created
    - /core/operations/sign-in-by-code/existing
    - /core/operations/set-password/granted
    - /core/operations/set-password/no-proof
    - /core/operations/set-password/paused
    - /core/operations/set-password/wrong-password
    - /core/operations/set-password/invalid
    - /core/operations/set-password/wrong-code
    - /core/operations/set-password/proved
  - Accepted: the user's account, until the session is signed out, unused
    for 14 days, 6 hours old when shared, replaced by a sign-in in that
    browser, or the user sets a password from another session or deletes
    their account; and, through a password the attacker sets from the
    session in the 15 minutes after a sign-in by code, until the user sets a
    password; the tries that /security/public/password-guess and
    /security/public/code-guess leave; and a sign-in with the password, or a
    change of it, if the browser saved it.
- [!stolen-deletion] The session deletes the user's account, or an
  association they manage, for good.
  - Accepted: the account, and every association the user manages.

## Shared computer

Exposes:
- Accounts, Schedules, Emails, for Next user: the browser a user signed in
  on, during their session or after it.

Threats:
- [!left-open] The next user of the computer takes over a session left open.
  - Mitigated: a session opened with "Shared computer (temporary sign-in)"
    ends 6 hours after the sign-in, and its cookie when the browser closes.
    - /core/operations/use-session/ended
    - /core/operations/keep-session/kept
  - Accepted: the user's account, as /security/own-browser/stolen-session
    and /security/own-browser/stolen-deletion say, the session lasting at
    most those 6 hours with the box checked, without that limit otherwise.
- [!saved-password] The browser saves the password, and the next user signs
  in with it.
  - Mitigated: with "Shared computer (temporary sign-in)" checked, the
    browser is not offered to remember the password.
    - /core/ui/page-sign-in/shared-password
  - Accepted: the user's account, through a browser that saves the password
    anyway, or saves one set or changed in the header's dialogs.
- [!after-sign-out] The next user reads what the browser kept after
  sign-out.
  - Accepted: the pages still open; the last pages seen, through Back, until
    the browser drops them; the URLs in the history, invitation links included, with their
    user's email, and share links; the email suggested on Sign in.
- [!secret-in-url] The next user reads in the history what a form put in its
  URL, a password or a code included.
  - Mitigated: a form is never sent by the browser itself.
    - /common/ui/general/native

## Database

Exposes:
- Accounts, Schedules, Emails, for Server reader: the stored data and the
  server's logs.

Threats:
- [!database-theft] Someone copies the database.
  - Mitigated: passwords are stored hashed, and a common password cannot be
    chosen.
    - /common/technical/server/hashed
    - /core/operations/set-password/common-password
  - Accepted: the password hashes, to guess offline, against Argon2 and
    passwords of at least 8 characters, none of the common ones except those
    set before they were refused; everything else, the session ids and codes
    included, stored in clear: with them they act as each user with a live
    session or an unexpired code, and read each shared schedule.
- [!logged-url] Someone reads in the server's logs the emails, the
  associations and the share links of the URLs opened.
  - Accepted: as long as the logs keep them, the identifier of each
    association whose pages were opened; the email of each user who opened
    an invitation or Sign in with an email in its URL, after the account's
    deletion included; and the association's Schedule, until its link is
    revoked or replaced.
- [!logged-secret] Someone reads in the server's logs what a form put in its
  URL, a password or a code included.
  - Mitigated: a form is never sent by the browser itself.
    - /common/ui/general/native
- [!logged-error] Someone reads in the server's logs users' data and secrets
  in the traceback of an error.
  - Mitigated: a logged database error leaves out the list of its query's
    parameters.
    - /common/technical/server/query-values
  - Accepted: what the error's own message holds, as long as the logs keep
    it: the values or the whole row PostgreSQL names, session ids, codes,
    share links and password hashes included; the email that a sign-in code
    or an invitation could not be sent to; and the path of the request, a
    share link's included.
