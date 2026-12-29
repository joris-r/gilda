# Dev43

This project follows the Dev43 process. Before any work, load the
`dev43:core` skill and follow it.

If the `dev43:core` skill is missing, ask the human to install the Dev43
plugin from https://github.com/joris-r/dev43
(marketplace `joris-r/dev43`, plugin `dev43@dev43`).


# Project instructions

## Running tests and checks

Run tests and quality checks only through the Makefile targets
(`make test-backend`, `make lint`…): they set the environment and start
the containers.

Save the full output of every test or quality run to a file, then filter
that file; never pipe a run through a filter. Use `grep -a` on that
file: its non-text bytes can make a plain `grep` find nothing.

To pass options to pytest, set `PYTEST_ADDOPTS` on the Makefile
target: `PYTEST_ADDOPTS="-n0 tests/core" make test-backend`.
To pass options to Playwright, set `E2E_ARGS`:
`make test-e2e E2E_ARGS="tests/association.spec.ts"`.

The Tests phase runs `make lint` before its exit commit.

While working, run only the tests relevant to the change: the new and
changed tests, and the tests of the code touched, found as "Changing
what a screen shows" says. Rerun failures alone (`--lf` in pytest,
`--last-failed` in Playwright). Run the full `make test` and
`make lint` before every hand-over and every exit commit.

A change that touches only `docs/`, `docs_future/`, `deps_feedback/`
or `CLAUDE.md` runs neither `make test` nor `make lint`; the Dev43
script checks suffice.

A full `make test` or `make lint` that passed holds for the next
hand-over or exit commit while only those documents have changed
since; it is not run again.

Never stop a run with `pkill -f` or `pgrep -f`: the pattern matches
the shell's own command line and kills it, and the run's server stays
up, so the next run fails on its port. Find the pid (`ss -ltnp | grep
8001`) and `kill` it. Run a suite longer than the foreground timeout
(2 minutes) in the background.

Never start a test run while another one is going: each backend run
empties the test database.

In a worktree other than the main one, run `make` with
`COMPOSE_PROJECT_NAME=gilda`, or Compose starts a second set of
containers on the same ports.

## Writing tests

A test of a newly served page asserts its status, as the Not found page
shares its header.

A test looks for a text within the section or dialog it means, or for
its visible copy: in pytest through the readers of `tests/page.py`,
which keep only what is shown; in Playwright with
`.filter({ visible: true })`. The header's closed dialogs hold hidden
copies of the generic error.

A test asserting only an absence also asserts something present.

A message outside an open modal dialog is hidden: a test checks it
once the dialog is closed.

A test of a message patched into an element also checks that the page
then holds that element.

A test shifting the clock by days across Paris dates starts from noon in
Paris.

Tests read from the database only what no screen shows (ids, rows
already erased).

On My associations a registration's list item sits inside its
association's, so a list item found by a registration's text may be the
association's: a test matches the innermost one, as `listed` of
`tests/core/conftest.py` does.

## Changing what a screen shows

When a change alters what a screen shows, search the tests also by the
visible text (in English and in French) and by the helpers that build
it, not only by the paths they cite: a test may check the text without
citing the path. Search also by the markup a test uses to recognise a
screen (e.g. an input's type) and by the routes it posts to directly
(e.g. `/sign-in`). Search too by the readers that compare a whole line
or its end (e.g. `.lines`, `endswith`): such a test breaks when the line
gains text, without citing its path.
When a refusal becomes a success, search the tests by its message too: a
test may use that refusal only as its setup.

## Looking at a page

To look at a throwaway page with Playwright, put it in
`.playwright-mcp/`, serve that folder with one background `http.server`
on a free port, and save the screenshots there: Playwright refuses
`file:` URLs and paths outside the project, and saves a bare file name
at the project root.

## Releases

The version says what the operator must do, it is not semver.
Major for a new feature (schedule management is the existing one), minor
when a database migration runs, patch otherwise; the highest applies
when several do. Decide the bump from the commits since the last tag.

Before a release, run `make test-e2e-browsers` (the end-to-end suite on
Firefox and WebKit, in the background) besides `make test` and
`make lint`; a failure there blocks the release until the human rules
on it.

`CHANGELOG.md` holds one section per version, newest first, headed
`## 1.2.3 (YYYY-MM-DD)`, listing the changes of that version alone, in
plain lines a user understands. A minor release starts its section with
a line `Migration: run the database migrations before starting this version.`

A release is a dedicated commit, `[release] <version>`, that changes only
`CHANGELOG.md` and the version of `backend/pyproject.toml` (with
`backend/uv.lock`, through `uv lock`), with the state trailers and Next
`Pause`. Tag it
`v<version>`, annotated (`git tag -a`). Never push: the human does.

## Dependencies

`deps_feedback/` holds the issues found in the project's dependencies,
one folder per issue, named `<dependency>-<nn>-<subject>`. Take them
into account. Each folder's `STATUS.md` says whether the issue is
reported, what in the project works around it, the backlog entry
waiting on it, and when it is done: read it first, and update it when
any of these changes.
