"""one-line names and closure labels

Revision ID: 3c7e9a1d5b84
Revises: 8e2c5a7d1b36
Create Date: 2026-12-09 09:00:00.000000

"""

import re
from collections import defaultdict

import sqlalchemy as sa
from alembic import op

__all__ = ("downgrade", "upgrade")

# revision identifiers, used by Alembic.
revision = "3c7e9a1d5b84"
down_revision = "8e2c5a7d1b36"
branch_labels = None
depends_on = None

# The blank characters, as gilda.core.schemas.NAME_ENDS.
BLANK = (
    "\t\n\x0b\x0c\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009"
    "\u200a\u2028\u2029\u202f\u205f\u3000"
    "\u200b\u200c\u200d\u2060\ufeff"
)
LINE_BREAKS = "\n\x0b\x0c\r\x85\u2028\u2029"
# A run of blank characters that holds a line break.
RUN = re.compile(f"[{re.escape(BLANK)}]*[{re.escape(LINE_BREAKS)}][{re.escape(BLANK)}]*")
NAME_LENGTH = 100


def one_line(text: str) -> str:
    """The text with each run of blanks that holds a line break one space."""
    return RUN.sub(" ", text)


def upgrade() -> None:
    connection = op.get_bind()
    for table, column in (
        ("association", "name"),
        ("user_account", "display_name"),
        ("membership", "local_name"),
        ("closure", "label"),
    ):
        rows = connection.execute(
            sa.text(f"SELECT id, {column} FROM {table} WHERE {column} IS NOT NULL")
        ).all()
        for row_id, value in rows:
            joined = one_line(value)
            if joined != value:
                connection.execute(
                    sa.text(f"UPDATE {table} SET {column} = :value WHERE id = :id"),
                    {"value": joined, "id": row_id},
                )
    connection.execute(
        sa.text(
            "UPDATE membership SET local_name = NULL FROM user_account u"
            " WHERE u.id = membership.user_id AND membership.local_name = u.display_name"
        )
    )
    rows = connection.execute(
        sa.text(
            "SELECT m.id, m.association_id, coalesce(m.local_name, u.display_name)"
            " FROM membership m JOIN user_account u ON u.id = m.user_id ORDER BY m.id"
        )
    ).all()
    by_association: dict[object, list[tuple[object, str]]] = defaultdict(list)
    for membership_id, association_id, name in rows:
        by_association[association_id].append((membership_id, name))
    for members in by_association.values():
        names = dict(members)
        groups: dict[str, list[object]] = defaultdict(list)
        for membership_id, name in members:
            groups[name.casefold()].append(membership_id)
        for group in groups.values():
            if len(group) < 2:
                continue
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
    """The names and labels keep their one-line form."""
