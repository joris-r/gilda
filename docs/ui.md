# Gilda: ui

Part:
- /technical/page

## Page Not found

Route:
- Any path that leads nowhere, signed in or not.

View:
1. [header] Component Header, /core/ui/component-header, with `signed_out`
   from the value `true`.
2. [title] Title "Page not found".
3. [back] Link "Back to the home page".

Rules:
- [status] It answers 404.

Events:
- [back-click] On click on ./back:
  - goes to `/`
