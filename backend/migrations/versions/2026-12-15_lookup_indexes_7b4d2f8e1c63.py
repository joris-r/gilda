"""indexes for the frequent lookups and the cascading deletes

Revision ID: 7b4d2f8e1c63
Revises: 3c7e9a1d5b84
Create Date: 2026-12-15 09:00:00.000000

"""

from alembic import op

__all__ = ("downgrade", "upgrade")

# revision identifiers, used by Alembic.
revision = "7b4d2f8e1c63"
down_revision = "3c7e9a1d5b84"
branch_labels = None
depends_on = None

INDEXES = (
    ("ix_membership_association_id", "membership", ["association_id"]),
    ("ix_registration_association_id_date", "registration", ["association_id", "date"]),
    ("ix_registration_user_id", "registration", ["user_id"]),
    ("ix_absence_association_id_user_id", "absence", ["association_id", "user_id"]),
    ("ix_closure_association_id", "closure", ["association_id"]),
    ("ix_note_user_id", "note", ["user_id"]),
    ("ix_preference_slot_id", "preference", ["slot_id"]),
)


def upgrade() -> None:
    for name, table, columns in INDEXES:
        op.create_index(name, table, columns, unique=False)


def downgrade() -> None:
    for name, table, _ in reversed(INDEXES):
        op.drop_index(name, table_name=table)
