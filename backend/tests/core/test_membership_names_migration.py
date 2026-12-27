import asyncio
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.core.test_association_slug_migration import (
    execute,
    scratch_database,  # noqa: F401 (a fixture)
    upgrade,
)

BEFORE = "39bd8547119d"
"""The last migration before the access links were erased and the memberships named."""


def _row_id(prefix: int, index: int) -> str:
    return f"00000000-0000-7000-{prefix:04d}-{index:012d}"


def stored_after_migrating(
    url: str, members: list[tuple[str, str | None]], queries: list[str]
) -> list[Any]:
    """Stores two associations, each with one member for each `(display name, local name)` of
    `members`, the same users in both, but with no local name in the second; and an access link of
    each user. Migrates to the head, and returns the first column of the rows of each query, read
    from the database, which no application serves."""
    upgrade(url, BEFORE)
    statements = [
        "INSERT INTO association (id, name, slug, timezone) VALUES"
        f" ('{_row_id(1, number)}', 'Jardin', 'jardin-{number}', 'Europe/Paris')"
        for number in range(2)
    ]
    for index, (display_name, local_name) in enumerate(members):
        user = _row_id(2, index)
        statements.append(
            "INSERT INTO user_account (id, display_name, email) VALUES"
            f" ('{user}', '{display_name}', 'user{index}@example.org')"
        )
        statements.append(
            "INSERT INTO access_link (id, user_id, token) VALUES"
            f" ('{_row_id(4, index)}', '{user}', 'token-{index}')"
        )
        for number in range(2):
            local = f"'{local_name}'" if local_name is not None and number == 0 else "NULL"
            statements.append(
                "INSERT INTO membership (id, user_id, association_id, role, local_name) VALUES"
                f" ('{_row_id(3, number * 100 + index)}', '{user}', '{_row_id(1, number)}',"
                f" 'volunteer', {local})"
            )
    asyncio.run(execute(url, statements))
    upgrade(url, "head")

    async def read() -> list[Any]:
        engine = create_async_engine(url)
        async with engine.connect() as connection:
            found = [[row[0] for row in await connection.execute(text(q))] for q in queries]
        await engine.dispose()
        return found

    return asyncio.run(read())


# /core/migrations/access-links/erased
def test_the_access_links_are_erased_and_the_users_stay(
    scratch_database: str,  # noqa: F811
) -> None:
    # The rows of a table that may be gone.
    rows = (
        "SELECT (xpath('/row/n/text()', query_to_xml("
        "'SELECT count(*) AS n FROM ' || c.oid::regclass, false, true, '')))[1]::text::int"
        " FROM pg_class c WHERE c.relname = 'access_link'"
    )

    [links, users] = stored_after_migrating(
        scratch_database,
        [("Alice", None), ("Bruno", None)],
        [rows, "SELECT display_name FROM user_account ORDER BY id"],
    )

    assert links in ([], [0])
    assert users == ["Alice", "Bruno"]


# /core/migrations/membership-names/named
def test_each_membership_is_named_by_its_local_name_or_else_the_display_name(
    scratch_database: str,  # noqa: F811
) -> None:
    [names, display_names] = stored_after_migrating(
        scratch_database,
        [("Alice", None), ("Bruno", "Brunette"), ("Chloé", "Chloé-2")],
        [
            "SELECT name FROM membership ORDER BY id",
            "SELECT display_name FROM user_account ORDER BY id",
        ],
    )

    assert names == ["Alice", "Brunette", "Chloé-2", "Alice", "Bruno", "Chloé"]
    assert display_names == ["Alice", "Bruno", "Chloé"]
