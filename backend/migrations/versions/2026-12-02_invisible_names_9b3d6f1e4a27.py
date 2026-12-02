"""invisible names

Revision ID: 9b3d6f1e4a27
Revises: 7c4e2a9d5b18
Create Date: 2026-12-02 18:00:00.000000

"""

from alembic import op

__all__ = ("downgrade", "upgrade")

# revision identifiers, used by Alembic.
revision = "9b3d6f1e4a27"
down_revision = "7c4e2a9d5b18"
branch_labels = None
depends_on = None

# The blank characters: the Unicode White_Space ones and the invisible format ones, as
# gilda.core.schemas.NAME_ENDS.
BLANK = (
    "\t\n\x0b\x0c\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009"
    "\u200a\u2028\u2029\u202f\u205f\u3000"
    "\u200b\u200c\u200d\u2060\ufeff"
)
ENDS = "'" + BLANK + "'"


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
