# Core: operations

Statements:
- The screens run every operation on the server: an input `user` is
  the signed-in user of the request, and an input `association` the
  association of the screen.

All operations:
- [refused] A refused operation changes nothing, but what its case
  says.
- [trimmed] A display name, a local name or a name given is stored as
  its trimmed form.
- [stays-deleted] A deleted session is never stored again, not even
  by a request made with it before its deletion.
- [shared-expiry] A shared session is deleted 6 hours after its
  `created_at`; a request made with it then is signed out.
- [malformed] An input other than `user` and `association` missing or
  not of its type, a display name, a local name or a name whose trimmed
  form is not a /core/model/name, or an email that is not valid or is
  longer than /core/model/user/email-long allows: refused. An id naming
  nothing, whatever its form, is not malformed when a case refuses it
  for that.
- [signed-out] Signed out, an operation with an input `user`:
  refused.
- [unknown-association] An input `association` that does not exist:
  refused.

Shared rules:
- [manager] In an operation that applies it, a user who is not a
  manager of the association: refused.
- [member] In an operation that applies it, a user who is not a
  member of the association: refused.
- [not-member] In an operation that applies it, a `member` given that
  is no user, or a user who is not a member of the association:
  refused.
- [suffixes] In an operation that applies it, a member gets a member
  name in an association where another member has the same member
  name, or another member whose display name is the same as the
  member's member name has a variant of it as member name: each other member who has the same member name
  gets as local name their member name followed by `-<n>`, then the
  member does. The member name is first cut to its longest start that,
  followed by `-<n>`, fits /core/model/name/long, and trimmed; each
  `<n>` is the smallest number from 1 such that no member there has a
  member name the same as the result. The order among those members is left free.
- [one-at-a-time] In an operation that applies it, requests that concern
  a same association or a same user are served one at a time: each
  reads the state the previous one left. A request waits for everything
  it concerns at once.

Initial state:
- [empty] No user, code, code send, password failure, link, session,
  association or membership; the configuration as the environment
  gives it.

## Look up email

Inputs:
- `email: string`

Cases:
- [password] A user with this email has a password: answers that it
  has an account with a password.
- [no-password] A user with this email has no password: answers that
  it has an account without one.
- [open] No user has this email, and `invitation_only` is false or the
  email is the superuser's: answers that it can create an account.
- [not-invited] Otherwise: answers that it is not invited.

## Request sign-in code

Inputs:
- `email: string`

Cases:
1. [not-invited] /core/operations/look-up-email/not-invited would
   answer: refused.
2. [too-many] 5 SignInCodeSends with this email, the same as for
   /core/model/user/email, were sent in the last hour: refused.
3. [not-sent] The email of /core/operations/request-sign-in-code/sent
   cannot be sent: refused.
4. [sent] Otherwise: a SignInCode for the email, with a random code,
   expiring 30 minutes later, without wrong tries, is stored, replacing
   the email's previous one; a SignInCodeSend with the email, sent now,
   is stored; /contents/sign-in-code-email is sent to the email with
   the code, in the language of /ui/language/emails.

## Sign in by code

Inputs:
- `email: string`
- `code: string`
- `display_name: optional string`
- `shared: boolean`

Cases:
1. [invalid] No SignInCode has this email, or it is expired, or it has
   5 wrong tries: refused.
2. [wrong] The code is not the SignInCode's: refused; the SignInCode's
   wrong tries grow by one.
3. [not-invited] No user has this email, and
   /core/operations/look-up-email/not-invited would answer: refused.
4. [no-name] No user has this email, and no display name is given:
   refused.
5. [created] No user has this email: a user is stored with the display
   name and the email, email verified now, without a password, not
   deleted.
6. [existing] Otherwise: the user with this email gets
   `email_verified_at` set to now, if none.

Then:
- [signed-in] After /core/operations/sign-in-by-code/created or
  /core/operations/sign-in-by-code/existing:
  - the SignInCode is deleted;
  - the user is signed in, as /core/operations/sign-in/new-session;
  - [grant] the new session's `code_grant_until` is, unlike
    /core/operations/sign-in/new-session, 15 minutes later than now;
  - [first] it returns whether this is the user's first sign-in: the
    user was created, or their `email_verified_at` was none;
  - [has-password] it returns whether the user has a password.

## Set password

Inputs:
- `user: /core/model/user`
- `password: string`
- `current_password: optional string`
- `code: optional string`

Cases:
1. [short-password] Password of fewer than 8 characters: refused.
2. [long-password] Password of more than 128 characters (Unicode code
   points): refused.
3. [common-password] Password that, ignoring case, is one of the
   common passwords (/technical/identifiers-and-security): refused.
4. [granted] The request's session is granted: no proof is needed.
5. [no-proof] The user has a password and no current password is
   given, or has none and no code is given: refused.
6. [paused] The user has a password and 10 PasswordFailures of theirs
   in the last 15 minutes: refused.
7. [wrong-password] The user has a password and the current password
   is not theirs: refused; a PasswordFailure of the user, at now, is
   stored.
8. [invalid] The user has no password, and no SignInCode has their
   email, or it is expired, or it has 5 wrong tries: refused.
9. [wrong-code] The user has no password and the code is not the
   SignInCode's: refused; the SignInCode's wrong tries grow by one.
10. [proved] Otherwise: when the user has no password, the SignInCode
   of their email is deleted.

Then:
- [set] After no refusal: the user's password is the one given, their
  sessions other than the request's are deleted, and the request's
  session's `code_grant_until` is none.

## Delete account

Inputs:
- `user: /core/model/user`

Cases:
- [deleted] The user's `deleted_at` is set to now, their email and
  password to none, the SignInCode and the SignInCodeSends of their
  email, their PasswordFailures, their AccessLink and their sessions
  deleted, and each of their memberships ends.
  - [last-manager] In an association where the user was the only
    manager, every remaining member becomes a manager.

## Sign in

Inputs:
- `email: string`
- `password: string`
- `shared: boolean`

Cases:
1. [paused] 10 PasswordFailures of the user with this email in the
   last 15 minutes: refused.
2. [long-password] Password of more than 128 characters (Unicode code
   points): refused, the same way as /core/operations/sign-in/wrong;
   no PasswordFailure is stored.
3. [wrong] Email of no user, or of a user without a password, or wrong
   password: refused, the same way in every case; with a wrong
   password, a PasswordFailure of the user, at now, is stored.

Then:
- [signed-in] After no refusal: the user is signed in.
  - [new-session] A session is stored for the user, created now,
    shared as the input `shared` says, without `code_grant_until`,
    with an id no session has; the `session` cookie set holds it, and
    the session the request came with, if any, is deleted.

## Look up access link

Inputs:
- `token: string`

Cases:
- [known] Token of an AccessLink: returns the email of its user.
- [unknown] Otherwise: returns none.

## Sign out

Cases:
- [signed-out] The session the request came with, if any, is deleted.

## Purge

Purpose:
- Deletes what no longer counts.

Trigger:
- When the served software starts, then every 24 hours while it
  runs.

Cases:
- [purged] Deleted, and nothing else:
  - [codes] each SignInCode that is expired;
  - [code-sends] each SignInCodeSend sent an hour ago or more;
  - [password-failures] each PasswordFailure 15 minutes old or more;
  - [!sessions] each session expired as
    /technical/identifiers-and-security/cookie says, a shared one past
    its 6 hours included only then.

## Create association

Inputs:
- `user: /core/model/user`
- `name: string`
- `slug: string`

Cases:
- [malformed-slug] Slug without the format of
  /core/model/association/slug-format: refused.
- [taken] Slug of an association, or `new`: refused.

Then:
- [created] After no refusal: an association is stored with the name,
  the slug and the timezone, and the user becomes its manager.

## Update association

Purpose:
- Changes the name or the slug.

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `name: optional string`
- `slug: optional string`

Cases:
1. [manager] /core/operations/general/manager applies.
2. [malformed-slug] Slug given, without the format of
   /core/model/association/slug-format: refused.
3. [taken] Slug given, of another association or `new`: refused.

Then:
- [changed] After no refusal:
  - [renamed] the association takes the name given, if any;
  - [new-slug] the association takes the slug given, if any; its
    former slug no longer leads to it, and another association can
    take it;
  - [silent] its members are not told.

## Delete association

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`

Cases:
1. [manager] /core/operations/general/manager applies.
2. [deleted] Otherwise: the association and its memberships are
   erased.
   - [silent] Its members stay users, in their other associations if
     any, and are not told.

## Add member

Statements:
- /core/operations/general/one-at-a-time applies; it concerns the association
  and the user who has the email, if any.

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `display_name: string`
- `email: string`
- `role: one of manager, volunteer`

Cases:
1. [manager] /core/operations/general/manager applies.
2. [already] A member of the association has this email: refused.
3. [existing-user] A user has this email: that user becomes a member
   with the role, their display name unchanged; their local name is
   the display name given in its trimmed form, unless it is their
   display name letter for letter.
4. [new-user] Otherwise: a user without a password is stored with the
   display name and email, email not verified, and becomes a member
   with the role, without a local name.

Then:
- [suffixes] After /core/operations/add-member/existing-user or
  /core/operations/add-member/new-user:
  /core/operations/general/suffixes applies.

## Change role

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `member: /core/model/user`
- `role: one of manager, volunteer`

Cases:
1. [manager] /core/operations/general/manager applies.
2. [not-member] /core/operations/general/not-member applies.
3. [last-manager] The member is the only manager and the role is
   `volunteer`: refused.

Then:
- [changed] After no refusal: the member takes the role.

## Remove member

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `member: /core/model/user`

Cases:
1. [manager] /core/operations/general/manager applies.
2. [not-member] /core/operations/general/not-member applies.
3. [last-manager] The member is the only manager: refused.

Then:
- [removed] After no refusal: the member's membership ends, also when
  the member is the user.

## Send invitation

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `member: /core/model/user`

Cases:
1. [manager] /core/operations/general/manager applies.
2. [not-member] /core/operations/general/not-member applies.
3. [not-sent] The email cannot be sent: refused.

Then:
- [sent] After no refusal: /contents/invitation-email is sent to the
  member, with the association's name and a link to
  `/association/<slug>?email=<email>`, its slug and the member's
  email, in the language of /ui/language/emails set by the user's
  request.

## Set local name

Purpose:
- Sets or clears the user's local name in the association.

Statements:
- /core/operations/general/one-at-a-time applies; it concerns the association
  and the user.
- The new name is the local name given, else the user's display name.

Inputs:
- `user: /core/model/user`
- `association: /core/model/association`
- `local_name: optional string`

Cases:
1. [member] /core/operations/general/member applies.
2. [same] The new name is the user's member name there, letter
   for letter: nothing changes.
3. [taken] The new name, other than the user's own member name there
   ignoring case, is the member name of another member there, or a
   variant of another member's display name: refused.
4. [set] Otherwise: the user's local name there is the local name
   given, or none when none is given or it is their display name,
   letter for letter.

## Change display name

Statements:
- /core/operations/general/one-at-a-time applies; it concerns the user and
  each association they are a member of.

Inputs:
- `user: /core/model/user`
- `display_name: string`

Cases:
1. [same] The display name given is the user's, letter for letter:
   nothing changes.
2. [taken] In an association the user is a member of and where they have
   no local name, the display name given is the member name of another
   member there, or a variant of another member's display name:
   refused; it answers that association's name, the first by name, as
   /ui/name-order.
3. [changed] Otherwise: the user's display name is the one given, and
   their local name is none in each association where it is then the
   display name, letter for letter.

## Migrate slugs

Trigger:
- Once, when slugs were introduced.

Cases:
- [legacy] Each association gets the slug derived from its name,
  followed by `-2`, `-3`… when taken or `new`, the whole cut to keep
  /core/model/association/slug-format.

## Migrate accounts

Trigger:
- Once, when sign-in codes replace the email confirmation and
  the password reset.

Cases:
- [unverified] Each user whose `email_verified_at` is none loses their
  password.
- [tokens] The pending email confirmations and password resets are
  erased.
- [sessions] The sessions of each user whose `email_verified_at` is
  none are deleted.

## Migrate sessions

Trigger:
- Once, when sessions gain `shared` and `created_at`.

Cases:
- [existing] Each stored session is not shared, and created now.

## Migrate session grants

Trigger:
- Once, when sessions gain `code_grant_until`.

Cases:
- [existing] Each stored session has no `code_grant_until`.

## Migrate names

Trigger:
- Once, when names became trimmed.

Cases:
- [trimmed] Each association's name and each user's display name
  becomes its trimmed form, except:
  - [blank-association] a blank association name becomes the
    association's slug;
  - [blank-user] a blank display name becomes `Jane Doe`.

## Migrate invisible names

Trigger:
- Once, when the blank characters grew to those of
  /core/model/name.

Cases:
- [again] /core/operations/migrate-names applies.

## Migrate name lengths

Trigger:
- Once, when names got a maximum length.

Cases:
- [cut] Each association's name and each user's display name longer
  than 100 characters becomes its first 100 characters, trimmed
  again.

## Migrate name lines

Trigger:
- Once, when names became one line.

Cases:
- [existing] Each association's name, each user's display name and
  each local name has each run of blank characters that holds a line
  break replaced by one space; then each local name equal to its
  user's display name, letter for letter, is cleared; then in each
  association, for each
  group of several members whose member names are the same,
  /core/operations/general/suffixes applies to one of them, left
  free.

## Migrate member names

Trigger:
- Once, when members got a member name in each association.

Cases:
- [existing] Each membership has no local name; then, in each
  association, for each group of several members whose member names
  are the same, /core/operations/general/suffixes applies to one of
  them, left free.
