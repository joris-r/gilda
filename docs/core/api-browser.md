# Core: api-browser

Part:
- /common/technical/browser

## Keep session

Trigger:
- [set] An answer that sets the `session` cookie, as
  /core/api-server/general/cookie-set.

Runs:
- /core/operations/keep-session

With:
- `id`: from the `id` of the session that the operation opened or changed
- `shared`: from the `shared` of that session

Answers:
- [kept] Nothing.

## Forget session

Trigger:
- [cleared] An answer that clears the `session` cookie, as
  /core/api-server/general/cookie-set.

Runs:
- /core/operations/forget-session

Answers:
- [forgotten] Nothing.

## Keep language

Trigger:
- [chosen] The answer to /core/api-server/choose-language, which sets the
  `language` cookie.

Runs:
- /core/operations/keep-language

With:
- `language`: from the `language` of the answer

Answers:
- [kept] Nothing.
