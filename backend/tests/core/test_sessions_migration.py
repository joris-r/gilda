import asyncio
import json
import os
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from litestar.testing import TestClient
from sqlalchemy import make_url

from gilda.app import create_app
from tests.conftest import StoppedClock
from tests.core.conftest import signed_in_as
from tests.core.test_association_slug_migration import execute, upgrade

BEFORE_SHARED = "6d1e4b8a2c57"
ALICE = "00000000-0000-7000-8000-000000000001"
BRUNO = "00000000-0000-7000-8000-000000000002"
LINK = "00000000-0000-7000-b000-000000000001"


@pytest.fixture
def scratch_database() -> Iterator[str]:
    """A database of its own: the migration under test must see only these rows."""
    main = make_url(os.environ["DATABASE_URL"])
    name = f"gilda_sessions_{uuid.uuid4().hex[:12]}"
    admin = main.render_as_string(hide_password=False)
    asyncio.run(execute(admin, [f'CREATE DATABASE "{name}"'], True))
    yield main.set(database=name).render_as_string(hide_password=False)
    asyncio.run(execute(admin, [f'DROP DATABASE "{name}" WITH (FORCE)'], True))


def session_row(index: int, data: dict[str, str]) -> str:
    """A stored session holding `data`, as the session store kept it before shared sessions."""
    stored = json.dumps(data, separators=(",", ":")).replace("'", "''")
    expires = (datetime.now(UTC) + timedelta(days=14)).isoformat()
    return (
        "INSERT INTO user_session (id, session_id, data, expires_at) VALUES "
        f"('00000000-0000-7000-9000-{index:012d}', 'session-{index}', "
        f"convert_to('{stored}', 'UTF8'), '{expires}')"
    )


@pytest.fixture
def migrated(
    scratch_database: str, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[Any, StoppedClock]]:
    """Stores, before shared sessions, two confirmed users, Alice and Bruno: a session of Alice's,
    and one of Bruno's opened by his sign-in link; migrates to the head, and yields the
    application on that database and its clock, at noon in Paris."""
    upgrade(scratch_database, BEFORE_SHARED)
    confirmed = datetime.now(UTC).isoformat()
    asyncio.run(
        execute(
            scratch_database,
            [
                "INSERT INTO user_account (id, display_name, email, email_verified_at) VALUES"
                f" ('{ALICE}', 'Alice', 'alice@example.org', '{confirmed}'),"
                f" ('{BRUNO}', 'Bruno', 'bruno@example.org', '{confirmed}')",
                "INSERT INTO access_link (id, user_id, token) VALUES"
                f" ('{LINK}', '{BRUNO}', 'token-bruno')",
                session_row(1, {"user_id": ALICE}),
                session_row(2, {"user_id": BRUNO, "access_link_id": LINK}),
            ],
        )
    )
    upgrade(scratch_database, "head")
    monkeypatch.setenv("DATABASE_URL", scratch_database)
    clock = StoppedClock()
    paris = ZoneInfo("Europe/Paris")
    clock.move_to(datetime.combine(clock.today("Europe/Paris"), time(12), paris))
    with TestClient(app=create_app(clock=clock)) as server:
        yield server, clock


def browser(server: Any, session_id: str) -> Any:
    """A browser of the application `server`, with the cookie of the session `session_id`."""
    client = TestClient(app=server.app)
    client.blocking_portal = server.blocking_portal
    client.cookies.set("session", session_id)
    return client


# /core/operations/migrate-sessions/existing
def test_each_session_is_kept_not_shared(migrated: tuple[Any, StoppedClock]) -> None:
    server, clock = migrated
    alice = browser(server, "session-1")
    bruno = browser(server, "session-2")
    assert signed_in_as(alice) == "Alice"
    assert signed_in_as(bruno) == "Bruno"

    clock.shift(timedelta(hours=7))

    assert signed_in_as(alice) == "Alice"
    assert signed_in_as(bruno) == "Bruno"
