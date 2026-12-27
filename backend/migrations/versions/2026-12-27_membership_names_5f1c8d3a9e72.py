"""membership names, stored in place of the local names; the access links go

Revision ID: 5f1c8d3a9e72
Revises: 39bd8547119d
Create Date: 2026-12-27 12:00:00.000000

"""

import sqlalchemy as sa
from advanced_alchemy.types import GUID
from alembic import op

__all__ = ("downgrade", "upgrade")

# revision identifiers, used by Alembic.
revision = "5f1c8d3a9e72"
down_revision = "39bd8547119d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_table("access_link")
    op.add_column("membership", sa.Column("name", sa.String(), nullable=True))
    op.execute(
        "UPDATE membership SET name = COALESCE(membership.local_name, user_account.display_name)"
        " FROM user_account WHERE user_account.id = membership.user_id"
    )
    op.alter_column("membership", "name", nullable=False)
    op.drop_column("membership", "local_name")


def downgrade() -> None:
    """Gives the memberships their local names again; the access links erased stay erased."""
    op.add_column("membership", sa.Column("local_name", sa.String(), nullable=True))
    op.execute(
        "UPDATE membership SET local_name = membership.name FROM user_account"
        " WHERE user_account.id = membership.user_id"
        " AND user_account.display_name <> membership.name"
    )
    op.drop_column("membership", "name")
    op.create_table(
        "access_link",
        sa.Column("id", GUID(length=16), nullable=False),
        sa.Column("user_id", GUID(length=16), nullable=False),
        sa.Column("token", sa.String(length=64), nullable=False),
        sa.Column("sa_orm_sentinel", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user_account.id"],
            name=op.f("fk_access_link_user_id_user_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_access_link")),
        sa.UniqueConstraint("token", name=op.f("uq_access_link_token")),
        sa.UniqueConstraint("user_id", name=op.f("uq_access_link_user_id")),
    )
