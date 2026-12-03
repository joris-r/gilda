"""name and closure label lengths

Revision ID: 2d6b9e4f1a58
Revises: 5e8a1c3d7f92
Create Date: 2026-12-03 12:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

__all__ = ("downgrade", "upgrade")

# revision identifiers, used by Alembic.
revision = "2d6b9e4f1a58"
down_revision = "5e8a1c3d7f92"
branch_labels = None
depends_on = None

# The blank characters: the Unicode White_Space ones and the invisible format ones, as
# gilda.core.schemas.NAME_ENDS.
BLANK = "\t\n\x0b\x0c\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\u200b\u200c\u200d\u2060\ufeff"
NAME_LENGTH = 100
LABEL_LENGTH = 200


def upgrade() -> None:
    connection = op.get_bind()
    for table, column in (("association", "name"), ("user_account", "display_name")):
        rows = connection.execute(sa.text(f"SELECT id, {column} FROM {table}")).all()
        for row_id, name in rows:
            if len(name) > NAME_LENGTH:
                connection.execute(
                    sa.text(f"UPDATE {table} SET {column} = :value WHERE id = :id"),
                    {"value": name[:NAME_LENGTH].strip(BLANK), "id": row_id},
                )
    for closure_id, label in connection.execute(sa.text("SELECT id, label FROM closure")).all():
        if label is not None and len(label) > LABEL_LENGTH:
            connection.execute(
                sa.text("UPDATE closure SET label = :label WHERE id = :id"),
                {"label": label[:LABEL_LENGTH], "id": closure_id},
            )


def downgrade() -> None:
    """The names and labels keep their cut form."""
