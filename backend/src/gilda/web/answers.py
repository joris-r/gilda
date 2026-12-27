"""The answer of an action: its Datastar events, sent whole.

`datastar-py` streams them. Litestar cancels a stream whose client leaves, and gzip holds the
response's start back until the first chunk: the request's session was then neither committed nor
closed (see `deps_feedback/litestar-02-compression-cut-stream/`).
"""

from collections.abc import Iterable

from datastar_py.sse import SSE_HEADERS, DatastarEvent
from litestar import Response
from litestar.background_tasks import BackgroundTask
from litestar.datastructures import Cookie


class DatastarResponse(Response[bytes]):
    """Answers with 0..N Datastar events, in one body; without any, with 204. `background` runs
    once the answer is sent, and so the request's transaction committed."""

    def __init__(
        self,
        content: DatastarEvent | Iterable[DatastarEvent] | None,
        *,
        cookies: list[Cookie] | None = None,
        background: BackgroundTask | None = None,
    ) -> None:
        events = (content,) if isinstance(content, str) else tuple(content or ())
        super().__init__(
            "".join(events).encode(),
            status_code=200 if events else 204,
            headers=SSE_HEADERS if events else None,
            media_type="text/event-stream",
            cookies=cookies,
            background=background,
        )
