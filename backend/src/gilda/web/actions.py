"""What tells an action sent by a page of the application from one another site sends."""

from typing import Any

from litestar.connection import ASGIConnection
from litestar.exceptions import PermissionDeniedException
from litestar.handlers.base import BaseRouteHandler

READ_ACTION: dict[str, Any] = {"action": True}
"""The `opt` of a GET route that is an action of a page, not a page."""


def _media_type(value: str) -> str:
    return value.split(";", 1)[0].strip().lower()


def _has_body(connection: ASGIConnection[Any, Any, Any, Any]) -> bool:
    headers = connection.headers
    return headers.get("content-length", "0") != "0" or "transfer-encoding" in headers


def sent_by_a_page(
    connection: ASGIConnection[Any, Any, Any, Any], handler: BaseRouteHandler
) -> None:
    """Refuses an action without Datastar's `Datastar-Request` header, which another site can send
    only after a preflight that nothing answers, or whose body is not JSON."""
    method = connection.scope.get("method", "")
    if method != "POST" and not handler.opt.get("action"):
        return
    if "datastar-request" not in connection.headers:
        raise PermissionDeniedException()
    if _has_body(connection) and (
        _media_type(connection.headers.get("content-type", "")) != "application/json"
    ):
        raise PermissionDeniedException()
