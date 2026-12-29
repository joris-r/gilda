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
   the header reads and the password offer; the locks on names, if the human
   wants them in `protocols.md`.
3. Planning: its operations, its calls and its pages, with the three
   decisions on the Schedule; then the soundness check of the whole `docs/`.
4. Landing: `migrate`, the patches go to `docs/`, then the tests, then the
   code if a behavior changes.

## Changes of behavior

- /api/general/signed-out: today, a request both signed out and malformed
  leads to `/`; it may now be refused as malformed too. The code does not
  change.

These three only correct `docs/`, to say what the software does:

- /api/general/compressed: every answer; now, all but a short one and the
  page of a path that leads nowhere.
- /api/use-session/request: every request; now, all but one for a path that
  leads nowhere.
- /home/ui/page-my-associations/away: after the note of a proposed
  registration, the note starts with a capital.

## Lessons

Form, tried on a throwaway copy of `docs/` with `check.py spec`:

- 2, 3: copy the form of home: `api-server.md`, its operation and its page.
  The `Default inputs:` of an `api-server.md` give each input by its name
  alone, without its type, or the script does not see it.
- 2, 3: `core/api-server.md` and `planning/api-server.md` exist, with their
  `Format:` complete. The calls only the pages make have `Runs:` alone, with
  `With:` or `Invalid:` when needed.
- 2, 3: `ui.md` answers only the cases of an operation, so "signed out,
  the page goes to `/`" is a first case `[signed-out]`, with
  `user: optional /core/model/user`, still to write in 33 operations: 8 of
  core, 25 of planning, refinements included. `common/ui.md` answers it for
  every page; the default of `core/ui.md` goes in patch 2.
- 2, 3: the `Default inputs:` `user`, `session`, `config` and `now` leave
  each `ui.md`; planning keeps `association`, from the route. What a page
  showed from them comes from a result: add it to the operation. This adds
  no behavior.
- 2, 3: an event whose every trigger brings its answer with another takes
  `No answer:`, `[!failed]`, `nothing: the answer comes with the page`. The
  code was checked: it holds for `show` of the header and of Association
  (2), and for `show` of Slots, of Members' preferences, of My availability,
  of Schedule and of Shared schedule, `refresh` of My availability and
  `again` of Schedule (3). It does not for `more-weeks`, `new-day`,
  `open-menu`, `send-code` of Sign in, nor `show` of Occurrence menu, whose
  `arrival` is a real call: they keep their outcome.
- 2, 3: a trigger on an operation of the server becomes one on its call;
  when two calls run the operation, name both.
- 2, 3: write in `paths.txt` each cited path that moves, and add each new
  `[signed-out]` to its line for the `signed-out` of `docs/api.md`, whose
  16 tests are chosen by hand at the landing.

Patch 2:

- 2: `language-change` of the header calls /core/api-server/choose-language,
  which nothing calls yet; `core/api-browser.md` keeps the answer. The page
  then loads again, a new instance. A value that is neither `en` nor `fr`,
  in a forged request, sets no cookie, and the code loads the page again all
  the same, where `[malformed]` says refused: settle it there.
- 2: `set-password` takes `session: optional /core/model/session`, and its
  `[signed-out]` also holds when it is none: signed out, the page goes to
  `/`. It changes the session, so its answer sets the cookie.
- 2: no operation reads what the header shows. Add one, run by a call on its
  `arrival`: the display name, the email, whether there is a password,
  whether the session is granted, and the password offer. `granted` then
  leaves the result of `use-session`.
- 2: the offer after a sign-in by code follows an outcome of the page before,
  which a new instance cannot. The code keeps it in the server's session
  (`offer_password`): `set` for a first sign-in without a password, `change`
  for a user with one, none otherwise. It goes to a field of Session, given
  by `sign-in-by-code`, cleared by `set-password` and by the operation of the
  header. A stored session without it has none: no migration. The event
  `offer` keeps its path, and follows the header's `show`.
- 2: a page that shows as signed out (Not found, Shared schedule) leaves the
  offer for the next one. A trigger takes no condition, `arrival, unless`
  being refused by the script: the call gives `signed_out` to the operation,
  whose first case then changes nothing. Sign in holds the header too: its
  `[signed-out]` must not go to `/`, so the event gives its own outcome.
- 2: values the pages lack, to add to the results: the name set, for
  `change-display-name` and `set-local-name`; whether the user now has a
  password, for the case `no-proof` of `set-password`; the user's own display
  name on Association; whether the member removed is the user.
- 2: `update-association` is run by two calls, the name and the identifier.
- 2, to ask the human: do the locks that keep names distinct go to
  `protocols.md`? They are only in the code since `one-at-a-time` was dropped
  (see `git log --grep=one-at-a-time`). `AssociationService._serialize` of
  `core/services.py` takes advisory locks, emails first, then users, then
  associations, each sorted, on `create`, `add_member`, `set_local_name` and
  `change_display_name`. `backend/tests/core/test_names_race.py` tests them.
  An entry of the project backlog would replace them by an index.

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
- 3, to ask the human: when another person signs in from another tab, an
  action of the first tab acts for them, as the server reads the session
  alone. At worst, "Delete my account" in Ana's tab deletes Ben's account.
  It concerns the actions of core too: a change there amends patch 2.
- 3, to ask the human: the clock of the browser. `docs/` compares the day of
  the page's clock with the `today` of the server, so a wrong clock would
  load the Schedule every minute. The code does not: `schedule.js` compares
  the browser's date with the browser's own at the last load, every 30 s and
  when the tab shows again. With a wrong clock, the Today line only changes
  at the wrong moment. Proposed: write what the code does.
- 3: the last patch: `security.md` cites the new cases where a threat needs
  them, and the soundness check runs on the whole of `docs/` rendered with
  the feature, one agent per domain, then one on the top level.

Landing:

- 4: each new `[signed-out]` needs a test: the one over the table of all the
  actions, in `backend/tests/planning/test_general_rules.py`, can cite them.
- 4: the backlog of the project holds, under "Specification, corrections",
  what patch 1 wrote of `[compressed]`, `[request]` and `[away]`: remove it.
  `[cookie-set]` goes with patch 2, once an operation clears the offer.
