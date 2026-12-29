# Common: technical

Stack:
- Tests: pytest for the backend, Playwright for the end-to-end tests.
- Deployment: one hosted site.

Architecture:
- The server renders full pages; the page then runs actions on it over
  HTTP, each answered by one short-lived response that patches the page
  or leads to another URL. No connection stays open.
- The repository holds `backend/`, the server and its pages, and `e2e/`,
  the end-to-end tests.

Channels:
- [!page-server] Page to Server, over HTTP, through the Browser of the
  page, which adds its cookies to each request: a request or its answer may
  be lost, two may arrive in another order, and none is sent again. The
  answer to a change, or to one already made or refused as out of date, also
  brings the refresh that follows it.
- [!server-page] Server to Page, as the page loads: the answers to the
  calls of the `arrival` of the page come with it.
- [!server-browser] Server to Browser, by the cookies of an answer, a page
  included: lost with the answer.

Test levels:
- Backend: pytest, through Litestar's test client, against a real
  PostgreSQL; it observes what the server decides: the status, the HTML
  and SSE responses, the database, the emails sent, and cannot observe
  what happens in the browser.
- End-to-end: Playwright on Chromium, against the running server and
  database; it observes the scenarios and what only a browser shows,
  e.g. the focus or a patch applied to the page, and cannot observe the
  appearance.

Test budget:
- Backend: at most 3 min on 8 cores.
- End-to-end: at most 3 min 30 s on 8 cores.

Test rules:
- Tests never touch the development database, nor use SQLite or a mocked
  database.
- Tests wait on a condition, never for a fixed time, except to check
  that nothing happens where nothing shows that it will not.
- A backend test moves time only through the application's clock, never
  through the system's time or by rewriting a stored time or date.
- A backend run reports no warning.
- What holds for every action, e.g. refusing a signed-out user, is
  checked by one test over a table of all the actions; a route that is
  neither in the table nor a page fails it.
- A behavior only Firefox shows is tested on Firefox.
- An end-to-end test does not repeat what a backend test establishes.

Checks:
- Full: `make check`, running ruff, mypy, the checks of the templates,
  the linters of the end-to-end tests, and both suites.
- Impacted: `PYTEST_ADDOPTS="<files>" make test-backend`, running the
  backend tests it is given; `make test-e2e E2E_ARGS="<files>"` does so
  for the end-to-end tests.
- Release: `make test-e2e-browsers`, running the end-to-end suite on
  Firefox and WebKit.

## Server

What the software stores.

Instances:
- one

Stack:
- Python 3.13, managed with uv; Litestar, with Advanced Alchemy
  repositories and SQLAlchemy async with asyncpg.
- PostgreSQL; schema changes through Advanced Alchemy's Alembic
  migrations.
- Pages rendered with Jinja, made interactive through `datastar-py`.
- Configuration from environment variables: `DATABASE_URL`,
  `SUPERUSER_EMAIL`, `INVITATION_ONLY`, on when it is `true`,
  `FRONTEND_URL`, the address of the site in the emails, and `SMTP_FROM`,
  their sender.
- Emails go through the server's local `sendmail`, or through SMTP when
  `SMTP_HOST` is set, on `SMTP_PORT`, 25 by default, as it is in
  development and tests, with Mailpit.
- At startup, it applies the pending migrations before it serves, and
  does not start if one fails. It runs its scheduled work itself, with no
  scheduled task on the machine.

Conventions:
- Under `backend/src/gilda/`, one folder per domain, each with its
  handlers, templates, database models, repositories and services in
  files of their own; `web/` holds what the screens share, and `app.py`
  only assembles the application. The tests, in `backend/tests/`, have
  one folder per domain.
- Every entity is identified by a UUIDv7.
- The code reads the time only from one clock, given to the application
  when it is built. Its dependencies keep their own, and so do the 14
  days of an unused session.
- [!token] Every token and session id is at least 128 bits drawn from a
  cryptographically secure generator, and every sign-in code is drawn
  from one.
- [!hashed] Passwords are stored hashed with Argon2, never in clear, and
  hashed and checked off the request loop; one of more than 128 characters
  is never hashed.
- [!common-passwords] The common passwords are the entries of at least 8
  characters of SecLists'
  `Passwords/Common-Credentials/100k-most-used-passwords-NCSC.txt`
  (https://github.com/danielmiessler/SecLists, MIT licence, commit
  `1a7bb9127eca9e6ff2fc0301c597fe6e16a0cb56`), shipped with the backend.
- [!escape] Templates escape every value they show; only authored
  translations may be marked safe.
- [!js-literal] A template value inside the expression of a Datastar
  attribute goes through the `js` filter, which writes it as a
  JavaScript literal, and is then escaped as any other value.
- [!query-values] A logged database error leaves out the list of its
  query's parameters.
- Translations live in one file per language; English is the reference,
  and every key has a French translation.

## Browser

What a browser keeps from one page to the next: its cookies.

Instances:
- one per browser

## Page

What a screen shows and what is typed in it.

Instances:
- one per page open

Stack:
- HTML and CSS, made interactive with Datastar, a static file of the
  repository: no npm and no build step.
- At least Chrome or Edge 135, Firefox 147 or Safari 26.2, without
  fallback for an older browser. It needs JavaScript.

Conventions:
- A form's own markup keeps the browser from sending it natively; a
  script alone does not.
