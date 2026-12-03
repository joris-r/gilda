"""one-line notes

Revision ID: 5e8a1c3d7f92
Revises: 9b3d6f1e4a27
Create Date: 2026-12-03 09:00:00.000000

"""

import re

import sqlalchemy as sa
from alembic import op

__all__ = ("downgrade", "upgrade")

# revision identifiers, used by Alembic.
revision = "5e8a1c3d7f92"
down_revision = "9b3d6f1e4a27"
branch_labels = None
depends_on = None

# The blank characters: the Unicode White_Space ones and the invisible format ones, as
# gilda.core.schemas.NAME_ENDS.
BLANK = (
    "\t\n\x0b\x0c\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009"
    "\u200a\u2028\u2029\u202f\u205f\u3000"
    "\u200b\u200c\u200d\u2060\ufeff"
)
LINE_BREAKS = "\n\x0b\x0c\r\x85\u2028\u2029"
# A run of blank characters that holds a line break.
RUN = re.compile(f"[{re.escape(BLANK)}]*[{re.escape(LINE_BREAKS)}][{re.escape(BLANK)}]*")


def one_line(text: str) -> str:
    """The trimmed text, each run of blanks that holds a line break one space, cut to 200
    characters and trimmed again."""
    text = RUN.sub(" ", text.strip(BLANK))
    return text[:200].strip(BLANK)


def upgrade() -> None:
    connection = op.get_bind()
    for note_id, text in connection.execute(sa.text("SELECT id, text FROM note")).all():
        new = one_line(text)
        if not new:
            connection.execute(sa.text("DELETE FROM note WHERE id = :id"), {"id": note_id})
        elif new != text:
            connection.execute(
                sa.text("UPDATE note SET text = :text WHERE id = :id"), {"text": new, "id": note_id}
            )


def downgrade() -> None:
    """The notes keep their one-line form."""
