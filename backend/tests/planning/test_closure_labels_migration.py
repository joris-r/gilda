import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.core.test_association_slug_migration import (
    execute,
    scratch_database,  # noqa: F401 (a fixture)
    upgrade,
)

BEFORE_LABELS = "5e8a1c3d7f92"


def _row_id(index: int) -> str:
    return f"00000000-0000-7000-8000-{index:012d}"


def _quoted(value: str) -> str:
    return value.replace("'", "''")


def labels_after_migrating(url: str, labels: list[str | None]) -> list[str | None]:
    """Stores, before closure labels had a maximum length, one closure of `labels` for each in a
    single association, migrates to the head, and reads the labels back from the database, which
    no application serves, so no screen shows them."""
    upgrade(url, BEFORE_LABELS)
    statements = [
        "INSERT INTO association (id, name, slug, timezone) VALUES"
        f" ('{_row_id(0)}', 'Jardin', 'jardin', 'Europe/Paris')"
    ]
    for index, label in enumerate(labels):
        value = "NULL" if label is None else f"'{_quoted(label)}'"
        statements.append(
            "INSERT INTO closure (id, association_id, first, last, label) VALUES"
            f" ('{_row_id(200 + index)}', '{_row_id(0)}', '2026-12-24', '2026-12-26', {value})"
        )
    asyncio.run(execute(url, statements))
    upgrade(url, "head")

    async def read() -> list[str | None]:
        engine = create_async_engine(url)
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT id, label FROM closure"))
            stored = {str(row[0]): row[1] for row in result}
        await engine.dispose()
        return [stored[_row_id(200 + index)] for index in range(len(labels))]

    return asyncio.run(read())


# /planning/operations/migrate-closure-labels/cut
# /planning/model/closure/label-long
def test_cuts_the_closure_labels_to_200_characters(
    scratch_database: str,  # noqa: F811
) -> None:
    after = labels_after_migrating(
        scratch_database,
        [
            "x" * 200,
            "x" * 201,
            "Fête du quartier",
            "",
            None,
            "\U0001f600" * 250,
            "x" * 199 + " " + "y" * 30,
        ],
    )

    assert after == [
        "x" * 200,
        "x" * 200,
        "Fête du quartier",
        "",
        None,
        "\U0001f600" * 200,
        "x" * 199 + " ",
    ]
