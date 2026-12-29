# Common: api-server

Format:
- A call without `Call:` is answered by the name of its case and its
  result; its route and its format are left free.
- [action] An action is any request but the opening of a page or of a
  static file.
- [compressed] An answer is gzip-compressed when the browser accepts it, but
  a short one or the page of a path that leads nowhere.
- [logged] An error that no case nor `Invalid:` answers is logged with its
  traceback, one of the work the server runs by itself included; a refusal
  or a page not found logs none.

Invalid:
1. [cross-site] When an action has no `Datastar-Request` header, or a body
   whose type is not `application/json`: 403.
2. [malformed] When an input is missing or not of its type, and the event
   has no outcome of `Invalid:` for it: refused, as the page shows an
   answer that did not come; or, when the request is also signed out,
   answered as /common/ui/general/signed-out.
