import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.core.test_association_slug_migration import (
    execute,
    scratch_database,  # noqa: F401 (a fixture)
    upgrade,
)

BEFORE_MEMBER_NAMES = "5e8a1c3d7f92"


def _row_id(prefix: int, index: int) -> str:
    return f"00000000-0000-7000-{prefix:04d}-{index:012d}"


def names_after_migrating(url: str, associations: list[list[str]]) -> list[list[str]]:
    """Stores, before members had a local name, one association per list of `associations`, each
    name of the list a member of it with that display name, all of them distinct users; migrates
    to the head, and reads each association's member names back, sorted, from the database,
    which no application serves, so no screen shows them."""
    upgrade(url, BEFORE_MEMBER_NAMES)
    statements = []
    for number, display_names in enumerate(associations):
        statements.append(
            "INSERT INTO association (id, name, slug, timezone) VALUES"
            f" ('{_row_id(1, number)}', 'Association {number}', 'association-{number}',"
            " 'Europe/Paris')"
        )
        for index, display_name in enumerate(display_names):
            user = number * 100 + index
            name = display_name.replace("'", "''")
            statements.append(
                "INSERT INTO user_account (id, display_name, email) VALUES"
                f" ('{_row_id(2, user)}', '{name}', 'user{user}@example.org')"
            )
            statements.append(
                "INSERT INTO membership (id, user_id, association_id, role) VALUES"
                f" ('{_row_id(3, user)}', '{_row_id(2, user)}', '{_row_id(1, number)}',"
                " 'volunteer')"
            )
    asyncio.run(execute(url, statements))
    upgrade(url, "head")

    async def read() -> list[list[str]]:
        engine = create_async_engine(url)
        async with engine.connect() as connection:
            names: list[list[str]] = []
            for number in range(len(associations)):
                result = await connection.execute(
                    text(
                        "SELECT coalesce(m.local_name, u.display_name) FROM membership m"
                        " JOIN user_account u ON u.id = m.user_id"
                        " WHERE m.association_id = :association ORDER BY 1"
                    ),
                    {"association": _row_id(1, number)},
                )
                names.append([row[0] for row in result])
        await engine.dispose()
        return names

    return asyncio.run(read())


# /core/operations/migrate-member-names/existing
# /core/operations/general/suffixes
def test_members_who_share_a_name_get_one_two_and_the_others_keep_theirs(
    scratch_database: str,  # noqa: F811
) -> None:
    names = names_after_migrating(scratch_database, [["Alice", "Chloé", "Chloé", "Chloé", "Bruno"]])

    assert names == [["Alice", "Bruno", "Chloé-1", "Chloé-2", "Chloé-3"]]


# /core/operations/migrate-member-names/existing
def test_names_are_the_same_ignoring_case_and_keep_their_own(
    scratch_database: str,  # noqa: F811
) -> None:
    [names] = names_after_migrating(scratch_database, [["Chloé", "CHLOÉ"]])

    assert sorted(names) == ["CHLOÉ-1", "Chloé-2"] or sorted(names) == ["CHLOÉ-2", "Chloé-1"]


# /core/operations/migrate-member-names/existing
# /core/operations/general/suffixes
def test_a_number_taken_by_a_display_name_is_skipped(
    scratch_database: str,  # noqa: F811
) -> None:
    names = names_after_migrating(scratch_database, [["Bruno", "Bruno", "Bruno-1"]])

    assert names == [["Bruno-1", "Bruno-2", "Bruno-3"]]


# /core/operations/migrate-member-names/existing
def test_each_association_is_settled_alone(
    scratch_database: str,  # noqa: F811
) -> None:
    names = names_after_migrating(
        scratch_database, [["Chloé", "Chloé"], ["Chloé", "Zoé"], ["Chloé"]]
    )

    assert names == [["Chloé-1", "Chloé-2"], ["Chloé", "Zoé"], ["Chloé"]]


# /core/operations/migrate-member-names/existing
# /core/operations/general/suffixes
def test_a_long_name_is_cut_to_fit_its_suffix(
    scratch_database: str,  # noqa: F811
) -> None:
    [names] = names_after_migrating(scratch_database, [["x" * 100, "x" * 100]])

    assert names == ["x" * 98 + "-1", "x" * 98 + "-2"]


# /core/operations/migrate-member-names/existing
# /core/operations/general/suffixes
def test_a_cut_name_is_trimmed_before_its_suffix(
    scratch_database: str,  # noqa: F811
) -> None:
    [names] = names_after_migrating(scratch_database, [["x" * 97 + " yz", "x" * 97 + " yz"]])

    assert names == ["x" * 97 + "-1", "x" * 97 + "-2"]


# /core/operations/migrate-member-names/existing
def test_members_whose_names_are_not_shared_get_no_local_name(
    scratch_database: str,  # noqa: F811
) -> None:
    names_after_migrating(scratch_database, [["Alice", "Chloé", "Chloé", "Bruno"]])

    async def read() -> list[str]:
        engine = create_async_engine(scratch_database)
        async with engine.connect() as connection:
            result = await connection.execute(
                text(
                    "SELECT u.display_name FROM membership m JOIN user_account u"
                    " ON u.id = m.user_id WHERE m.local_name IS NULL ORDER BY 1"
                )
            )
            names = [row[0] for row in result]
        await engine.dispose()
        return names

    assert asyncio.run(read()) == ["Alice", "Bruno"]
