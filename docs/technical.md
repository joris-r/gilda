# Gilda: technical

Stack:
- Backend: Python 3.13, managed with uv; Litestar, with Advanced
  Alchemy repositories for data access.
- Database: PostgreSQL, through SQLAlchemy async with asyncpg; schema
  changes through Advanced Alchemy's Alembic migrations.
- Web interface: rendered by Litestar with Jinja, made interactive with
  Datastar through `datastar-py`. The Datastar script is a static file
  of the repository; no npm and no build step.
- Tests: pytest for the backend, Playwright for the end-to-end tests.

Conventions:
- `backend/`: the web interface.
- `e2e/`: the end-to-end tests.
- Backend layout, under `backend/src/gilda/`:
  - One folder per domain (e.g. `core/`), each with its own files,
    present only when needed:
    - `pages.py`: the Litestar handlers of the screens.
    - `templates/`: the Jinja templates of the screens.
    - `models.py`: the SQLAlchemy models.
    - `repositories.py`: the Advanced Alchemy repositories.
    - `schemas.py`: the request and response types.
    - `services.py`: the logic between handlers and repositories.
  - `home/`: serves My associations, gathering what each domain shows
    of an association there.
  - `db.py`: the database configuration.
  - `web/`: what the screens share: the page layout, the translations,
    the language selection and the static files.
  - `app.py`: only assembles the application from the domains and the
    configuration.
  - Tests in `backend/tests/`, one folder per domain.

Test levels:
- Backend: pytest, through Litestar's test client, against a real
  PostgreSQL. It observes what the server decides: the status, the
  HTML and SSE responses (content, what each role sees, messages), the
  database, the sent emails as the application builds them. It cannot
  observe what happens in the browser.
- End-to-end: Playwright against the running backend and database,
  one test per scenario of `scenarios.md`, plus the behaviors only a
  browser shows (e.g. Escape closing a dialog, focus, navigation, a
  Datastar patch applied to the page). It checks text and behavior,
  never screenshots or appearance, and does not repeat what a backend
  test establishes.

Messages:
- Not specified: the operations state no message of their refusals;
  the screens show them as `ui.md` says.

## Backend

Statements:
- Configuration from environment variables; the database from
  `DATABASE_URL`, the superuser from `SUPERUSER_EMAIL`; sign-up is
  open unless `INVITATION_ONLY` is `true`.
- The backend's code reads the current time only from one clock, given
  to the application when it is built; its dependencies keep their own,
  and so does the expiry of the stored sessions.
- Setting a preference is a single PostgreSQL
  `INSERT … ON CONFLICT (user_id, slot_id) DO UPDATE`; the last write
  wins.

## Web interface

Statements:
- The interface needs JavaScript: without it, no action runs.
- The interface needs a browser of at least Chrome or Edge 135,
  Firefox 147 or Safari 26.2 (the invoker commands `command` and
  `commandfor` open and close the dialogs; CSS anchor positioning
  places the user menu). An older browser opens no dialog; the
  interface offers no fallback.
- A form's own markup keeps the browser from sending it natively; a
  script alone does not.
- Each URL answers a full page. Each action answers a short-lived SSE
  response that patches the page or leads to another URL, sent whole,
  not streamed; no connection stays open. The URLs of the actions are
  left to the implementation.
- A page leaves for another URL once the response that leads it there
  has ended, or after 3 s.
- A read-only URL may answer a bare HTML fragment with plain status
  codes, where a refresh must fail silently.
- Once Datastar has started, the layout sets `data-ready` on the body,
  by a `data-init`.
- The interface's language comes from the `language` cookie, set by
  the language selector, then from the `Accept-Language` header.
- Translations live in one file per language; English is the
  reference, every key has a French translation.
- The header logo is `web/static/logo.svg`, shown as an image; in
  dark mode, its ring takes the dark text colour and its dot the dark
  accent colour.
- The browser tab's icon is `web/static/favicon.svg`, as
  `_design/favicon.svg` draws it, in both modes.

## Identifiers and security

Statements:
- Every entity is identified by a UUIDv7.
- [!token] Every token and session id is at least 128 bits drawn from a
  cryptographically secure generator.
- Every sign-in code is 6 digits drawn from a cryptographically secure
  generator.
- [!hashed] Passwords are stored hashed with Argon2, never in clear. The
  server hashes and checks them off its request loop.
- [!common-passwords] The common passwords are the entries of at least 8
  characters of SecLists'
  `Passwords/Common-Credentials/100k-most-used-passwords-NCSC.txt`
  (https://github.com/danielmiessler/SecLists, MIT licence, commit
  `1a7bb9127eca9e6ff2fc0301c597fe6e16a0cb56`), shipped with the backend.
  The list was first published by the UK National Cyber Security Centre
  in 2019, from the breached passwords of Have I Been Pwned.
- [!escape] Templates escape every value they show; only authored
  translations may be marked safe.
- [!js-literal] A template value inside the expression of a Datastar
  attribute goes through the `js` filter, which writes it as a
  JavaScript literal, and is then escaped as any other value.
- Sessions are server-side, stored in PostgreSQL; the browser keeps
  only a session identifier, in an `HttpOnly`, `Secure` and
  `SameSite=Lax` cookie.
  - A response stores its session, and sets the cookie, only when its
    request changed the session.
  - [!cookie] The `session` cookie of a session that is not shared lasts
    a year, and that of a shared one until the browser closes; a stored
    session expires once unused for 14 days.
  - The 6 hours of a shared session follow the application's clock.
- An action refuses a request without Datastar's `Datastar-Request`
  header, or with a body that is not of type `application/json`.

## Email

Statements:
- Production: handed to the server's local `sendmail` binary.
- Development and tests: Mailpit, run alongside PostgreSQL in
  `compose.yaml`, on non-default ports; end-to-end tests query it over
  HTTP to read the sent email.
- Backend tests: each worker records in memory the emails its
  application sends, in place of sending them, and the tests read them
  there. Only the tests of a failed send, and one test per kind of
  email, which reads it from Mailpit, send through SMTP.
- The two are selected by whether `SMTP_HOST` is set: set, SMTP;
  unset, `sendmail`.
- Email texts live in the backend, next to the code that sends them,
  in English and French.

## Deployment and local development

Statements:
- Deployment: one hosted site, served by Litestar. The served app
  applies the pending migrations at startup, before it serves, and does
  not start if one fails; the app the tests build does not migrate.
- The served app runs the core operation Purge itself, with no scheduled
  task on the server; the app the tests build does not run it unasked.
  A purge that fails is logged and stops neither the application nor
  the next purges.
- Responses are gzip-compressed when the browser accepts it.
- The application logs the traceback of each 500 it answers. A refusal
  or a Not found that its own code raises logs none, but a sign-in code
  that cannot be sent.
- [!query-values] A logged database error leaves out the list of its
  query's parameters.
- Local development: `compose.yaml` runs Mailpit and two PostgreSQL
  servers: the development one, whose data lives in a named volume, and
  the tests' one, whose data lives in memory.

## Test and quality policy

Statements:
- Backend and end-to-end tests never touch the development database.
- Tests wait on a condition, never for a fixed time, except to check
  that nothing happens where nothing shows that it will not.
- Every run of each suite (pytest, Playwright) reports its total
  duration and its ten slowest tests.
- Backend and end-to-end tests hash passwords with Argon2 at its
  minimal cost parameters.
- All tests and quality checks pass before every hand-over.

## Backend tests

Statements:
- Through Litestar's test client, against a real PostgreSQL given by
  `DATABASE_URL`; never SQLite or a mocked database.
- Tests run in parallel with pytest-xdist, one worker per CPU; each
  test sees only the data it creates.
- Each run starts from an empty test database.
- A test fails after 60 s (pytest-timeout), naming itself, rather than
  holding up the run.
- Each worker builds the application once; every test client of the
  worker, one per browser, runs on it. The application's logged
  tracebacks show under the test that ran, logged by its own exception
  logging, of which the tests change only where it writes; at the end
  of the run the application cancels any request a failed test left
  pending.
- The whole suite runs in at most 3 min on 8 cores, and a run
  reports no warning.
- The page readers of the tests read a page as the browser shows it:
  through an HTML parser, only its visible elements, their text
  unescaped; an SSE patch as the HTML its `data: elements` lines
  rebuild. They find a dialog by its name, never by its position on
  the page.
- Each statement of `All operations:` of an `operations.md` is checked
  by one test over a table of the actions of the screens; a route of
  the application that is neither in the table nor a page fails it.
- A test moves time only through the application's clock, never
  through the system's time or by rewriting a stored time or date.
- Mailpit keeps every email it catches; each backend run empties it
  before its tests start.

## End-to-end tests

Statements:
- An action waits at most 5 s for its element. After each load of a
  page (goto, reload, a link followed, an action leading to another
  URL), a test waits for the page's `data-ready` before acting on it.
- Each run starts its own server; it fails if its port is already
  taken.
- The server of the end-to-end tests reads the time from the system
  clock, shifted by a header that only it reads; a test shifts only its
  own browser's requests.
- That server can also delay the end of a response, as a slow proxy
  does: a request's header gives the delay in seconds, and only that
  server reads it.
- That server's session cookie is not `Secure`.
- The end-to-end tests run on Chromium; a test of a behavior only
  Firefox shows runs on Firefox instead.
- A target of its own runs the whole suite on Firefox and WebKit,
  before each release rather than before every hand-over. WebKit runs
  in the official Playwright image, as a `compose.yaml` service of its
  own profile, pinned to the tests' Playwright version; the target
  fails, saying so, when the two versions differ.

## Quality

Statements:
- ruff (lint and format) and mypy in strict mode for the backend; a
  check that every Datastar action in the templates sets
  `retryMaxCount: 0`; a check that every template value inside the
  expression of a Datastar attribute goes through `js`; a check that
  every form in the templates has `action="javascript:void(0)"` and no
  `formaction` overrides it.
- Prettier, ESLint and tsc for the end-to-end tests.
