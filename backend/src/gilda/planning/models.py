from datetime import date, time
from uuid import UUID

from advanced_alchemy.base import UUIDv7Base
from sqlalchemy import ForeignKey, Index, SmallInteger, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from gilda.core.models import Membership, User


class Slot(UUIDv7Base):
    __tablename__ = "slot"
    __table_args__ = (UniqueConstraint("association_id", "weekday", "start", "end"),)

    association_id: Mapped[UUID] = mapped_column(ForeignKey("association.id", ondelete="CASCADE"))
    # 0 for Monday to 6 for Sunday, as date.weekday().
    weekday: Mapped[int] = mapped_column(SmallInteger)
    start: Mapped[time]
    end: Mapped[time]


class Closure(UUIDv7Base):
    __tablename__ = "closure"

    association_id: Mapped[UUID] = mapped_column(
        ForeignKey("association.id", ondelete="CASCADE"), index=True
    )
    first: Mapped[date]
    last: Mapped[date]
    label: Mapped[str | None]


class PlanningPeriod(UUIDv7Base):
    __tablename__ = "planning_period"

    association_id: Mapped[UUID] = mapped_column(
        ForeignKey("association.id", ondelete="CASCADE"), unique=True
    )
    first: Mapped[date]
    last: Mapped[date]


class Registration(UUIDv7Base):
    __tablename__ = "registration"
    __table_args__ = (
        # R4, also under concurrent requests.
        Index(
            "uq_registration_live_occurrence",
            "association_id",
            "date",
            "start",
            "end",
            unique=True,
            postgresql_where=text("status <> 'cancelled'"),
        ),
        Index("ix_registration_association_id_date", "association_id", "date"),
    )

    association_id: Mapped[UUID] = mapped_column(ForeignKey("association.id", ondelete="CASCADE"))
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("user_account.id", ondelete="CASCADE"), index=True
    )
    date: Mapped[date]
    start: Mapped[time]
    end: Mapped[time]
    status: Mapped[str] = mapped_column(String(16))

    user: Mapped[User] = relationship(lazy="joined")
    # The user's membership in the association, none once it ended.
    membership: Mapped[Membership | None] = relationship(
        primaryjoin=(
            "and_(foreign(Registration.user_id) == Membership.user_id,"
            " foreign(Registration.association_id) == Membership.association_id)"
        ),
        viewonly=True,
        lazy="joined",
    )


class Preference(UUIDv7Base):
    __tablename__ = "preference"
    __table_args__ = (UniqueConstraint("user_id", "slot_id"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"))
    slot_id: Mapped[UUID] = mapped_column(ForeignKey("slot.id", ondelete="CASCADE"), index=True)
    value: Mapped[str] = mapped_column(String(16))


class Absence(UUIDv7Base):
    __tablename__ = "absence"
    __table_args__ = (Index("ix_absence_association_id_user_id", "association_id", "user_id"),)

    association_id: Mapped[UUID] = mapped_column(ForeignKey("association.id", ondelete="CASCADE"))
    user_id: Mapped[UUID] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"))
    first: Mapped[date]
    last: Mapped[date]


class Note(UUIDv7Base):
    __tablename__ = "note"
    __table_args__ = (UniqueConstraint("association_id", "user_id"),)

    association_id: Mapped[UUID] = mapped_column(ForeignKey("association.id", ondelete="CASCADE"))
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("user_account.id", ondelete="CASCADE"), index=True
    )
    text: Mapped[str]


class ShareLink(UUIDv7Base):
    __tablename__ = "share_link"

    association_id: Mapped[UUID] = mapped_column(
        ForeignKey("association.id", ondelete="CASCADE"), unique=True
    )
    token: Mapped[str] = mapped_column(String(64), unique=True)
