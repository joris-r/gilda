"""member names

Revision ID: 8e2c5a7d1b36
Revises: 2d6b9e4f1a58
Create Date: 2026-12-04 12:00:00.000000

"""

from collections import defaultdict

import sqlalchemy as sa
from alembic import op

__all__ = ("downgrade", "upgrade")

# revision identifiers, used by Alembic.
revision = "8e2c5a7d1b36"
down_revision = "2d6b9e4f1a58"
branch_labels = None
depends_on = None

# The blank characters, as gilda.core.schemas.NAME_ENDS.
BLANK = "\t\n\x0b\x0c\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000\u200b\u200c\u200d\u2060\ufeff"
NAME_LENGTH = 100


def upgrade() -> None:
    op.add_column("membership", sa.Column("local_name", sa.String(), nullable=True))
    connection = op.get_bind()
    rows = connection.execute(
        sa.text(
            "SELECT m.id, m.association_id, u.display_name FROM membership m"
            " JOIN user_account u ON u.id = m.user_id ORDER BY m.id"
        )
    ).all()
    by_association: dict[object, list[tuple[object, str]]] = defaultdict(list)
    for membership_id, association_id, display_name in rows:
        by_association[association_id].append((membership_id, display_name))
    for members in by_association.values():
        names = dict(members)
        groups: dict[str, list[object]] = defaultdict(list)
        for membership_id, name in members:
            groups[name.casefold()].append(membership_id)
        for group in groups.values():
            if len(group) < 2:
                continue
            # Each member of the group, as the suffixes rule gives them numbers in turn.
            for membership_id in group:
                names[membership_id] = free_name(names[membership_id], names)
                connection.execute(
                    sa.text("UPDATE membership SET local_name = :name WHERE id = :id"),
                    {"name": names[membership_id], "id": membership_id},
                )


def free_name(base: str, names: dict[object, str]) -> str:
    """`base`, cut to fit and trimmed, followed by `-<n>`, for the smallest `n` from 1 such that
    no member name is the same."""
    taken = {name.casefold() for name in names.values()}
    number = 1
    while True:
        suffix = f"-{number}"
        candidate = base[: NAME_LENGTH - len(suffix)].strip(BLANK) + suffix
        if candidate.casefold() not in taken:
            return candidate
        number += 1


def downgrade() -> None:
    op.drop_column("membership", "local_name")
