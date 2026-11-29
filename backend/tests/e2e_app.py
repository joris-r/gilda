"""The application the end-to-end tests run: the system clock, shifted for each request by its
`X-Test-Clock-Shift` header, in seconds. Only this factory reads the header, so a test shifts only
its own browser's requests."""

from contextvars import ContextVar
from datetime import datetime, timedelta

from litestar import Litestar
from litestar.types import Receive, Scope, Send

from gilda.app import create_app as create_gilda_app
from gilda.clock import Clock

SHIFT_HEADER = b"x-test-clock-shift"

_shift: ContextVar[timedelta] = ContextVar("clock_shift", default=timedelta(0))


class ShiftedClock(Clock):
    """The system clock, shifted by the header of the request being served."""

    def now(self) -> datetime:
        return super().now() + _shift.get()


def _shift_of(scope: Scope) -> timedelta:
    if scope["type"] not in ("http", "websocket"):
        return timedelta(0)
    for name, value in scope["headers"]:
        if name.lower() == SHIFT_HEADER:
            return timedelta(seconds=float(value.decode()))
    return timedelta(0)


def create_app() -> Litestar:
    """The application, its clock shifted by each request's header."""
    app = create_gilda_app(clock=ShiftedClock())
    handler = app.asgi_handler

    async def shifted(scope: Scope, receive: Receive, send: Send) -> None:
        token = _shift.set(_shift_of(scope))
        try:
            await handler(scope, receive, send)
        finally:
            _shift.reset(token)

    app.asgi_handler = shifted
    return app
