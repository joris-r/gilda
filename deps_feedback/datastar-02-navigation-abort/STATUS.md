# Status

- **Upstream:** not reported yet.
- **In the project:**
  - `backend/src/gilda/web/leaving.py`: the redirects and reloads of
    the actions, which leave the page once Datastar reports an action
    `finished` (or after 3 s), instead of `ServerSentEventGenerator.redirect()`;
  - `e2e/tests/redirect.firefox.spec.ts`, run on Firefox, with the
    `X-Test-Hold-End` header of `backend/tests/e2e_app.py` that delays
    the end of a response.
- **Backlog:** none.
- **Done when:** datastar-py's redirect waits for the end of its
  response, or Datastar stops reporting a fetch cut by a navigation as
  a failure. `leaving.py` can then go back to the library's redirect;
  the tests stay, as they check `/common/ui/general/failed`.
