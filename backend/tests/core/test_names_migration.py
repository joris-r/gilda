import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.core.test_association_slug_migration import (
    execute,
    scratch_database,  # noqa: F401 (a fixture)
    upgrade,
)

BEFORE_NAMES = "4a7c2e9b1d36"
BEFORE_INVISIBLE = "7c4e2a9d5b18"


def _row_id(index: int) -> str:
    return f"00000000-0000-7000-8000-{index:012d}"


def _quoted(value: str) -> str:
    return value.replace("'", "''")


def names_after_migrating(
    url: str,
    associations: list[tuple[str, str]],
    users: list[str],
    before: str = BEFORE_NAMES,
) -> tuple[list[str], list[str]]:
    """Stores, before names were trimmed, the associations `(name, slug)` and the users of
    `users`' display names, the last one with a deleted account; migrates to the head, and
    reads the names back from the database, which no application serves, so no screen shows
    them."""
    upgrade(url, before)
    statements = [
        "INSERT INTO association (id, name, slug, timezone) VALUES"
        f" ('{_row_id(index)}', '{_quoted(name)}', '{slug}', 'Europe/Paris')"
        for index, (name, slug) in enumerate(associations)
    ]
    for index, display_name in enumerate(users):
        deleted = index == len(users) - 1
        email = "NULL" if deleted else f"'user{index}@example.org'"
        deleted_at = "now()" if deleted else "NULL"
        statements.append(
            "INSERT INTO user_account (id, display_name, email, deleted_at) VALUES"
            f" ('{_row_id(100 + index)}', '{_quoted(display_name)}', {email}, {deleted_at})"
        )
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


# /core/operations/migrate-names/trimmed
# /core/operations/migrate-names/blank-association
# /core/operations/migrate-names/blank-user
# /core/model/name/trimmed
def test_trims_the_stored_names_and_replaces_the_blank_ones(
    scratch_database: str,  # noqa: F811
) -> None:
    association_names, display_names = names_after_migrating(
        scratch_database,
        [
            ("  Jardin des Lilas\t", "jardin-des-lilas"),
            ("Atelier  vélo", "atelier-velo"),
            (" \t\n ", "les-lilas"),
        ],
        ["\n Bruno ", "Chloé", "", "   ", "\t"],
    )

    assert association_names == ["Jardin des Lilas", "Atelier  vélo", "les-lilas"]
    assert display_names == ["Bruno", "Chloé", "Jane Doe", "Jane Doe", "Jane Doe"]


# /core/operations/migrate-invisible-names/again
# /core/operations/migrate-names/trimmed
# /core/operations/migrate-names/blank-association
# /core/operations/migrate-names/blank-user
# /core/model/name/trimmed
def test_trims_the_invisible_ends_of_the_stored_names_and_replaces_the_blank_ones(
    scratch_database: str,  # noqa: F811
) -> None:
    association_names, display_names = names_after_migrating(
        scratch_database,
        [
            ("\u00a0\u200bJardin des Lilas\ufeff\u3000", "jardin-des-lilas"),
            ("Atelier\u200b vélo", "atelier-velo"),
            ("\u00a0\u200c\u200d\u2060", "les-lilas"),
        ],
        ["\u200b Bruno\u00a0", "Chloé", "\u200b", "\u00a0\u2003", "\ufeff"],
        before=BEFORE_INVISIBLE,
    )

    assert association_names == ["Jardin des Lilas", "Atelier\u200b vélo", "les-lilas"]
    assert display_names == ["Bruno", "Chloé", "Jane Doe", "Jane Doe", "Jane Doe"]
