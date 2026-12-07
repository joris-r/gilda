"""Runs the purge in the background of the served application."""

import asyncio
import logging
from contextlib import suppress
from datetime import timedelta

from litestar import Litestar

from gilda.clock import Clock
from gilda.core.services import AccountService
from gilda.db import create_database_config

PURGE_INTERVAL = timedelta(hours=24)

_logger = logging.getLogger(__name__)


async def start_purging(app: Litestar) -> None:
    """Purges now, without delaying the startup, then every PURGE_INTERVAL."""
    app.state.purging = asyncio.create_task(_purge_repeatedly(app.state.clock))


async def stop_purging(app: Litestar) -> None:
    # Litestar runs it also when an earlier startup step failed, before the purge started.
    task = app.state.get("purging")
    if task is None:
        return
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task


async def _purge_repeatedly(clock: Clock) -> None:
    config = create_database_config()
    try:
        while True:
            try:
                async with config.get_session() as db_session:
                    await AccountService(db_session, clock).purge()
                    await db_session.commit()
            except Exception:
                _logger.exception("The purge failed")
            await asyncio.sleep(PURGE_INTERVAL.total_seconds())
    finally:
        await config.get_engine().dispose()
