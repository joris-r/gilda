"""shared sessions

Revision ID: 8b3f5d2e9c14
Revises: 6d1e4b8a2c57
Create Date: 2026-11-29 18:00:00.000000

"""

import warnings

from alembic import op

__all__ = ("data_downgrades", "data_upgrades", "downgrade", "upgrade")

# revision identifiers, used by Alembic.
revision = "8b3f5d2e9c14"
down_revision = "6d1e4b8a2c57"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=UserWarning)
        with op.get_context().autocommit_block():
            data_upgrades()


def downgrade() -> None:
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=UserWarning)
        with op.get_context().autocommit_block():
            data_downgrades()


def data_upgrades() -> None:
    """Sessions gain `shared` and `created_at` in their data: each stored session is not shared,
    and created now."""
    op.execute(
        "UPDATE user_session SET data = convert_to(("
        "convert_from(data, 'UTF8')::jsonb || jsonb_build_object("
        "'shared', false, 'created_at',"
        " to_char(now() AT TIME ZONE 'UTC', 'YYYY-MM-DD\"T\"HH24:MI:SS.US\"+00:00\"'))"
        ")::text, 'UTF8')"
    )


def data_downgrades() -> None:
    """The sessions lose `shared` and `created_at`."""
    op.execute(
        "UPDATE user_session SET data = convert_to(("
        "convert_from(data, 'UTF8')::jsonb - 'shared' - 'created_at')::text, 'UTF8')"
    )
