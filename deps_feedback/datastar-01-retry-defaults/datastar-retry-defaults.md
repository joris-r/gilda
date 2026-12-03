# No practical way to change the retry defaults of every action

Material for the maintainers of Datastar.

Datastar 1.0.5, with datastar-py 1.0.3.

## The need

The retry defaults of the backend actions (`retry: "auto"`,
`retryMaxCount: 10`, growing intervals up to 30 s) suit a long-lived
SSE stream that should reconnect.

Most of our actions instead get a single response of a few events that
then ends, as in the guide's examples: a form submit, a button, a
selector. For them, we want
one send per user action: after a failure, the page shows an error and
nothing is sent again until the user acts. A resend minutes later, after
the user has moved on, is worse than the error.

## What it takes today

The options can only be given action by action. So we write the option
on every action of our templates (46 today), and keep a lint script
that fails on any action without it, because a new action easily
misses it.

## The ask

One place to set the default fetch options of every action, for
instance an attribute on the script or the root element, or a call
before start:

```html
<script type="module" src="/datastar.js" data-retry="never"></script>
```

An action could still override it with its own options, e.g. a
long-lived `@get` stream that reconnects with `retry: "always"`.

Set on the script, the default also works per page, as each page loads
its own script. But the exception is still an action, not a page: even
a page with live collaboration usually holds a single long-lived
stream, opened at load, through which the server pushes every change.
That stream reconnects and resumes from `Last-Event-ID`. The page's
other actions send a change in a short request whose result comes back
through the stream, and must not be resent, as on any other page.
