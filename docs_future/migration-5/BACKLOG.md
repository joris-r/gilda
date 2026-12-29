# Migration to the distributed parts of Dev43 5

`docs/` goes from the form of Dev43 5.0.0-beta.91 to that of beta.95:
several parts, each with its own state, that work together by calls. Load
`dev43:migrate` and follow "By patches"; of its step To 5.0, take only the
points whose earlier form is still in `docs/`. `docs/`, the tests and the
code stay as they are until the landing. The trailer `Dev43:` keeps
5.0.0-beta.91 until the last commit of the landing. If something does not
fit the form, stop and give the human the issue for the plugin; never change
the plugin.

Patches 1 to 3 are of shape `specify-future`, each in a session of its own,
with the gates Specification Exploration and Specification Verification.
The facts each one needs are under Lessons, by its number.

## Outline

1. Parts and home: the parts and their channels, the state of each part,
   what all the calls share, the session and the language that a browser
   keeps, and the whole of home, the smallest domain, to try the form.
2. Core: its operations, its calls and its pages, with the operation that
   the header reads and the password offer.
3. Planning: its operations, its calls and its pages, with the three
   decisions on the Schedule; then the soundness check of the whole `docs/`.
4. Landing: `migrate`, the patches go to `docs/`, then the tests, then the
   code, for the actions of a page loaded for another user.

## Changes of behavior

- /api/general/signed-out: today, a request both signed out and malformed
  leads to `/`; it may now be refused as malformed too. The code does not
  change.
- /core/operations/use-session/used: today, an action from a page loaded for
  Ana, once Ben has signed in from another tab, acts for Ben; it will count as
  signed out, as /core/operations/use-session/other-user: nothing changes, and
  the page goes to `/`. "Sign out" still signs out whoever is signed in.
- /core/operations/delete-account/signed-out: today, it clears the `session`
  cookie; it will not, so that Ben stays signed in.
- /planning/ui/page-schedule/new-day: on a page loaded for Ana, once Ben has
  signed in from another tab, a change of day shows the weeks again for Ben;
  the page will go to `/`, as any call of such a page.
- /planning/operations/register/taken: today, a member who already has the
  slot gets "Someone took this slot in the meantime."; as
  /planning/operations/register/held, it will count as a success: nothing
  changes, the menu closes and the Schedule shows again, also when the
  registration is still to confirm.
- /planning/operations/change-registration/other: today, a registration
  already confirmed, or already cancelled, gives "Something went wrong. Try
  again."; as /planning/operations/change-registration/already, it will count
  as a success, for "OK" on My associations also.

These nine only correct `docs/`, to say what the software does:

- /api/general/compressed: every answer; now, all but a short one and the
  page of a path that leads nowhere.
- /api/use-session/request: every request; now, all but one for a path that
  leads nowhere.
- /home/ui/page-my-associations/away: after the note of a proposed
  registration, the note starts with a capital.
- /core/ui/component-header/language-change: a value that is no language, in
  a forged request, sets no cookie, and the page loads again.
- /core/ui/component-header/offer: the dialog asks no proof; now, it asks one
  when the page first loads more than 15 minutes after the sign-in by code.
- /planning/ui/page-schedule/new-day and /planning/ui/page-shared-schedule/new-day:
  the day of the browser was compared with that of the server; now, with its
  own at the last such load, and a hidden tab waits until it shows again.
- /core/ui/page-association/show: a manager who removes themselves went both
  to `/` and to Unknown association; now, only to `/`.
- /core/ui/component-header/password-click: the dialog, opened again after a
  password refused for want of a proof, showed none; it shows the one to give.
- /common/technical/server/hashed: a current password of more than 128
  characters is not hashed either.

## Lessons

Landing:

- 4: an action carries the user its page was loaded for, as
  /core/api-server/general/viewer: one place in the page, one on the server,
  read by `find_current_user`.
- 4: a stored session without `offer_password` has `password_offered`
  `false`: no migration.
- 4: `use-display-name-click`, of Dialog My name here, was part of `submit`:
  the tests of "Use my display name" are to cite it.
- 4: each new `[signed-out]` needs a test: the one over the table of all the
  actions, in `backend/tests/planning/test_general_rules.py`, can cite them.
- 4: the backlog of the project holds, under "Specification, corrections",
  what the patches wrote of `[cookie-set]`, `[compressed]`, `[request]` and
  `[away]`: remove it.
- 4: a manager who removes themselves is now the case `[left]` of
  /core/operations/remove-member and of its share in planning: the tests of
  `removed`, and of the outcome of the dialog, that do so are to cite it.
- 4: `[held]` and `[already]` need their tests and their code: their answer
  brings the Schedule again, as that of `[self]` or `[cancel]`. A test of
  `taken` or `other` that plays these cases is to follow them.
