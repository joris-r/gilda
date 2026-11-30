import asyncio
import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from litestar.testing import TestClient

from gilda.app import create_app
from tests.conftest import StoppedClock
from tests.core.conftest import patched, signed_in_as
from tests.core.test_association_slug_migration import execute, upgrade
from tests.core.test_sessions_migration import (
    ALICE,
    browser,
    scratch_database,  # noqa: F401 (a fixture)
)
from tests.page import text_of

BEFORE_GRANTS = "4a7c2e9b1d36"
CONFIRM = "Confirm it's you to continue."


def session_row(data: dict[str, Any]) -> str:
    """The stored session `session-1` holding `data`, as the session store kept it before session
    grants; a space after each colon, so that SQLAlchemy reads none as a bind parameter."""
    stored = json.dumps(data).replace("'", "''")
    expires = (datetime.now(UTC) + timedelta(days=14)).isoformat()
    return (
        "INSERT INTO user_session (id, session_id, data, expires_at) VALUES "
        "('00000000-0000-7000-9000-000000000001', 'session-1', "
        f"convert_to('{stored}', 'UTF8'), '{expires}')"
    )


@pytest.fixture
def migrated(scratch_database: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:  # noqa: F811
    """Stores, before session grants, Alice, confirmed, without a password, and a session of hers
    created now; migrates to the head, and yields the application on that database."""
    upgrade(scratch_database, BEFORE_GRANTS)
    now = datetime.now(UTC).isoformat()
    data: dict[str, Any] = {"user_id": ALICE, "shared": False, "created_at": now}
    asyncio.run(
        execute(
            scratch_database,
            [
                "INSERT INTO user_account (id, display_name, email, email_verified_at) VALUES"
                f" ('{ALICE}', 'Alice', 'alice@example.org', '{now}')",
                session_row(data),
            ],
        )
    )
    upgrade(scratch_database, "head")
    monkeypatch.setenv("DATABASE_URL", scratch_database)
    clock = StoppedClock()
    clock.move_to(datetime.now(UTC))
    with TestClient(app=create_app(clock=clock)) as server:
        yield server


# /core/operations/migrate-session-grants/existing
def test_each_stored_session_is_not_granted(migrated: Any) -> None:
    alice = browser(migrated, "session-1")
    assert signed_in_as(alice) == "Alice"

    response = alice.post("/set-password", json={"password": "battery staple"})

    assert CONFIRM in text_of(patched(response))
    assert signed_in_as(alice) == "Alice"
