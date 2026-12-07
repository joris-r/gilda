"""The application the end-to-end tests run: the system clock, shifted for each request by its
`X-Test-Clock-Shift` header, in seconds. Only this factory reads the header, so a test shifts only
its own browser's requests. A request's `X-Test-Hold-End` header, in seconds, holds back the last
part of its response (its closing chunk), as a slow proxy does. Passwords are hashed with
Argon2 at its minimal cost, as in the backend tests. The `session` cookie is not `Secure`, as WebKit
keeps no `Secure` cookie over plain HTTP."""

import asyncio
from contextvars import ContextVar
from datetime import datetime, timedelta

from argon2 import PasswordHasher
from litestar import Litestar
from litestar.types import Message, Receive, Scope, Send

from gilda.app import create_app as create_gilda_app
from gilda.clock import Clock
from gilda.core import services
from gilda.core.sessions import SESSION_COOKIE

SHIFT_HEADER = b"x-test-clock-shift"
HOLD_HEADER = b"x-test-hold-end"

_shift: ContextVar[timedelta] = ContextVar("clock_shift", default=timedelta(0))


class ShiftedClock(Clock):
    """The system clock, shifted by the header of the request being served."""

    def now(self) -> datetime:
        return super().now() + _shift.get()


def _seconds_of(scope: Scope, header: bytes) -> float:
    if scope["type"] not in ("http", "websocket"):
        return 0
    for name, value in scope["headers"]:
        if name.lower() == header:
            return float(value.decode())
    return 0


def _held(send: Send, seconds: float) -> Send:
    """`send`, delivering the whole body of the response at once, but its end `seconds` later: the
    response goes without `Content-Length`, chunked, and its last chunk is held back."""
    if not seconds:
        return send

    async def held(message: Message) -> None:
        if message["type"] == "http.response.start":
            headers = [h for h in message["headers"] if h[0].lower() != b"content-length"]
            message = {**message, "headers": headers}
        elif message["type"] == "http.response.body" and not message.get("more_body", False):
            await send({**message, "more_body": True})
            await asyncio.sleep(seconds)
            message = {**message, "body": b""}
        await send(message)

    return held


def _not_secure(send: Send) -> Send:
    """`send`, dropping `Secure` from the `session` cookie the response sets."""
    session = SESSION_COOKIE.encode() + b"="

    async def not_secure(message: Message) -> None:
        if message["type"] == "http.response.start":
            message = {
                **message,
                "headers": [
                    (name, _without_secure(value))
                    if name.lower() == b"set-cookie" and value.startswith(session)
                    else (name, value)
                    for name, value in message["headers"]
                ],
            }
        await send(message)

    return not_secure


def _without_secure(cookie: bytes) -> bytes:
    return b"; ".join(part for part in cookie.split(b"; ") if part.lower() != b"secure")


def create_app() -> Litestar:
    """The application, its clock shifted by each request's header, its password hashing cheap,
    its session cookie not `Secure`."""
    services._hasher = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    app = create_gilda_app(clock=ShiftedClock())
    handler = app.asgi_handler

    async def shifted(scope: Scope, receive: Receive, send: Send) -> None:
        token = _shift.set(timedelta(seconds=_seconds_of(scope, SHIFT_HEADER)))
        try:
            await handler(scope, receive, _not_secure(_held(send, _seconds_of(scope, HOLD_HEADER))))
        finally:
            _shift.reset(token)

    app.asgi_handler = shifted
    return app
