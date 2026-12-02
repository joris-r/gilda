"""trimmed names

Revision ID: 7c4e2a9d5b18
Revises: 4a7c2e9b1d36
Create Date: 2026-12-02 12:00:00.000000

"""

from alembic import op

__all__ = ("downgrade", "upgrade")

# revision identifiers, used by Alembic.
revision = "7c4e2a9d5b18"
down_revision = "4a7c2e9b1d36"
branch_labels = None
depends_on = None

# Spaces, tabs and line breaks, as gilda.core.schemas.NAME_ENDS.
ENDS = "E' \\t\\n\\r'"


def upgrade() -> None:
    op.execute(
        f"UPDATE association SET name = CASE WHEN btrim(name, {ENDS}) = '' THEN slug"
        f" ELSE btrim(name, {ENDS}) END"
    )
    op.execute(
        f"UPDATE user_account SET display_name = CASE WHEN btrim(display_name, {ENDS}) = ''"
        f" THEN 'Jane Doe' ELSE btrim(display_name, {ENDS}) END"
    )


def downgrade() -> None:
    """The names keep their trimmed form."""
