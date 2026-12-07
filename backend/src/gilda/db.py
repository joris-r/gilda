import asyncio
import os
from collections.abc import Callable

from advanced_alchemy.alembic.commands import AlembicCommands
from advanced_alchemy.extensions.litestar import (
    AlembicAsyncConfig,
    EngineConfig,
    SQLAlchemyAsyncConfig,
    SQLAlchemyPlugin,
)
from anyio import CancelScope
from litestar.enums import ScopeType
from litestar.types import ASGIApp, Message, Receive, Scope, Send
from litestar.utils import ensure_async_callable

CONNECT_TIMEOUT_SECONDS = 2


def create_database_config() -> SQLAlchemyAsyncConfig:
    return SQLAlchemyAsyncConfig(
        connection_string=os.environ["DATABASE_URL"],
        engine_config=EngineConfig(
            connect_args={"timeout": CONNECT_TIMEOUT_SECONDS}, hide_parameters=True
        ),
        alembic_config=AlembicAsyncConfig(script_location="migrations"),
        before_send_handler="autocommit",
    )


def create_database_plugin(config: SQLAlchemyAsyncConfig) -> SQLAlchemyPlugin:
    return SQLAlchemyPlugin(config=config)


def release_on_cut_response(config: SQLAlchemyAsyncConfig) -> Callable[[ASGIApp], ASGIApp]:
    """A middleware that returns its connection to the pool when a response is cut.

    Behind gzip compression, a streamed response (every Datastar answer) sends its start only with
    its first chunk, from the task Litestar cancels when the client disconnects. The plugin commits
    or rolls back, and closes, the request's session only at that start: once the app is done, the
    middleware closes a session still open, rolling it back. It also sends the start whole, as a
    cut there leaves the session's connection, or the session middleware's, checked out.
    """
    assert callable(config.before_send_handler)
    handler = ensure_async_callable(config.before_send_handler)
    disconnect: Message = {"type": "http.disconnect"}

    def middleware(app: ASGIApp) -> ASGIApp:
        async def released(scope: Scope, receive: Receive, send: Send) -> None:
            if scope["type"] != ScopeType.HTTP:
                await app(scope, receive, send)
                return

            async def send_start_whole(message: Message) -> None:
                if message["type"] != "http.response.start":
                    await send(message)
                    return
                with CancelScope(shield=True):
                    await send(message)

            try:
                await app(scope, receive, send_start_whole)
            finally:
                with CancelScope(shield=True):
                    await handler(disconnect, scope)

        return released

    return middleware


async def apply_migrations() -> None:
    """Upgrade the database to the latest migration, as `litestar database upgrade` does."""
    # The migrations' env.py runs its own event loop, so it cannot run on the app's.
    await asyncio.to_thread(AlembicCommands(create_database_config()).upgrade)
