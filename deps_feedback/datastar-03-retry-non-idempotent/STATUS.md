# Status

- **Upstream:** not reported yet.
- **In the project:** the workaround of `datastar-01-retry-defaults`
  (`retryMaxCount: 0` on every action, checked by `make lint`) also
  keeps the POST and PATCH actions from being resent.
- **Backlog:** none.
- **Done when:** Datastar stops resending `@post` and `@patch` after a
  network error by default. On its own, this does not remove the
  workaround: the `@get` actions are short-lived too, and still need
  `datastar-01-retry-defaults`.
