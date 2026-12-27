import asyncio
import json
import os
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.core.test_association_slug_migration import execute, upgrade

BEFORE_CODES = "3f8a6c2e7d41"
VERIFIED = "00000000-0000-7000-8000-000000000001"
UNVERIFIED = "00000000-0000-7000-8000-000000000002"
ADDED = "00000000-0000-7000-8000-000000000003"


@pytest.fixture
def scratch_database() -> Iterator[str]:
    """A database of its own: the migration under test must see only these rows."""
    main = make_url(os.environ["DATABASE_URL"])
    name = f"gilda_accounts_{uuid.uuid4().hex[:12]}"
    admin = main.render_as_string(hide_password=False)
    asyncio.run(execute(admin, [f'CREATE DATABASE "{name}"'], True))
    yield main.set(database=name).render_as_string(hide_password=False)
    asyncio.run(execute(admin, [f'DROP DATABASE "{name}" WITH (FORCE)'], True))


def session_row(index: int, user_id: str) -> str:
    """A stored session of `user_id`, as the session store keeps it."""
    data = json.dumps({"user_id": user_id}, separators=(",", ":")).replace("'", "''")
    expires = (datetime.now(UTC) + timedelta(days=14)).isoformat()
    return (
        "INSERT INTO user_session (id, session_id, data, expires_at) VALUES "
        f"('00000000-0000-7000-9000-{index:012d}', 'session-{index}', "
        f"convert_to('{data}', 'UTF8'), '{expires}')"
    )


def token_row(table: str, index: int, user_id: str) -> str:
    expires = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    return (
        f"INSERT INTO {table} (id, user_id, token, expires_at) VALUES "
        f"('00000000-0000-7000-a000-{index:012d}', '{user_id}', 'token-{table}', '{expires}')"
    )


def migrated(url: str) -> dict[str, Any]:
    """Stores, before sign-in codes, a confirmed user with a password, an unconfirmed one with a
    password, and one added by a manager, without; a session of each, a pending confirmation
    and a pending reset; then migrates to the head. Returns what is stored after."""
    upgrade(url, BEFORE_CODES)
    confirmed = datetime.now(UTC).isoformat()
    asyncio.run(
        execute(
            url,
            [
                "INSERT INTO user_account (id, display_name, email, password_hash,"
                f" email_verified_at) VALUES ('{VERIFIED}', 'Alice', 'alice@example.org',"
                f" 'hash-alice', '{confirmed}')",
                "INSERT INTO user_account (id, display_name, email, password_hash) VALUES"
                f" ('{UNVERIFIED}', 'Mallory', 'chloe@example.org', 'hash-mallory')",
                "INSERT INTO user_account (id, display_name, email) VALUES"
                f" ('{ADDED}', 'Bruno', 'bruno@example.org')",
                session_row(1, VERIFIED),
                session_row(2, UNVERIFIED),
                session_row(3, ADDED),
                token_row("email_verification_token", 1, UNVERIFIED),
                token_row("password_reset_token", 2, VERIFIED),
            ],
        )
    )
    upgrade(url, "head")

    async def read() -> dict[str, Any]:
        engine = create_async_engine(url)
        async with engine.connect() as connection:
            users = await connection.execute(
                text("SELECT id, password_hash, email_verified_at FROM user_account")
            )
            sessions = await connection.execute(text("SELECT session_id FROM user_session"))
            pending = 0
            for table in ("email_verification_token", "password_reset_token"):
                exists = await connection.execute(
                    text("SELECT to_regclass(:table)"), {"table": table}
                )
                if exists.scalar() is not None:
                    rows = await connection.execute(text(f"SELECT count(*) FROM {table}"))
                    pending += rows.scalar() or 0
            state = {
                "users": {str(row[0]): (row[1], row[2] is not None) for row in users},
                "sessions": sorted(row[0] for row in sessions),
                "pending": pending,
            }
        await engine.dispose()
        return state

    return asyncio.run(read())


# /core/migrations/accounts/replaced
# /core/migrations/accounts/unverified
# /core/model/user/verified-password
def test_an_unconfirmed_user_loses_their_password(scratch_database: str) -> None:
    state = migrated(scratch_database)

    assert state["users"] == {
        VERIFIED: ("hash-alice", True),
        UNVERIFIED: (None, False),
        ADDED: (None, False),
    }


# /core/migrations/accounts/tokens
def test_the_pending_confirmations_and_resets_are_erased(scratch_database: str) -> None:
    state = migrated(scratch_database)

    assert state["pending"] == 0
    assert len(state["users"]) == 3


# /core/migrations/accounts/sessions
# /core/model/session/verified-user
def test_the_sessions_of_unconfirmed_users_are_deleted(scratch_database: str) -> None:
    state = migrated(scratch_database)

    assert state["sessions"] == ["session-1"]
