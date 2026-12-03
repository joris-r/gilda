# Resending non-idempotent requests by default is a footgun

Material for the maintainers of Datastar.

Datastar 1.0.5, with datastar-py 1.0.3.

## What happens

Under the default `retry: "auto"`, when `fetch` fails with a network
error (connection reset, closed without a response, offline), the
action is sent again, up to 10 times over about three minutes. This
holds for `@post` and `@patch` just as for `@get`.

But a network error does not mean the server did nothing: the
connection can drop after the server applied the request and before
the response arrived. Resending a non-idempotent request then applies
it twice. HTTP clients and proxies avoid that for this reason: they
retry only idempotent methods unless told otherwise (RFC 9110, 9.2.2).

## Effects

- **An operation is applied twice:** an item added twice, or a create
  that comes back as "already taken".
- **A cancelled action goes through later.** A user confirms a dialog,
  gets a network error, and cancels. A minute later the resend reaches
  the server and does what the user cancelled.
- **An old choice overwrites a newer one.** A selector changed twice:
  the first save fails and is resent after the second, so the first
  choice wins.

The developer does not see it coming: nothing in the action says it
may be sent again, and it shows only on a flaky network.

Only a network error starts a resend: a response that ends normally,
whatever its status, is not retried under `retry: "auto"`. So the
server cannot prevent a resend by closing its responses differently.
To make a resend harmless, an application has to deduplicate the
requests itself, for instance with an idempotency key created once per
user action and checked by the server. That is a table of keys and a
key on every action, for a risk the application did not choose.

## Reproduction

Save the script next to `datastar.js`, run `python3 repro.py
datastar.js`, open http://127.0.0.1:8000/ and click the button once.
The server reads each POST, then closes the connection without
answering. It receives the POST four times in the next 9 s, and more
after.

```python
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = b"""<!doctype html>
<script type="module" src="/datastar.js"></script>
<button data-on:click="@post('/act')">post</button>
"""
DATASTAR = Path(sys.argv[1]).read_bytes()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body, kind = (DATASTAR, "text/javascript") if self.path == "/datastar.js" else (PAGE, "text/html")
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        print("POST", self.path, flush=True)
        self.close_connection = True

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
```

## The ask

Under `retry: "auto"`, do not resend `@post` and `@patch` after a
network error; resend them only when the action asks for it, e.g. with
`retry: "always"`. Reconnecting a `@get` stream stays as it is.
