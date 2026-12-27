import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.core.test_association_slug_migration import (
    execute,
    scratch_database,  # noqa: F401 (a fixture)
    upgrade,
)

BEFORE_LINES = "8e2c5a7d1b36"
LINES = "3c7e9a1d5b84"
"""The migration that joins the lines of the names; a later one replaces the local names."""


def _row_id(prefix: int, index: int) -> str:
    return f"00000000-0000-7000-{prefix:04d}-{index:012d}"


def _quoted(value: str) -> str:
    return value.replace("'", "''")


def _sql(value: str | None) -> str:
    return "NULL" if value is None else f"'{_quoted(value)}'"


def after_migrating(
    url: str, associations: list[str], members: list[tuple[str, str | None]]
) -> tuple[list[str], list[tuple[str, str | None]]]:
    """Stores, before names were one line, the associations named `associations`, and one
    member of the first of them for each `(display name, local name)` of `members`, each a user
    of its own; runs that migration, and reads back from the database, which no application
    serves, so no screen shows them: the association names, and the display name and local name
    of each member, in order."""
    upgrade(url, BEFORE_LINES)
    statements = [
        "INSERT INTO association (id, name, slug, timezone) VALUES"
        f" ('{_row_id(1, number)}', '{_quoted(name)}', 'association-{number}', 'Europe/Paris')"
        for number, name in enumerate(associations)
    ]
    for index, (display_name, local_name) in enumerate(members):
        statements.append(
            "INSERT INTO user_account (id, display_name, email) VALUES"
            f" ('{_row_id(2, index)}', '{_quoted(display_name)}', 'user{index}@example.org')"
        )
        statements.append(
            "INSERT INTO membership (id, user_id, association_id, role, local_name) VALUES"
            f" ('{_row_id(3, index)}', '{_row_id(2, index)}', '{_row_id(1, 0)}', 'volunteer',"
            f" {_sql(local_name)})"
        )
    asyncio.run(execute(url, statements))
    upgrade(url, LINES)

    async def read() -> tuple[list[str], list[tuple[str, str | None]]]:
        engine = create_async_engine(url)
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT name FROM association ORDER BY id"))
            names = [row[0] for row in result]
            result = await connection.execute(
                text(
                    "SELECT u.display_name, m.local_name FROM membership m JOIN user_account u"
                    " ON u.id = m.user_id ORDER BY m.id"
                )
            )
            stored = [(row[0], row[1]) for row in result]
        await engine.dispose()
        return names, stored

    return asyncio.run(read())


# /core/migrations/name-lines/existing
# /core/model/name/line
def test_joins_the_lines_of_a_name_with_one_space(
    scratch_database: str,  # noqa: F811
) -> None:
    names, members = after_migrating(
        scratch_database,
        [
            "Jardin\ndes Lilas",
            "Jardin\n\n \t\r\n  des Lilas",
            "A\u2028B\u2029C\x0bD\x0cE\x85F\rG",
            "Jardin",
            "Jardin  des Lilas",
        ],
        [("Jane\nDoe", None), ("Jane\r\n Roe", "Janie\u2028R"), ("Chloé", None)],
    )

    assert names == [
        "Jardin des Lilas",
        "Jardin des Lilas",
        "A B C D E F G",
        "Jardin",
        "Jardin  des Lilas",
    ]
    assert members == [("Jane Doe", None), ("Jane Roe", "Janie R"), ("Chloé", None)]


# /core/migrations/name-lines/existing
def test_a_local_name_that_becomes_the_display_name_is_cleared(
    scratch_database: str,  # noqa: F811
) -> None:
    _, members = after_migrating(
        scratch_database,
        ["Jardin"],
        [("A\nB", "A B"), ("A\nC", "A\nC"), ("A\nD", "a d"), ("Alice", "Alicia")],
    )

    assert members == [("A B", None), ("A C", None), ("A D", "a d"), ("Alice", "Alicia")]


# /core/migrations/name-lines/existing
def test_members_who_come_to_share_a_member_name_get_suffixes(
    scratch_database: str,  # noqa: F811
) -> None:
    _, members = after_migrating(
        scratch_database,
        ["Jardin"],
        [("Jane\nDoe", None), ("Jane Doe", None), ("Zoé", "Jane\rDoe")],
    )

    member_names = sorted(local or display for display, local in members)
    assert member_names == ["Jane Doe-1", "Jane Doe-2", "Jane Doe-3"]
