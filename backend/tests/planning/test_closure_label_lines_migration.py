import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.core.test_association_slug_migration import (
    execute,
    scratch_database,  # noqa: F401 (a fixture)
    upgrade,
)

BEFORE_LINES = "8e2c5a7d1b36"


def _row_id(index: int) -> str:
    return f"00000000-0000-7000-8000-{index:012d}"


def _quoted(value: str) -> str:
    return value.replace("'", "''")


def labels_after_migrating(url: str, labels: list[str | None]) -> list[str | None]:
    """Stores, before closure labels were one line, one closure of `labels` for each in a single
    association, migrates to the head, and reads the labels back from the database, which no
    application serves, so no screen shows them."""
    upgrade(url, BEFORE_LINES)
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


# /planning/operations/migrate-closure-label-lines/existing
# /planning/model/closure/label-line
def test_joins_the_lines_of_a_label_with_one_space(
    scratch_database: str,  # noqa: F811
) -> None:
    after = labels_after_migrating(
        scratch_database,
        [
            "Fête\nNoël",
            "Fête\n\n \t\r\n  Noël",
            "A\u2028B\u2029C\x0bD\x0cE\x85F\rG",
            "Fête du quartier",
            "Fête  Noël",
            "",
            None,
        ],
    )

    assert after == [
        "Fête Noël",
        "Fête Noël",
        "A B C D E F G",
        "Fête du quartier",
        "Fête  Noël",
        "",
        None,
    ]
