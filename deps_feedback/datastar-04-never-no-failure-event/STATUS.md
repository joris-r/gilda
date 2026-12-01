# Status

- **Upstream:** reported as
  https://github.com/starfederation/datastar/issues/1243, open.
- **In the project:** `retryMaxCount: 0` instead of `retry: 'never'`
  on every Datastar action (see `datastar-01-retry-defaults`). The
  end-to-end tests of the generic error after an aborted request, and
  `e2e/tests/errors-once.spec.ts`, fail on a switch made too early.
- **Backlog:** "Frontend: write `retry: 'never'` instead of
  `retryMaxCount: 0`…", in `docs_future/BACKLOG.md`.
- **Done when:** a Datastar release dispatches a failure event for a
  network error under `retry: 'never'`.
