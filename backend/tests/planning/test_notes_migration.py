import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.core.test_association_slug_migration import (
    execute,
    scratch_database,  # noqa: F401 (a fixture)
    upgrade,
)

BEFORE_NOTES = "9b3d6f1e4a27"


def _row_id(index: int) -> str:
    return f"00000000-0000-7000-8000-{index:012d}"


def _quoted(value: str) -> str:
    return value.replace("'", "''")


def notes_after_migrating(url: str, notes: list[str]) -> list[str | None]:
    """Stores, before notes were one line, one note of `notes` for each of as many members of a
    single association, migrates to the head, and reads the notes back from the database, which
    no application serves, so no screen shows them: the text of each, None where it is gone."""
    upgrade(url, BEFORE_NOTES)
    statements = [
        "INSERT INTO association (id, name, slug, timezone) VALUES"
        f" ('{_row_id(0)}', 'Jardin', 'jardin', 'Europe/Paris')"
    ]
    for index, note in enumerate(notes):
        statements.append(
            "INSERT INTO user_account (id, display_name, email) VALUES"
            f" ('{_row_id(100 + index)}', 'Member {index}', 'user{index}@example.org')"
        )
        statements.append(
            "INSERT INTO note (id, association_id, user_id, text) VALUES"
            f" ('{_row_id(200 + index)}', '{_row_id(0)}', '{_row_id(100 + index)}',"
            f" '{_quoted(note)}')"
        )
    asyncio.run(execute(url, statements))
    upgrade(url, "head")

    async def read() -> list[str | None]:
        engine = create_async_engine(url)
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT id, text FROM note"))
            stored = {str(row[0]): row[1] for row in result}
        await engine.dispose()
        return [stored.get(_row_id(200 + index)) for index in range(len(notes))]

    return asyncio.run(read())


# /planning/operations/migrate-notes/existing
# /planning/model/note/text
def test_trims_the_notes_and_deletes_the_empty_ones(
    scratch_database: str,  # noqa: F811
) -> None:
    after = notes_after_migrating(
        scratch_database,
        [
            "  Pairs, please.\n\t",
            "\u00a0\u200bPairs, please.\ufeff",
            "Mornings  only.",
            "",
            "   ",
            " \t\n\n ",
            "\u00a0\u200b\u2003\ufeff",
            "\u200c\u200d\u2060",
        ],
    )

    assert after == [
        "Pairs, please.",
        "Pairs, please.",
        "Mornings  only.",
        None,
        None,
        None,
        None,
        None,
    ]


# /planning/operations/migrate-notes/existing
# /planning/model/note/text
def test_joins_the_lines_of_a_note_with_one_space(
    scratch_database: str,  # noqa: F811
) -> None:
    after = notes_after_migrating(
        scratch_database,
        [
            "Mornings only.\nNever on Sundays.",
            "Mornings only.\n\n \t\r\n  Never on Sundays.",
            "A\u2028B\u2029C\x0bD\x0cE\x85F",
            "\nMornings only.\n",
        ],
    )

    assert after == [
        "Mornings only. Never on Sundays.",
        "Mornings only. Never on Sundays.",
        "A B C D E F",
        "Mornings only.",
    ]


# /planning/operations/migrate-notes/existing
# /planning/model/note/text
def test_cuts_the_notes_to_200_characters_and_trims_again(
    scratch_database: str,  # noqa: F811
) -> None:
    after = notes_after_migrating(
        scratch_database,
        [
            "x" * 200,
            "x" * 250,
            "x" * 199 + " " + "y" * 30,
            "x" * 198 + "\n" + "y" * 30,
            "\U0001f600" * 250,
        ],
    )

    assert after == [
        "x" * 200,
        "x" * 200,
        "x" * 199,
        "x" * 198 + " y",
        "\U0001f600" * 200,
    ]
