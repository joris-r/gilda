from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from advanced_alchemy.extensions.litestar.session import (
    SESSION_ID_MAX_LENGTH,
    SQLAlchemyAsyncSessionBackend,
)
from litestar import Request
from litestar.connection import ASGIConnection
from litestar.datastructures import Cookie, MutableScopeHeaders
from litestar.stores.base import Store
from litestar.types import Empty, Message, ScopeSession
from litestar.utils.dataclass import extract_dataclass_items
from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from gilda.clock import clock_of
from gilda.core.models import (
    CREATED_AT_KEY,
    SESSION_USER_KEY,
    SHARED_KEY,
    SHARED_LIFETIME,
    User,
)
from gilda.core.services import AccountService
from gilda.web.rendering import CODE_GRANT_KEY, OFFER_PASSWORD_KEY

_NEW_SESSION_ID = "new_session_id"
_LOADED_SESSION = "loaded_session"
_COOKIE_MAX_AGE = 365 * 24 * 60 * 60
CODE_GRANT = timedelta(minutes=15)
"""How long a session opened by a sign-in by code may set a password without proof."""
SESSION_COOKIE = "session"
"""The name of the cookie that holds the session ID."""
VIEWER_HEADER = "Gilda-Viewer"
"""The header by which an action gives the id of the user its page was loaded for, as `page.js`
sends it; absent from a page loaded signed out."""


def set_session_with_new_id(request: Request[Any, Any, Any], data: dict[str, Any]) -> None:
    """Sets the session, stored under a new ID once the response is sent."""
    request.set_session(data)
    request.state[_NEW_SESSION_ID] = True


class SessionBackend(SQLAlchemyAsyncSessionBackend):
    """Stores a session only when its request changed it, and never stores again one deleted
    while the request ran; Litestar would save back the copy each request loaded, by an upsert.
    It also replaces the session ID on sign-in, which Litestar keeps from the incoming cookie."""

    async def load_from_connection(
        self, connection: ASGIConnection[Any, Any, Any, Any]
    ) -> dict[str, Any]:
        data = await super().load_from_connection(connection)
        if data and _shared_expired(data, clock_of(connection).now()):
            store = self.config.get_store_from_app(connection.scope["app"])
            await self.delete(connection.cookies[self.config.key], store=store)
            data = {}
        serialized = self.serialize_data(data, connection.scope) if data else None
        connection.state[_LOADED_SESSION] = serialized
        return data

    async def get(self, /, session_id: str, store: Store) -> bytes | None:
        """The data of a stored session that has not expired, its expiry renewed; None
        otherwise, an expired session being deleted.

        It renews in one statement: Advanced Alchemy's loads the session and then updates it,
        which fails if another request deletes it in between (a sign-out).
        """
        session_id = session_id[:SESSION_ID_MAX_LENGTH]
        now = datetime.now(UTC)
        stored = self.model.session_id == session_id
        renew = (
            update(self.model)
            .where(stored, self.model.expires_at >= now)
            .values(expires_at=now + timedelta(seconds=self.config.max_age))
            .returning(self.model.data)
        )
        async with self.alchemy.get_session() as db_session:
            data: bytes | None = (await db_session.execute(renew)).scalar_one_or_none()
            if data is None:
                await db_session.execute(
                    delete(self.model).where(stored, self.model.expires_at < now)
                )
            await db_session.commit()
        return data

    async def store_in_message(
        self,
        scope_session: ScopeSession,
        message: Message,
        connection: ASGIConnection[Any, Any, Any, Any],
    ) -> None:
        store = self.config.get_store_from_app(connection.scope["app"])
        headers = MutableScopeHeaders.from_message(message)
        cookie_id = connection.cookies.get(self.config.key)
        loaded = connection.state.get(_LOADED_SESSION)

        if scope_session is Empty:
            if cookie_id:
                await self.delete(cookie_id, store=store)
                headers.add("Set-Cookie", self._cookie("null", max_age=0))
            return
        new_id = connection.state.get(_NEW_SESSION_ID) is True
        data = self.serialize_data(scope_session, connection.scope)
        if new_id and cookie_id:
            await self.delete(cookie_id, store=store)
        if not new_id and data == (loaded or self.serialize_data({})):
            return
        shared = isinstance(scope_session, dict) and scope_session.get(SHARED_KEY) is True
        max_age = None if shared else _COOKIE_MAX_AGE
        if not new_id and loaded is not None and cookie_id:
            if await self._update(cookie_id, data):
                headers.add("Set-Cookie", self._cookie(cookie_id, max_age))
            return
        session_id = self.generate_session_id()
        await self.set(session_id, data, store=store)
        headers.add("Set-Cookie", self._cookie(session_id, max_age))

    async def _update(self, session_id: str, data: bytes) -> bool:
        """Replaces the data of a stored session; whether it was still stored.

        Its expiry is on the system time, as Advanced Alchemy's checks of it are.
        """
        expires_at = datetime.now(UTC) + timedelta(seconds=self.config.max_age)
        statement = (
            update(self.model)
            .where(self.model.session_id == session_id[:SESSION_ID_MAX_LENGTH])
            .values(data=data, expires_at=expires_at)
            .returning(self.model.session_id)
        )
        async with self.alchemy.get_session() as db_session:
            updated = (await db_session.execute(statement)).scalar_one_or_none()
            await db_session.commit()
        return updated is not None

    def _cookie(self, value: str, max_age: int | None = _COOKIE_MAX_AGE) -> str:
        """The `session` cookie holding `value`; without `max_age`, it lasts until the browser
        closes."""
        params = dict(
            extract_dataclass_items(self.config, exclude_none=True, include=Cookie.__dict__.keys())
        )
        params["max_age"] = max_age
        return Cookie(value=value, key=self.config.key, **params).to_header(header="")


def current_session_id(request: Request[Any, Any, Any]) -> str:
    """The ID of the session the request came with, as stored; empty without one."""
    cookie_id = request.cookies.get(SESSION_COOKIE, "")
    return cookie_id[:SESSION_ID_MAX_LENGTH]


def _shared_expired(data: dict[str, Any], now: datetime) -> bool:
    """Whether the session holding `data` is shared and was opened 6 hours or more before
    `now`."""
    if data.get(SHARED_KEY) is not True:
        return False
    created_at = datetime.fromisoformat(str(data.get(CREATED_AT_KEY)))
    return now >= created_at + SHARED_LIFETIME


def sign_in_as(
    request: Request[Any, Any, Any],
    user: User,
    shared: bool,
    offer_password: str | None = None,
    by_code: bool = False,
) -> None:
    """Signs `user` in, under a new session ID (R16), opened now and shared as `shared` says;
    with `offer_password`, "set" or "change", the next page offers the password dialog; `by_code`,
    the session is granted for a while."""
    now = clock_of(request).now()
    session: dict[str, Any] = {
        SESSION_USER_KEY: str(user.id),
        SHARED_KEY: shared,
        CREATED_AT_KEY: now.isoformat(),
    }
    if by_code:
        session[CODE_GRANT_KEY] = (now + CODE_GRANT).isoformat()
    if offer_password is not None:
        session[OFFER_PASSWORD_KEY] = offer_password
    set_session_with_new_id(request, session)


async def find_current_user(
    request: Request[Any, Any, Any], db_session: AsyncSession
) -> User | None:
    """The user signed in, or None; None too for an action of a page loaded for another user."""
    user_id = (request.session or {}).get(SESSION_USER_KEY)
    if not user_id or request.headers.get(VIEWER_HEADER, user_id) != user_id:
        return None
    return await AccountService(db_session, clock_of(request)).get_active(UUID(user_id))
