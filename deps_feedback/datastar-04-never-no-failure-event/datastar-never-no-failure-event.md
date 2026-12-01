# `retry: 'never'` gives no sign of a network failure

Datastar 1.0.5. Reported upstream as
https://github.com/starfederation/datastar/issues/1243.

## What happens

When `fetch` fails with a network error (connection refused or reset,
offline), an action with `retry: 'never'` rejects and dispatches only
the `started` and `finished` `datastar-fetch` events, the same as a
request that succeeded. With `retry: 'auto', retryMaxCount: 0`, which
does not retry either, the same failure also dispatches
`retries-failed`.

## Effect on the project

The generic error ("Something went wrong. Try again.") is shown from
the `error`, `retrying` and `retries-failed` events
(`backend/src/gilda/web/templates/layout.html`). Under
`retry: 'never'`, a network failure leaves it hidden: 13 end-to-end
tests that abort the request of a confirmation failed when the actions
were switched to it.
