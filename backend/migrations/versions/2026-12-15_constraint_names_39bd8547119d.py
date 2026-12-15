"""names of the unique constraints of note and preference, as the models declare them

Revision ID: 39bd8547119d
Revises: 7b4d2f8e1c63
Create Date: 2026-12-15 12:00:00.000000

"""

from alembic import op

__all__ = ("downgrade", "upgrade")

# revision identifiers, used by Alembic.
revision = "39bd8547119d"
down_revision = "7b4d2f8e1c63"
branch_labels = None
depends_on = None

# (table, name the earlier migrations gave, name the models declare)
RENAMES = (
    ("note", "uq_note_association_id_user_id", "uq_note_association_id"),
    ("preference", "uq_preference_user_id_slot_id", "uq_preference_user_id"),
)


def upgrade() -> None:
    for table, old, new in RENAMES:
        op.execute(f"ALTER TABLE {table} RENAME CONSTRAINT {old} TO {new}")


def downgrade() -> None:
    for table, old, new in reversed(RENAMES):
        op.execute(f"ALTER TABLE {table} RENAME CONSTRAINT {new} TO {old}")
