# A response cut by a navigation is reported as a failed action

Material for the maintainers of Datastar.

## Versions

- Datastar 1.0.4, with datastar-py 1.0.3
- Datastar 1.0.5, the bundle the application ships: not run again; its
  source still has no handling of the page's unload or navigation
- Reproduced in Firefox 157 (Playwright build); not in Chromium

## What happens

An action's SSE response carries a script that leaves the page, as
`ServerSentEventGenerator.redirect()` sends
(`setTimeout(() => window.location = '…')`), or
`window.location.reload()`. The script runs as soon as its event is
read, while the response may still be open: a proxy can deliver the
events before the end of the stream (measured on a host: 55 ms after
an idle period, under 1 ms otherwise).

Firefox cuts the open fetch as soon as the navigation starts. The read
loop throws, the action's own abort signal is not aborted, so Datastar
takes it as a failed try: with `retryMaxCount: 0` it dispatches
`retries-failed` at once (with the defaults, `retrying`). A page that
shows an error on these events shows it until the next page arrives,
although the action succeeded. Chromium keeps the fetch until the new
page commits, so nothing shows there.

## Reproduction

A page with Datastar, a button running `@post('/x', {retryMaxCount: 0})`
and a listener logging `datastar-fetch` events; `/x` writes the
redirect event, then holds the stream open 3 s before closing it; the
target page answers after 2 s. In Firefox the log shows `started`,
`datastar-patch-elements`, `retries-failed`, `finished`, then the
navigation.

## Suggestion

Either have the redirect that datastar-py sends wait for the end of
its response (the workaround below), or treat a fetch cut by the
page's unload or navigation as a cancellation, not a failure.
