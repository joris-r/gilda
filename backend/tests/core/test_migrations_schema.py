import asyncio
import os
from typing import Any

from advanced_alchemy.base import metadata_registry
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

import gilda.app  # noqa: F401 (declares every model)

# Alembic's own table, which no model declares.
VERSION_TABLE = "alembic_versions"


def _not_the_version_table(name: str | None, type_: str, _: Any) -> bool:
    return not (type_ == "table" and name == VERSION_TABLE)


def _differences(connection: Connection) -> list[Any]:
    context = MigrationContext.configure(
        connection, opts={"compare_type": True, "include_name": _not_the_version_table}
    )
    return compare_metadata(context, metadata_registry.get(None))


async def _schema_differences(url: str) -> list[Any]:
    engine = create_async_engine(url)
    try:
        async with engine.connect() as connection:
            return await connection.run_sync(_differences)
    finally:
        await engine.dispose()


def test_the_migrations_give_the_schema_the_models_declare() -> None:
    # The test database was migrated to the head before the run.
    assert asyncio.run(_schema_differences(os.environ["DATABASE_URL"])) == []
