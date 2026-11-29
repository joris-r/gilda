# Security

## Threats

### Public …

    password sign-in paused; its user signs in with a code. …
- [login-csrf] Another site signs a browser in as the attacker.
  - Mitigated: the actions refuse requests from other sites.
    - /ui/actions/cross-site

### Signed-in …

× - [csrf] Another site makes a signed-in user's browser run an action.
×   - Accepted: any action of the user, from a site of the same
×     registrable domain only: the `session` cookie is `SameSite=Lax`,
×     the framework's default.
- [csrf] Another site makes a signed-in user's browser run an action.
  - Mitigated: the actions refuse requests from other sites.
    - /ui/actions/cross-site
