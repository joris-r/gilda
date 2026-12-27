from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from advanced_alchemy.base import UUIDv7Base
from advanced_alchemy.extensions.litestar.session import SessionModelMixin
from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

Role = Literal["manager", "volunteer"]


class User(UUIDv7Base):
    __tablename__ = "user_account"

    display_name: Mapped[str]
    # Stored lowercased, so uniqueness ignores case; null once the account is deleted.
    email: Mapped[str | None] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str | None]
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def address(self) -> str:
        """The email of a user whose account is not deleted, as members and signed-in users are."""
        assert self.email is not None
        return self.email

    @property
    def has_account(self) -> bool:
        return self.password_hash is not None

    @property
    def email_verified(self) -> bool:
        return self.email_verified_at is not None


class Association(UUIDv7Base):
    __tablename__ = "association"

    name: Mapped[str]
    slug: Mapped[str] = mapped_column(String(50), unique=True)
    timezone: Mapped[str] = mapped_column(String(64), server_default="Europe/Paris")


class Membership(UUIDv7Base):
    __tablename__ = "membership"
    __table_args__ = (UniqueConstraint("user_id", "association_id"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"))
    association_id: Mapped[UUID] = mapped_column(
        ForeignKey("association.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(16))
    # The member's name in the association.
    name: Mapped[str]

    user: Mapped[User] = relationship(lazy="joined")
    association: Mapped[Association] = relationship(lazy="joined")


class SignInCode(UUIDv7Base):
    __tablename__ = "sign_in_code"

    # Stored lowercased, as users' emails: one code per email, a new one replacing it.
    email: Mapped[str] = mapped_column(String(320), unique=True)
    code: Mapped[str] = mapped_column(String(6))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    wrong_tries: Mapped[int]


class SignInCodeSend(UUIDv7Base):
    __tablename__ = "sign_in_code_send"

    # Stored lowercased, as users' emails.
    email: Mapped[str] = mapped_column(String(320), index=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PasswordFailure(UUIDv7Base):
    __tablename__ = "password_failure"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("user_account.id", ondelete="CASCADE"), index=True
    )
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class UserSession(SessionModelMixin):
    __tablename__ = "user_session"


SESSION_USER_KEY = "user_id"
"""The key of a session's data that holds the id of its user."""
SHARED_KEY = "shared"
"""The key of a session's data that says whether it was opened as on a shared computer."""
CREATED_AT_KEY = "created_at"
"""The key of a session's data that holds when it was opened, as an ISO 8601 instant."""
SHARED_LIFETIME = timedelta(hours=6)
