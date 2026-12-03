import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.core.test_association_slug_migration import (
    execute,
    scratch_database,  # noqa: F401 (a fixture)
    upgrade,
)

BEFORE_LENGTHS = "5e8a1c3d7f92"


def _row_id(index: int) -> str:
    return f"00000000-0000-7000-8000-{index:012d}"


def _quoted(value: str) -> str:
    return value.replace("'", "''")


def names_after_migrating(
    url: str, associations: list[str], users: list[str]
) -> tuple[list[str], list[str]]:
    """Stores, before names had a maximum length, the associations named `associations` and the
    users whose display names are `users`; migrates to the head, and reads the names back from
    the database, which no application serves, so no screen shows them."""
    upgrade(url, BEFORE_LENGTHS)
    statements = [
        "INSERT INTO association (id, name, slug, timezone) VALUES"
        f" ('{_row_id(index)}', '{_quoted(name)}', 'association-{index}', 'Europe/Paris')"
        for index, name in enumerate(associations)
    ]
    statements += [
        "INSERT INTO user_account (id, display_name, email) VALUES"
        f" ('{_row_id(100 + index)}', '{_quoted(name)}', 'user{index}@example.org')"
        for index, name in enumerate(users)
    ]
    asyncio.run(execute(url, statements))
    upgrade(url, "head")

    async def read() -> tuple[list[str], list[str]]:
        engine = create_async_engine(url)
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT name FROM association ORDER BY id"))
            association_names = [row[0] for row in result]
            result = await connection.execute(
                text("SELECT display_name FROM user_account ORDER BY id")
            )
            display_names = [row[0] for row in result]
        await engine.dispose()
        return association_names, display_names

    return asyncio.run(read())


# /core/operations/migrate-name-lengths/cut
# /core/model/name/long
def test_cuts_the_stored_names_to_100_characters(
    scratch_database: str,  # noqa: F811
) -> None:
    association_names, display_names = names_after_migrating(
        scratch_database,
        ["x" * 100, "x" * 101, "Jardin des Lilas", "\U0001f600" * 150],
        ["y" * 100, "y" * 300, "Chloé", "\U0001f600" * 101],
    )

    assert association_names == ["x" * 100, "x" * 100, "Jardin des Lilas", "\U0001f600" * 100]
    assert display_names == ["y" * 100, "y" * 100, "Chloé", "\U0001f600" * 100]


# /core/operations/migrate-name-lengths/cut
# /core/model/name/trimmed
# /core/model/name/long
def test_trims_a_cut_name_again(
    scratch_database: str,  # noqa: F811
) -> None:
    association_names, display_names = names_after_migrating(
        scratch_database,
        ["x" * 99 + " " + "y" * 20, "x" * 98 + " \t" + "y" * 20, "x" * 99 + "\u200b" + "y" * 20],
        ["x" * 99 + "\u00a0" + "y" * 20, "x" * 50 + " " * 60 + "y"],
    )

    assert association_names == ["x" * 99, "x" * 98, "x" * 99]
    assert display_names == ["x" * 99, "x" * 50]
