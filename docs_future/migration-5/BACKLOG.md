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

- Nothing To Report

## Lessons

Form, tried on a throwaway copy of `docs/` with `check.py spec`:

- 1, 2, 3: a call of the browser and one of the server are two interfaces of
  one kind, and each needs a name: `api-server.md` and `api-browser.md`,
  never `api.md`. The document of `common` holds only for those of the same
  name, so it is `common/api-server.md`, with one `api-server.md` in core,
  planning and home.
- 1, 2, 3: `docs/api.md` goes, as a domain may not cite the top level. What
  names nothing of a domain goes to common (action, cross-site, malformed,
  compressed, logged); the cookie, use-session and purge go to core.
  `trimmed`, `lower-case` and `ids` go to the domains that need them, since
  common cannot cite `trim` nor `normal-email`. `Default inputs:` (`session`,
  `user`, `config`, `now`) are of each document alone: each domain gives its
  own.
- 1, 2, 3: `Format:` of common says once that a call without `Call:` is
  answered by the name of its case and its result, its route and its format
  left free. The calls only the pages make then have `Runs:` alone, with
  `With:` or `Invalid:` when needed.
- 1, 2, 3: `ui.md` answers only the cases of an operation, so "signed out,
  the page goes to `/`" becomes a first case `[signed-out]`, with
  `user: optional /core/model/user`, in the 35 operations that take a user
  without it: 1 of home, 8 of core, 26 of planning, refinements included.
  Its outcome is written once, under `Default outcomes:` of `common/ui.md`,
  in place of the one of core. Propose it in patch 1.
- 1, 2, 3: the `Default inputs:` `user`, `session`, `config` and `now` leave
  each `ui.md`; planning keeps `association`, from the route. What a page
  showed from them comes from a result: add it to the operation. This adds
  no behavior.
- 1, 2, 3: an event whose every trigger brings its answer with another takes
  `No answer:`, `[!failed]`, `nothing: the answer comes with the page`. The
  code was checked: it holds for `show` of My associations (1), of the
  header and of Association (2), and for `show` of Slots, of Members'
  preferences, of My availability, of Schedule and of Shared schedule,
  `refresh` of My availability and `again` of Schedule (3). It does not for
  `more-weeks`, `new-day`, `open-menu`, `send-code` of Sign in, nor `show`
  of Occurrence menu, whose `arrival` is a real call: they keep their
  outcome.
- 1, 2, 3: a trigger on an operation of the server becomes one on its call;
  when two calls run the operation, name both.
- 1, 2, 3: write in `paths.txt` each cited path that moves. About 70
  citations of the tests are of `docs/api.md`; `signed-out` (16) goes to
  several operations, so its tests are chosen by hand at the landing.

Patch 1:

- 1: the parts: Server, one; Browser, one per browser, with the cookies;
  Page, one per page open. Each has a description and `Instances:`.
- 1: the channels, from the code: Page to Server, over HTTP, through Browser,
  which adds its cookies: a request or its answer may be lost, two may arrive
  in another order, and none is sent again (`retryMaxCount: 0` on each
  Datastar action, see `deps_feedback/datastar-01-retry-defaults/`); the
  answer to a change brings the refresh that follows it. Server to Page, as
  the page loads: the answers to the calls of its `arrival`. Server to
  Browser, by the cookies of its answers.
- 1: `technical.md` of core, home and planning hold only `Runs on:`: delete
  them, and their lines in each `README.md`. `operations.md` of planning and
  home take `Part:`, that of core `Default part:`.
- 1: once core has a state on the browser, each section of its
  `migrations.md` needs `Part:`, the server.
- 1: the browser keeps the id of its session, which may have ended since, and
  its language. Proposed: one state in core, its two operations run by
  `core/api-browser.md` on an answer that sets the cookie, or clears it. The
  server never clears the cookie of a session it finds ended or deleted. A
  shared session's cookie goes when the browser closes, the others after a
  year, as the language's.
- 1: the language is chosen by an action of the server, which answers with
  the cookie; a value that is neither `en` nor `fr` sets none. Then the page
  loads again, a new instance, where `docs/` says "the page shows in that
  language". The event is in core's header: patch 2 writes it.
- 1: `security.md` cites `docs/api.md` for cross-site, cookie and malformed:
  move these citations here.
- 1: home needs `today` of each association in the result of its list: its
  page compares dates with `now`, which it does not have.
- 1: the "OK" of My associations cancels a registration of planning: start
  `planning/api-server.md` with that call.

Patch 2:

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
