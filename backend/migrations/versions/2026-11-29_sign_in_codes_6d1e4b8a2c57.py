"""sign-in codes

Revision ID: 6d1e4b8a2c57
Revises: 3f8a6c2e7d41
Create Date: 2026-11-29 12:00:00.000000

"""

import warnings
from typing import TYPE_CHECKING

import sqlalchemy as sa
from advanced_alchemy.types import (
    GUID,
    ORA_JSONB,
    Bool,
    DateTimeUTC,
    EncryptedString,
    EncryptedText,
    FernetBackend,
    JsonB,
    OneTimeCode,
    PasswordHash,
    StoredObject,
    TOTPSecret,
)
from advanced_alchemy.types.encrypted_string import PGCryptoBackend
from advanced_alchemy.types.password_hash.argon2 import Argon2Hasher
from advanced_alchemy.types.password_hash.passlib import PasslibHasher
from advanced_alchemy.types.password_hash.pwdlib import PwdlibHasher
from alembic import op
from sqlalchemy import Text  # noqa: F401

if TYPE_CHECKING:
    pass

__all__ = (
    "data_downgrades",
    "data_upgrades",
    "downgrade",
    "schema_downgrades",
    "schema_upgrades",
    "upgrade",
)

sa.GUID = GUID
sa.Bool = Bool
sa.DateTimeUTC = DateTimeUTC
sa.JsonB = JsonB
sa.ORA_JSONB = ORA_JSONB
sa.EncryptedString = EncryptedString
sa.EncryptedText = EncryptedText
sa.StoredObject = StoredObject
sa.PasswordHash = PasswordHash
sa.Argon2Hasher = Argon2Hasher
sa.PasslibHasher = PasslibHasher
sa.PwdlibHasher = PwdlibHasher
sa.FernetBackend = FernetBackend
sa.PGCryptoBackend = PGCryptoBackend
sa.TOTPSecret = TOTPSecret
sa.OneTimeCode = OneTimeCode

# revision identifiers, used by Alembic.
revision = "6d1e4b8a2c57"
down_revision = "3f8a6c2e7d41"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=UserWarning)
        with op.get_context().autocommit_block():
            data_upgrades()
            schema_upgrades()


def downgrade() -> None:
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=UserWarning)
        with op.get_context().autocommit_block():
            schema_downgrades()
            data_downgrades()


def schema_upgrades() -> None:
    """schema upgrade migrations go here."""
    op.create_table(
        "sign_in_code",
        sa.Column("id", sa.GUID(length=16), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("code", sa.String(length=6), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("wrong_tries", sa.Integer(), nullable=False),
        sa.Column("sa_orm_sentinel", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sign_in_code")),
        sa.UniqueConstraint("email", name=op.f("uq_sign_in_code_email")),
    )
    op.create_table(
        "sign_in_code_send",
        sa.Column("id", sa.GUID(length=16), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sa_orm_sentinel", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sign_in_code_send")),
    )
    op.create_index(
        op.f("ix_sign_in_code_send_email"), "sign_in_code_send", ["email"], unique=False
    )
    op.drop_table("email_verification_token")
    op.drop_table("password_reset_token")


def schema_downgrades() -> None:
    """schema downgrade migrations go here."""
    for table in ("email_verification_token", "password_reset_token"):
        op.create_table(
            table,
            sa.Column("id", sa.GUID(length=16), nullable=False),
            sa.Column("user_id", sa.GUID(length=16), nullable=False),
            sa.Column("token", sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("sa_orm_sentinel", sa.Integer(), nullable=True),
            sa.ForeignKeyConstraint(
                ["user_id"],
                ["user_account.id"],
                name=op.f(f"fk_{table}_user_id_user_account"),
                ondelete="CASCADE",
            ),
            sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{table}")),
            sa.UniqueConstraint("token", name=op.f(f"uq_{table}_token")),
            sa.UniqueConstraint("user_id", name=op.f(f"uq_{table}_user_id")),
        )
    op.drop_index(op.f("ix_sign_in_code_send_email"), table_name="sign_in_code_send")
    op.drop_table("sign_in_code_send")
    op.drop_table("sign_in_code")


def data_upgrades() -> None:
    """Sign-in codes replace the email confirmation and the password reset: an unconfirmed user
    loses their password and their sessions; the pending tokens go with their tables."""
    op.execute("UPDATE user_account SET password_hash = NULL WHERE email_verified_at IS NULL")
    op.execute(
        "DELETE FROM user_session WHERE convert_from(data, 'UTF8')::jsonb ->> 'user_id' IN"
        " (SELECT id::text FROM user_account WHERE email_verified_at IS NULL)"
    )


def data_downgrades() -> None:
    """Nothing to restore: the passwords and sessions removed are gone."""
