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

These five only correct `docs/`, to say what the software does:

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

## Lessons

Form, tried on a throwaway copy of `docs/` with `check.py spec`:

- 3: copy the form of home: `api-server.md`, its operation and its page.
  The `Default inputs:` of an `api-server.md` give each input by its name
  alone, without its type, or the script does not see it.
- 3: `planning/api-server.md` exists, with its `Format:` complete. The calls
  only the pages make have `Runs:` alone, with `With:` or `Invalid:` when
  needed.
- 3: "signed out, the page goes to `/`" is a first case `[signed-out]`, with
  `user: optional /core/model/user`, still to write in planning, but in
  `change-registration` and the three refinements of core. `common/ui.md`
  answers it for every page.
- 3: the `Default inputs:` `user` and `now` leave `ui.md`, which keeps
  `association`, from the route. What a page showed from them comes from a
  result: add it to the operation. This adds no behavior.
- 3: an event whose every trigger brings its answer with another takes
  `No answer:`, `[!failed]`, `nothing: the answer comes with the page`. The
  code was checked: it holds for `show` of Slots, of Members' preferences, of
  My availability, of Schedule and of Shared schedule, `refresh` of My
  availability and `again` of Schedule. It does not for `more-weeks`,
  `new-day`, `open-menu`, nor `show` of Occurrence menu, whose `arrival` is a
  real call: they keep their outcome.
- 3: a trigger on an operation of the server becomes one on its call; when
  two calls run the operation, name both.
- 3: write in `paths.txt` each cited path that moves, and add each new
  `[signed-out]` to its line for the `signed-out` of `docs/api.md`, whose
  16 tests are chosen by hand at the landing.

Patch 3:

- 3: /planning/api-server/change-registration exists, for the "OK" of My
  associations; its operation has its case `[signed-out]`.
- 3: values the pages lack, to add to the results: `today` for
  `get-schedule` and `get-shared-schedule`; the user, as `viewer`, for
  `get-schedule`; whether the registration is the user's own for
  `show-occurrence`.
- 3: in the code, "Sign up" and the preferences of My availability act for
  the user of the session, not for a member the page sends: they are calls
  of their own, with `member` from `user` under `With:`. "Take over" sends
  the id of the user the page was rendered for.
- 3, to ask the human: an answer lost, then tried again. Today `register`,
  when the member already has the slot, falls in `taken`: the menu loads
  again with "Someone took this slot in the meantime.", which is false.
  Confirm and Cancel already done fall in `other`: "Something went wrong. Try
  again.", as does "OK" on My associations. A case such as `[held]` would say
  something true, or close as a success.
- 3, to ask the human: the clock of the browser. `docs/` compares the day of
  the page's clock with the `today` of the server, so a wrong clock would
  load the Schedule every minute. The code does not: `schedule.js` compares
  the browser's date with the browser's own at the last load, every 30 s and
  when the tab shows again. With a wrong clock, the Today line only changes
  at the wrong moment. Proposed: write what the code does.
- 3, for the soundness check: a manager who removes themselves goes to `/`,
  while /core/ui/page-association/show, which follows, goes to Unknown
  association. The code only goes to `/`.
- 3: the last patch: `security.md` cites the new cases where a threat needs
  them, and the soundness check runs on the whole of `docs/` rendered with
  the feature, one agent per domain, then one on the top level.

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
