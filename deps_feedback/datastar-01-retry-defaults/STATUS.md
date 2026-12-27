# Status

- **Upstream:** not reported yet. Datastar 1.0.5 stopped retrying under
  `retry: 'never'` after a network error (#1234), but then dispatches no
  failure event, so it cannot replace `retryMaxCount: 0` yet (see
  `datastar-04-never-no-failure-event`).
- **In the project:**
  - `retryMaxCount: 0` on every Datastar action of the templates, each
    with a "No retry" comment;
  - `backend/scripts/check_datastar_once.py`, run by `make lint`, which
    fails on an action without it;
  - `e2e/tests/errors-once.spec.ts`, and the helpers of
    `e2e/tests/helpers.ts` that wait for an action's end.
- **Related:** `datastar-03-retry-non-idempotent`, which the same
  workaround covers; `datastar-04-never-no-failure-event`, which keeps
  `retryMaxCount: 0` over `retry: 'never'`.
- **Backlog:** none.
- **Done when:** Datastar lets an application set the retry options
  once for every action. The per-action option and its lint check can
  then go; the tests stay, as they check `/common/ui/general/once`.
