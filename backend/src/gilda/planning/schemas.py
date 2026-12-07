from datetime import date
from typing import Annotated, Literal
from uuid import UUID

import msgspec

Weekday = Literal["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
Status = Literal["proposed", "confirmed", "cancelled"]
# The statuses a registration can be changed to.
StatusChange = Literal["confirmed", "cancelled"]
PreferenceValue = Literal["preferred", "possible", "unavailable"]
# A time of day to the minute, as "HH:MM".
Clock = Annotated[str, msgspec.Meta(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]


class SlotCreate(msgspec.Struct):
    weekday: Weekday
    start: Clock
    end: Clock


class SlotRead(msgspec.Struct):
    id: UUID
    weekday: Weekday
    start: str
    end: str


LABEL_MAX = 200


class ClosureCreate(msgspec.Struct):
    first: date
    last: date
    label: str | None = None


class ClosureRead(msgspec.Struct):
    id: UUID
    first: date
    last: date
    label: str | None


class AbsenceCreate(msgspec.Struct):
    first: date
    last: date


class AbsenceRead(msgspec.Struct):
    id: UUID
    first: date
    last: date


class NoteData(msgspec.Struct):
    text: str


class PreferenceRead(msgspec.Struct):
    user_id: UUID
    slot_id: UUID
    value: PreferenceValue


class MemberFacts(msgspec.Struct):
    """What the manager's menu of an occurrence shows on a member."""

    user_id: UUID
    count: int | None
    preference: PreferenceValue | None
    absence: AbsenceRead | None
    note: str


class PlanningPeriodData(msgspec.Struct):
    first: date
    last: date


class PlanningPeriodSummary(msgspec.Struct):
    first: date
    last: date
    registrations: int


class RegistrationRead(msgspec.Struct):
    id: UUID
    user_id: UUID
    name: str
    """The member name of its user, else their display name."""
    status: Status
    date: date
    start: str
    end: str


class OccurrenceRegistration(msgspec.Struct):
    id: UUID
    user_id: UUID
    name: str
    """The member name of its user, else their display name."""
    status: Status


class OccurrenceRead(msgspec.Struct):
    date: date
    start: str
    end: str
    registration: OccurrenceRegistration | None


class ScheduleRead(msgspec.Struct):
    from_: date = msgspec.field(name="from")
    to: date
    occurrences: list[OccurrenceRead]
    obsolete: list[RegistrationRead]
    closures: list[ClosureRead]
    closed_days: list[date]


class PlanningSummary(msgspec.Struct):
    today: date
    """Today in the association's time zone."""
    horizon: date
    """The last date of the Schedule's default range; the registrations listed end there."""
    upcoming: list[RegistrationRead]
    obsolete: list[RegistrationRead]
    planning_period: PlanningPeriodSummary | None
    reminds: bool
    """R14: the period ends today or later and holds none of the user's registrations."""
    absences: list[AbsenceRead]
    """The user's absences in the association."""
