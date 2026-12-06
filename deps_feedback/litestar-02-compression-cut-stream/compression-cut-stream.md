# Compression: a streamed response cut before its first chunk leaks the request's database session

Material for the maintainers of Litestar and Advanced Alchemy.

## Versions

- Python 3.13.12
- litestar 2.25.0, uvicorn 0.54.0
- advanced-alchemy 1.12.0, sqlalchemy 2.1.6, asyncpg 0.32.0, over
  PostgreSQL

## What happens

- `ASGIStreamingResponse.send_body` (`litestar/response/streaming.py`)
  streams the body from a task of an anyio task group, and cancels
  that task group as soon as `receive()` returns `http.disconnect`.
- `Response.__call__` sends `http.response.start` before
  `send_body`, outside that task group. But the compression middleware
  (`litestar/middleware/compression/middleware.py`) holds the start
  back and sends it only with the first body message, to set
  `Content-Encoding`. Behind compression, the start is therefore sent
  from the streaming task, the one cancelled on disconnect.
- Advanced Alchemy's `before_send_handler` (`autocommit` or default)
  commits or rolls back, and closes, the request's session only when
  `http.response.start` (or a disconnect or websocket close event) goes
  through `send`.
- A client that leaves before the first chunk is streamed: the task is
  cancelled, the start is never sent, the session is never closed. Its
  connection stays checked out until the garbage collector finds it:
  SQLAlchemy then warns `The garbage collector is trying to clean up
  non-checked-in connection` and terminates the connection.
- A cancellation that lands while the start goes through `send` cuts
  the commit or the close (the handler catches `Exception`, not the
  cancellation), with the same result; it also cuts the session
  middleware's write of the session (`store_in_message`).
- The compression facade is never closed either. When it is collected
  after its buffer, Python reports `Exception ignored in: <gzip ...>`,
  `ValueError: I/O operation on closed file`.

Without compression, the start is sent before the task group and the
session is always closed.

In a browser, this happens whenever a page leaves while one of its
requests is in flight: Datastar, for instance, aborts its fetches when
the page navigates.

## Minimal reproduction

It runs with `litestar`, `advanced-alchemy` and `asyncpg` installed,
and `DATABASE_URL` naming a PostgreSQL database
(`postgresql+asyncpg://...`). It calls the application directly, as a
server does, for a client that leaves once its request is read.

```python
import asyncio
import gc
import os

from advanced_alchemy.extensions.litestar import SQLAlchemyAsyncConfig, SQLAlchemyPlugin
from litestar import Litestar, post
from litestar.config.compression import CompressionConfig
from litestar.response import Stream
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

config = SQLAlchemyAsyncConfig(
    connection_string=os.environ["DATABASE_URL"], before_send_handler="autocommit"
)


@post("/action", status_code=200)
async def action(db_session: AsyncSession) -> Stream:
    await db_session.execute(text("select 1"))
    return Stream(["event: x\ndata: " + "a" * 2000 + "\n\n"], media_type="text/event-stream")


async def call(app: Litestar, gzip: bool) -> list[str]:
    """One request whose client is gone once its body is read."""
    messages = [{"type": "http.request", "body": b"", "more_body": False}]

    async def receive():
        return messages.pop() if messages else {"type": "http.disconnect"}

    sent: list[str] = []

    async def send(message):
        sent.append(message["type"])

    headers = [(b"host", b"test")] + ([(b"accept-encoding", b"gzip")] if gzip else [])
    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST",
        "scheme": "http", "path": "/action", "raw_path": b"/action", "query_string": b"",
        "root_path": "", "headers": headers, "client": ("127.0.0.1", 1),
        "server": ("test", 80), "state": {},
    }
    await app(scope, receive, send)
    return sent


async def main() -> None:
    app = Litestar(
        [action],
        plugins=[SQLAlchemyPlugin(config=config)],
        compression_config=CompressionConfig(backend="gzip"),
    )
    async with app.lifespan():
        for gzip in (False, True):
            sent = await call(app, gzip)
            pool = config.get_engine().pool
            print(f"gzip={gzip}: sent {sent}, checked out {pool.checkedout()}")
            gc.collect()


asyncio.run(main())
```

Output (warnings shortened):

```
gzip=False: sent ['http.response.start'], checked out 0
gzip=True: sent [], checked out 1
SAWarning: The garbage collector is trying to clean up non-checked-in connection <AdaptedConnection <asyncpg.connection.Connection object at 0x...>>, which will be terminated. ...
Exception ignored in: <gzip on 0x...>
ValueError: I/O operation on closed file.
```

## What we do

A middleware of our own, inside the session middleware:

- once the application is done with a request, it calls the plugin's
  `before_send_handler` with an `http.disconnect` message, which closes
  a session still open, rolling it back, and does nothing otherwise;
- it sends `http.response.start` inside an anyio `CancelScope(shield=True)`,
  so that the commit, the close and the session middleware's write are
  never cut halfway.

The compression facade's error stays: it only shows when the garbage
collector frees it.

## What upstream could do

- **Litestar:** in the compression middleware, close the facade when
  the response is cut; and either send the held start when the stream
  is cancelled, or not cancel a stream before its first chunk.
- **Advanced Alchemy:** close the request's session however the
  request ends, e.g. from a middleware or a `finally` around the
  application, not only on a message sent; and shield the commit and
  the close from cancellation.
