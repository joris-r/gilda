"""password failures

Revision ID: 4a7c2e9b1d36
Revises: 8b3f5d2e9c14
Create Date: 2026-11-29 20:00:00.000000

"""

import warnings

import sqlalchemy as sa
from advanced_alchemy.types import GUID
from alembic import op

__all__ = ("downgrade", "schema_downgrades", "schema_upgrades", "upgrade")

# revision identifiers, used by Alembic.
revision = "4a7c2e9b1d36"
down_revision = "8b3f5d2e9c14"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=UserWarning)
        with op.get_context().autocommit_block():
            schema_upgrades()


def downgrade() -> None:
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=UserWarning)
        with op.get_context().autocommit_block():
            schema_downgrades()


def schema_upgrades() -> None:
    op.create_table(
        "password_failure",
        sa.Column("id", GUID(length=16), nullable=False),
        sa.Column("user_id", GUID(length=16), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sa_orm_sentinel", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user_account.id"],
            name=op.f("fk_password_failure_user_id_user_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_password_failure")),
    )
    op.create_index(
        op.f("ix_password_failure_user_id"), "password_failure", ["user_id"], unique=False
    )


def schema_downgrades() -> None:
    op.drop_index(op.f("ix_password_failure_user_id"), table_name="password_failure")
    op.drop_table("password_failure")
