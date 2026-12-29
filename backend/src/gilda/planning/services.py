import secrets
from collections import defaultdict
from datetime import date, time, timedelta
from typing import cast, get_args
from uuid import UUID

from advanced_alchemy.exceptions import IntegrityError
from litestar.exceptions import ClientException, NotFoundException, PermissionDeniedException
from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from gilda.clock import Clock
from gilda.core.models import Association, Membership, User
from gilda.core.repositories import MembershipRepository
from gilda.core.schemas import LINE_BREAKS, NAME_ENDS
from gilda.core.services import ConflictException
from gilda.planning.models import (
    Absence,
    Closure,
    PlanningPeriod,
    Preference,
    Registration,
    ShareLink,
    Slot,
)
from gilda.planning.repositories import (
    AbsenceRepository,
    ClosureRepository,
    NoteRepository,
    PlanningPeriodRepository,
    PreferenceRepository,
    RegistrationRepository,
    ShareLinkRepository,
    SlotRepository,
)
from gilda.planning.schemas import (
    AbsenceRead,
    ClosureRead,
    MemberFacts,
    NoteData,
    OccurrenceRead,
    OccurrenceRegistration,
    PlanningPeriodData,
    PlanningPeriodSummary,
    PlanningSummary,
    PreferenceRead,
    PreferenceValue,
    RegistrationRead,
    ScheduleRead,
    SlotRead,
    Status,
    StatusChange,
    Weekday,
)

WEEKDAYS: tuple[Weekday, ...] = get_args(Weekday)
# The Schedule opens on at least this many weeks, further to the planning period's end.
SCHEDULE_WEEKS = 6
# The Schedule holds at most this many weeks.
SCHEDULE_MAX_WEEKS = 24


class DateOrderException(ConflictException):
    """The last date is before the first."""


class DatePastException(ConflictException):
    """The last date is before today."""


class TimeOrderException(ConflictException):
    """The start is not before the end."""


class NoteBlankException(ConflictException):
    pass


class NoteLineException(ConflictException):
    pass


class NoteLongException(ConflictException):
    pass


NOTE_MAX = 200


class AbsenceOrderException(ConflictException):
    pass


class AbsencePastException(ConflictException):
    pass


class AbsenceOverlapException(ConflictException):
    pass


class PastException(ConflictException):
    """The date, or that of `registration`, is before today."""

    def __init__(self, registration: RegistrationRead | None = None) -> None:
        super().__init__("This day is past.")
        self.registration = registration


class TakenException(ConflictException):
    """The occurrence already holds a registration that is not cancelled (R4)."""


def clock(value: time) -> str:
    return value.strftime("%H:%M")


def parse_clock(value: str) -> time:
    return time.fromisoformat(value)


# The checks of a form's values alone, which its answer gives before any other refusal.


def check_hours(start: str, end: str) -> None:
    if parse_clock(start) >= parse_clock(end):
        raise TimeOrderException("The start must be before the end.")


def check_dates(first: date, last: date) -> None:
    if last < first:
        raise DateOrderException("The last date must not be before the first.")


def check_absence_dates(first: date, last: date) -> None:
    if last < first:
        raise AbsenceOrderException("The last date must not be before the first.")


def note_text(text: str) -> str:
    """The note `text` gives, trimmed."""
    text = text.strip(NAME_ENDS)
    if not text:
        raise NoteBlankException("The note must not be empty.")
    if any(c in LINE_BREAKS for c in text):
        raise NoteLineException("The note must be on one line.")
    if len(text) > NOTE_MAX:
        raise NoteLongException("The note is too long.")
    return text


def slot_read(slot: Slot) -> SlotRead:
    return SlotRead(
        id=slot.id, weekday=WEEKDAYS[slot.weekday], start=clock(slot.start), end=clock(slot.end)
    )


def set_closure(closure: Closure, first: date, last: date, label: str | None) -> None:
    closure.first, closure.last, closure.label = first, last, label


def closure_read(closure: Closure) -> ClosureRead:
    return ClosureRead(id=closure.id, first=closure.first, last=closure.last, label=closure.label)


def set_absence(absence: Absence, first: date, last: date) -> None:
    absence.first, absence.last = first, last


def absence_read(absence: Absence) -> AbsenceRead:
    return AbsenceRead(id=absence.id, first=absence.first, last=absence.last)


def preference_read(preference: Preference) -> PreferenceRead:
    return PreferenceRead(
        user_id=preference.user_id,
        slot_id=preference.slot_id,
        value=cast(PreferenceValue, preference.value),
    )


def registration_name(registration: Registration) -> str:
    """The name of the registration's user in the association while they are a member, else their
    display name."""
    member = registration.membership
    return member.name if member is not None else registration.user.display_name


def registration_read(registration: Registration) -> RegistrationRead:
    return RegistrationRead(
        id=registration.id,
        user_id=registration.user_id,
        name=registration_name(registration),
        status=cast(Status, registration.status),
        date=registration.date,
        start=clock(registration.start),
        end=clock(registration.end),
    )


def occurrence_registration(registration: Registration) -> OccurrenceRegistration:
    return OccurrenceRegistration(
        id=registration.id,
        user_id=registration.user_id,
        name=registration_name(registration),
        status=cast(Status, registration.status),
    )


class PlanningService:
    def __init__(self, db_session: AsyncSession, clock: Clock) -> None:
        self.db_session = db_session
        self.clock = clock
        self.memberships = MembershipRepository(session=db_session)
        self.share_links = ShareLinkRepository(session=db_session)
        self.slots = SlotRepository(session=db_session)
        self.closures = ClosureRepository(session=db_session)
        self.registrations = RegistrationRepository(session=db_session)
        self.planning_periods = PlanningPeriodRepository(session=db_session)
        self.preferences = PreferenceRepository(session=db_session)
        self.absences = AbsenceRepository(session=db_session)
        self.notes = NoteRepository(session=db_session)

    # Slots

    async def list_slots(self, user: User, association_id: UUID) -> list[SlotRead]:
        await self._membership_of(user, association_id)
        return [slot_read(s) for s in await self._slots(association_id)]

    async def add_slot(
        self, user: User, association_id: UUID, weekday: Weekday, start: str, end: str
    ) -> SlotRead:
        await self._manager_of(user, association_id)
        slot = Slot(association_id=association_id)
        await self._set_slot(slot, weekday, start, end)
        return slot_read(await self.slots.add(slot))

    async def edit_slot(
        self,
        user: User,
        association_id: UUID,
        slot_id: UUID,
        weekday: Weekday,
        start: str,
        end: str,
    ) -> SlotRead:
        await self._manager_of(user, association_id)
        slot = await self._slot(association_id, slot_id)
        await self._set_slot(slot, weekday, start, end)
        return slot_read(await self.slots.update(slot))

    async def delete_slot(self, user: User, association_id: UUID, slot_id: UUID) -> None:
        await self._manager_of(user, association_id)
        slot = await self._slot(association_id, slot_id)
        await self.slots.delete(slot.id)

    async def _slot(self, association_id: UUID, slot_id: UUID) -> Slot:
        slot = await self.slots.get_one_or_none(id=slot_id, association_id=association_id)
        if slot is None:
            raise NotFoundException("Slot not found.")
        return slot

    async def _set_slot(self, slot: Slot, weekday: Weekday, start: str, end: str) -> None:
        """Gives `slot` these values, unless they are invalid or another slot has them."""
        check_hours(start, end)
        start_time, end_time = parse_clock(start), parse_clock(end)
        weekday_index = WEEKDAYS.index(weekday)
        same = await self.slots.get_one_or_none(
            association_id=slot.association_id,
            weekday=weekday_index,
            start=start_time,
            end=end_time,
        )
        if same is not None and same.id != slot.id:
            raise ConflictException("This slot already exists.")
        slot.weekday, slot.start, slot.end = weekday_index, start_time, end_time

    # Preferences

    async def list_preferences(self, user: User, association_id: UUID) -> list[PreferenceRead]:
        own = await self._membership_of(user, association_id)
        conditions: list[ColumnElement[bool]] = [
            Preference.slot_id.in_([s.id for s in await self._slots(association_id)])
        ]
        if own.role != "manager":
            conditions.append(Preference.user_id == user.id)
        return [preference_read(p) for p in await self.preferences.list(*conditions)]

    async def set_preference(
        self,
        user: User,
        association_id: UUID,
        slot_id: UUID,
        user_id: UUID,
        value: PreferenceValue,
    ) -> PreferenceRead:
        await self._preference_target(user, association_id, slot_id, user_id)
        await self.preferences.set_value(slot_id, user_id, value)
        return PreferenceRead(user_id=user_id, slot_id=slot_id, value=value)

    async def delete_preference(
        self, user: User, association_id: UUID, slot_id: UUID, user_id: UUID
    ) -> None:
        await self._preference_target(user, association_id, slot_id, user_id)
        await self.preferences.delete_where(slot_id=slot_id, user_id=user_id)

    async def _preference_target(
        self, user: User, association_id: UUID, slot_id: UUID, user_id: UUID
    ) -> None:
        own = await self._membership_of(user, association_id)
        if not await self.slots.exists(id=slot_id, association_id=association_id):
            raise NotFoundException("Slot not found.")
        if not await self.memberships.exists(user_id=user_id, association_id=association_id):
            raise NotFoundException("Member not found.")
        if user_id != user.id and own.role != "manager":
            raise PermissionDeniedException("Only managers can change another member's preference.")

    # The manager's menu of an occurrence

    async def member_facts(
        self, user: User, association_id: UUID, day: date, start: str, end: str
    ) -> list[MemberFacts]:
        """Each member's count (R15), preference for the occurrence's slot, absence covering
        its date and note, for a manager."""
        await self._manager_of(user, association_id)
        counts = await self._registration_counts(association_id)
        slot = await self.slots.get_one_or_none(
            association_id=association_id,
            weekday=day.weekday(),
            start=parse_clock(start),
            end=parse_clock(end),
        )
        preferences: dict[UUID, PreferenceValue] = (
            {
                p.user_id: cast(PreferenceValue, p.value)
                for p in await self.preferences.list(slot_id=slot.id)
            }
            if slot
            else {}
        )
        absences: dict[UUID, AbsenceRead] = {}
        for absence in sorted(
            await self.absences.list(
                Absence.association_id == association_id, Absence.first <= day, Absence.last >= day
            ),
            key=lambda a: (a.first, a.last),
        ):
            absences.setdefault(absence.user_id, absence_read(absence))
        notes = {n.user_id: n.text for n in await self.notes.list(association_id=association_id)}
        return [
            MemberFacts(
                user_id=m.user_id,
                count=None if counts is None else counts.get(m.user_id, 0),
                preference=preferences.get(m.user_id),
                absence=absences.get(m.user_id),
                note=notes.get(m.user_id, ""),
            )
            for m in await self.memberships.list(association_id=association_id)
        ]

    async def _registration_counts(self, association_id: UUID) -> dict[UUID, int] | None:
        """Each member's registration count (R15), None without a planning period."""
        period = await self.planning_periods.get_one_or_none(association_id=association_id)
        if period is None:
            return None
        registrations = await self._live(
            association_id,
            await self.registrations.list(
                Registration.association_id == association_id,
                Registration.status != "cancelled",
                Registration.date >= period.first,
                Registration.date <= period.last,
            ),
        )
        counts: dict[UUID, int] = {}
        for registration in registrations:
            counts[registration.user_id] = counts.get(registration.user_id, 0) + 1
        return counts

    # Closures

    async def list_closures(self, user: User, association_id: UUID) -> list[ClosureRead]:
        """The closures ending today or later, by first date."""
        membership = await self._membership_of(user, association_id)
        today = self.clock.today(membership.association.timezone)
        closures = await self.closures.list(Closure.last >= today, association_id=association_id)
        return [closure_read(c) for c in sorted(closures, key=lambda c: (c.first, c.last))]

    async def add_closure(
        self, user: User, association_id: UUID, first: date, last: date, label: str | None
    ) -> ClosureRead:
        membership = await self._manager_of(user, association_id)
        self._check_closure_dates(membership, first, last)
        closure = Closure(association_id=association_id)
        set_closure(closure, first, last, label)
        return closure_read(await self.closures.add(closure))

    async def edit_closure(
        self,
        user: User,
        association_id: UUID,
        closure_id: UUID,
        first: date,
        last: date,
        label: str | None,
    ) -> ClosureRead:
        membership = await self._manager_of(user, association_id)
        closure = await self._closure(association_id, closure_id)
        self._check_closure_dates(membership, first, last)
        set_closure(closure, first, last, label)
        return closure_read(await self.closures.update(closure))

    async def delete_closure(self, user: User, association_id: UUID, closure_id: UUID) -> None:
        await self._manager_of(user, association_id)
        closure = await self._closure(association_id, closure_id)
        await self.closures.delete(closure.id)

    def _check_closure_dates(self, membership: Membership, first: date, last: date) -> None:
        check_dates(first, last)
        today = self.clock.today(membership.association.timezone)
        if last < today:
            raise DatePastException("The last date must not be before today.")

    async def _closure(self, association_id: UUID, closure_id: UUID) -> Closure:
        closure = await self.closures.get_one_or_none(id=closure_id, association_id=association_id)
        if closure is None:
            raise NotFoundException("Closure not found.")
        return closure

    # Absences, each the user's own

    async def list_absences(self, user: User, association_id: UUID) -> list[AbsenceRead]:
        await self._membership_of(user, association_id)
        absences = await self.absences.list(association_id=association_id, user_id=user.id)
        return [absence_read(a) for a in sorted(absences, key=lambda a: (a.first, a.last))]

    async def add_absence(
        self, user: User, association_id: UUID, first: date, last: date
    ) -> tuple[AbsenceRead, list[RegistrationRead]]:
        """Adds the absence; returns it, and the registrations it covers from today on."""
        membership = await self._membership_of(user, association_id)
        await self._check_absence_dates(membership, first, last, None)
        absence = Absence(association_id=association_id, user_id=user.id)
        set_absence(absence, first, last)
        added = absence_read(await self.absences.add(absence))
        covered = await self._covered_from_today(user, membership.association, first, last)
        return added, [registration_read(r) for r in covered]

    async def edit_absence(
        self, user: User, association_id: UUID, absence_id: UUID, first: date, last: date
    ) -> tuple[AbsenceRead, list[RegistrationRead]]:
        """Gives the absence the dates; returns it, and the registrations it covers from today on
        that it did not cover before."""
        absence = await self._absence(user, association_id, absence_id)
        membership = await self._membership_of(user, association_id)
        await self._check_absence_dates(membership, first, last, absence.id)
        association = membership.association
        before = await self._covered_from_today(user, association, absence.first, absence.last)
        set_absence(absence, first, last)
        edited = absence_read(await self.absences.update(absence))
        after = await self._covered_from_today(user, association, first, last)
        known = {r.id for r in before}
        return edited, [registration_read(r) for r in after if r.id not in known]

    async def cancel_registrations(
        self, user: User, association_id: UUID, registration_ids: set[UUID]
    ) -> None:
        """Cancels each registration given that is dated today or later; refuses any that is not
        the user's in the association."""
        association = (await self._membership_of(user, association_id)).association
        given = await self.registrations.list(
            Registration.id.in_(registration_ids),
            association_id=association_id,
            user_id=user.id,
        )
        if len(given) != len(registration_ids):
            raise NotFoundException("Registration not found.")
        today = self.clock.today(association.timezone)
        for registration in given:
            if registration.date >= today:
                registration.status = "cancelled"
                await self.registrations.update(registration)

    async def _covered_from_today(
        self, user: User, association: Association, first: date, last: date
    ) -> list[Registration]:
        """The user's registrations that an absence from `first` to `last` covers, dated today
        or later, by date, then start."""
        since = max(first, self.clock.today(association.timezone))
        if last < since:
            return []
        registrations = await self.registrations.list(
            Registration.association_id == association.id,
            Registration.user_id == user.id,
            Registration.status != "cancelled",
            Registration.date >= since,
            Registration.date <= last,
        )
        live = await self._live(association.id, registrations)
        return sorted(live, key=lambda r: (r.date, r.start))

    async def _check_absence_dates(
        self, membership: Membership, first: date, last: date, own_id: UUID | None
    ) -> None:
        check_absence_dates(first, last)
        today = self.clock.today(membership.association.timezone)
        if last < today:
            raise AbsencePastException("The last date must not be before today.")
        others = await self.absences.list(
            Absence.first <= last,
            Absence.last >= max(first, today),
            association_id=membership.association_id,
            user_id=membership.user_id,
        )
        if any(other.id != own_id for other in others):
            raise AbsenceOverlapException("This absence overlaps another one.")

    async def delete_absence(self, user: User, association_id: UUID, absence_id: UUID) -> None:
        absence = await self._absence(user, association_id, absence_id)
        await self.absences.delete(absence.id)

    async def _absence(self, user: User, association_id: UUID, absence_id: UUID) -> Absence:
        await self._membership_of(user, association_id)
        absence = await self.absences.get_one_or_none(
            id=absence_id, association_id=association_id, user_id=user.id
        )
        if absence is None:
            raise NotFoundException("Absence not found.")
        return absence

    # Note, the user's own

    async def get_note(self, user: User, association_id: UUID) -> NoteData:
        await self._membership_of(user, association_id)
        note = await self.notes.get_one_or_none(association_id=association_id, user_id=user.id)
        return NoteData(text=note.text if note else "")

    async def set_note(self, user: User, association_id: UUID, text: str) -> NoteData:
        await self._membership_of(user, association_id)
        text = note_text(text)
        await self.notes.set_text(association_id, user.id, text)
        return NoteData(text=text)

    async def delete_note(self, user: User, association_id: UUID) -> None:
        await self._membership_of(user, association_id)
        await self.notes.delete_where(association_id=association_id, user_id=user.id)

    # Planning period

    async def get_planning_period(
        self, user: User, association_id: UUID
    ) -> PlanningPeriodData | None:
        await self._membership_of(user, association_id)
        period = await self.planning_periods.get_one_or_none(association_id=association_id)
        return None if period is None else PlanningPeriodData(first=period.first, last=period.last)

    async def set_planning_period(
        self, user: User, association_id: UUID, first: date, last: date
    ) -> PlanningPeriodData:
        await self._manager_of(user, association_id)
        check_dates(first, last)
        period = await self.planning_periods.get_one_or_none(association_id=association_id)
        if period is None:
            await self.planning_periods.add(
                PlanningPeriod(association_id=association_id, first=first, last=last)
            )
        else:
            period.first, period.last = first, last
            await self.planning_periods.update(period)
        return PlanningPeriodData(first=first, last=last)

    async def clear_planning_period(self, user: User, association_id: UUID) -> None:
        await self._manager_of(user, association_id)
        await self.planning_periods.delete_where(association_id=association_id)

    # Schedule

    async def schedule(
        self, user: User, association_id: UUID, weeks: tuple[date, date] | None
    ) -> ScheduleRead:
        own = await self._membership_of(user, association_id)
        return await self._schedule(own.association, weeks)

    async def _schedule(
        self, association: Association, weeks: tuple[date, date] | None
    ) -> ScheduleRead:
        association_id = association.id
        first, last = weeks or await self._default_range(association)
        slots = await self._slots(association_id)
        closures = await self._closures_between(association_id, first, last)
        registrations = await self.registrations.list(
            Registration.association_id == association_id,
            Registration.date >= first,
            Registration.date <= last,
        )
        # UUIDv7 ids grow with time, so the last of a list is the latest.
        registrations.sort(key=lambda r: r.id)
        by_occurrence: defaultdict[tuple[date, time, time], list[Registration]] = defaultdict(list)
        for r in registrations:
            by_occurrence[(r.date, r.start, r.end)].append(r)

        occurrences: list[OccurrenceRead] = []
        for day in _dates(first, last):
            if any(c.first <= day <= c.last for c in closures):
                continue
            for slot in slots:
                if slot.weekday != day.weekday():
                    continue
                same = by_occurrence.get((day, slot.start, slot.end), [])
                live = [r for r in same if r.status != "cancelled"]
                shown = live[0] if live else (same[-1] if same else None)
                occurrences.append(
                    OccurrenceRead(
                        date=day,
                        start=clock(slot.start),
                        end=clock(slot.end),
                        registration=occurrence_registration(shown) if shown else None,
                    )
                )

        matched = {(o.date, o.start, o.end) for o in occurrences}
        obsolete = sorted(
            (
                r
                for r in registrations
                if r.status != "cancelled" and (r.date, clock(r.start), clock(r.end)) not in matched
            ),
            key=lambda r: (r.date, r.start),
        )
        weekdays = {slot.weekday for slot in slots}
        closed_days = [
            day
            for day in _dates(first, last)
            if day.weekday() in weekdays and any(c.first <= day <= c.last for c in closures)
        ]
        return ScheduleRead(
            from_=first,
            to=last,
            occurrences=occurrences,
            obsolete=[registration_read(r) for r in obsolete],
            closures=[closure_read(c) for c in closures],
            closed_days=closed_days,
        )

    async def _default_range(self, association: Association) -> tuple[date, date]:
        """The range the Schedule opens on (R32)."""
        today = self.clock.today(association.timezone)
        first = today - timedelta(days=today.weekday() + 7)
        last = first + timedelta(weeks=SCHEDULE_WEEKS, days=-1)
        period = await self.planning_periods.get_one_or_none(association_id=association.id)
        if period is not None:
            week_after_end = period.last + timedelta(days=13 - period.last.weekday())
            last = max(last, week_after_end)
        return first, min(last, first + timedelta(weeks=SCHEDULE_MAX_WEEKS, days=-1))

    # Share link

    async def get_share_link(self, user: User, association_id: UUID) -> str | None:
        """The token of the association's share link, None when there is none."""
        await self._manager_of(user, association_id)
        link = await self.share_links.get_one_or_none(association_id=association_id)
        return None if link is None else link.token

    async def create_share_link(self, user: User, association_id: UUID) -> str:
        """R33: replaces the previous link, if any; returns the new token."""
        await self._manager_of(user, association_id)
        await self.share_links.delete_where(association_id=association_id)
        link = await self.share_links.add(
            ShareLink(association_id=association_id, token=secrets.token_urlsafe(32))
        )
        return link.token

    async def revoke_share_link(self, user: User, association_id: UUID) -> None:
        await self._manager_of(user, association_id)
        await self.share_links.delete_where(association_id=association_id)

    async def shared(
        self, token: str, weeks: tuple[date, date] | None
    ) -> tuple[Association, ScheduleRead, PlanningPeriodData | None]:
        """The association of a share link, its schedule over `weeks` (R32 when none are
        given) and its planning period."""
        association = await self._shared_association(token)
        schedule = await self._schedule(association, weeks)
        period = await self.planning_periods.get_one_or_none(association_id=association.id)
        data = None if period is None else PlanningPeriodData(first=period.first, last=period.last)
        return association, schedule, data

    async def _shared_association(self, token: str) -> Association:
        link = await self.share_links.get_one_or_none(token=token)
        association = (
            None if link is None else await self.db_session.get(Association, link.association_id)
        )
        if association is None:
            raise NotFoundException("This link is no longer valid.")
        return association

    # Summary

    async def summary(self, user: User, association: Association) -> PlanningSummary:
        """What concerns `user` in `association`, for My associations."""
        today = self.clock.today(association.timezone)
        period = await self.planning_periods.get_one_or_none(association_id=association.id)
        since = today if period is None else min(today, period.first)
        registrations = await self.registrations.list(
            Registration.association_id == association.id,
            Registration.user_id == user.id,
            Registration.status != "cancelled",
            Registration.date >= since,
        )
        live = await self._live(association.id, registrations)

        _, horizon = await self._default_range(association)
        upcoming = sorted(
            (r for r in live if today <= r.date <= horizon),
            key=lambda r: (r.date, r.start),
        )
        live_ids = {r.id for r in live}
        obsolete = sorted(
            (r for r in registrations if today <= r.date <= horizon and r.id not in live_ids),
            key=lambda r: (r.date, r.start),
        )
        summary = None
        if period is not None:
            summary = PlanningPeriodSummary(
                first=period.first,
                last=period.last,
                registrations=sum(period.first <= r.date <= period.last for r in live),
            )
        absences = await self.absences.list(association_id=association.id, user_id=user.id)
        return PlanningSummary(
            today=today,
            horizon=horizon,
            upcoming=[registration_read(r) for r in upcoming],
            obsolete=[registration_read(r) for r in obsolete],
            planning_period=summary,
            reminds=summary is not None and summary.registrations == 0 and summary.last >= today,
            absences=[absence_read(a) for a in absences],
        )

    # Registrations

    async def register(
        self,
        user: User,
        association_id: UUID,
        user_id: UUID,
        day: date,
        start: str,
        end: str,
        replacing: UUID | None = None,
    ) -> RegistrationRead:
        own = await self._membership_of(user, association_id)
        myself = user_id == user.id
        if own.role != "manager" and not myself:
            raise PermissionDeniedException("Only managers can register another member.")
        if not await self.memberships.exists(user_id=user_id, association_id=association_id):
            raise ClientException("This user is not a member of the association.")
        if day < self.clock.today(own.association.timezone):
            raise PastException
        start_time, end_time = parse_clock(start), parse_clock(end)
        if not await self._is_occurrence(association_id, day, start_time, end_time):
            raise ConflictException("There is no opening at this time.")
        try:
            # A savepoint, so that the request's transaction survives a refusal.
            async with self.registrations.session.begin_nested():
                if replacing is not None:
                    given = await self.registrations.get_one_or_none(
                        id=replacing,
                        association_id=association_id,
                        date=day,
                        start=start_time,
                        end=end_time,
                    )
                    if (
                        given is not None
                        and given.status != "cancelled"
                        and given.user_id != user_id
                    ):
                        given.status = "cancelled"
                        await self.registrations.update(given)
                registration = await self.registrations.add(
                    Registration(
                        association_id=association_id,
                        user_id=user_id,
                        date=day,
                        start=start_time,
                        end=end_time,
                        status="confirmed" if myself else "proposed",
                    ),
                    auto_refresh=True,
                )
        except IntegrityError as error:
            # Looked for only now, so that a try sent again before the first one ended finds it.
            held = await self.registrations.get_one_or_none(
                Registration.association_id == association_id,
                Registration.user_id == user_id,
                Registration.date == day,
                Registration.start == start_time,
                Registration.end == end_time,
                Registration.status != "cancelled",
            )
            if held is None:
                raise TakenException("Someone is already registered at this time.") from error
            registration = held
        return registration_read(registration)

    async def change_status(
        self, user: User, association_id: UUID, registration_id: UUID, status: StatusChange
    ) -> RegistrationRead:
        own = await self._membership_of(user, association_id)
        registration = await self.registrations.get_one_or_none(
            id=registration_id, association_id=association_id
        )
        if registration is None:
            raise NotFoundException("Registration not found.")
        mine = registration.user_id == user.id
        if not mine and own.role != "manager":
            raise PermissionDeniedException("Only the member or a manager can change it.")
        if registration.date < self.clock.today(own.association.timezone):
            raise PastException(registration_read(registration))
        if registration.status == status:
            return registration_read(registration)
        if status == "confirmed" and (
            registration.status != "proposed"
            or not await self._is_occurrence(
                association_id, registration.date, registration.start, registration.end
            )
        ):
            raise ConflictException("Only a proposed registration can be confirmed.")
        registration.status = status
        return registration_read(await self.registrations.update(registration))

    # Helpers

    async def _slots(self, association_id: UUID) -> list[Slot]:
        slots = await self.slots.list(association_id=association_id)
        return sorted(slots, key=lambda s: (s.weekday, s.start, s.end))

    async def _closures_between(
        self, association_id: UUID, first: date, last: date
    ) -> list[Closure]:
        closures = await self.closures.list(
            Closure.association_id == association_id, Closure.first <= last, Closure.last >= first
        )
        return sorted(closures, key=lambda c: (c.first, c.last))

    async def _live(
        self, association_id: UUID, registrations: list[Registration]
    ) -> list[Registration]:
        """The registrations that are not obsolete: on a slot, outside every closure."""
        if not registrations:
            return []
        slots = {(s.weekday, s.start, s.end) for s in await self._slots(association_id)}
        closures = await self._closures_between(
            association_id,
            min(r.date for r in registrations),
            max(r.date for r in registrations),
        )
        return [
            r
            for r in registrations
            if (r.date.weekday(), r.start, r.end) in slots
            and not any(c.first <= r.date <= c.last for c in closures)
        ]

    async def _is_occurrence(self, association_id: UUID, day: date, start: time, end: time) -> bool:
        if await self._closures_between(association_id, day, day):
            return False
        return await self.slots.exists(
            association_id=association_id, weekday=day.weekday(), start=start, end=end
        )

    async def _membership_of(self, user: User, association_id: UUID) -> Membership:
        membership = await self.memberships.get_one_or_none(
            user_id=user.id, association_id=association_id
        )
        if membership is None:
            raise NotFoundException("Association not found.")
        return membership

    async def _manager_of(self, user: User, association_id: UUID) -> Membership:
        membership = await self._membership_of(user, association_id)
        if membership.role != "manager":
            raise PermissionDeniedException("Only managers can do this.")
        return membership


def _dates(first: date, last: date) -> list[date]:
    return [first + timedelta(days=n) for n in range((last - first).days + 1)]


async def end_membership(
    clock: Clock, db_session: AsyncSession, association: Association, user_id: UUID
) -> None:
    """R28: the user leaves the association's planning."""
    today = clock.today(association.timezone)
    registrations = RegistrationRepository(session=db_session)
    upcoming = await registrations.list(
        Registration.date >= today,
        Registration.status != "cancelled",
        association_id=association.id,
        user_id=user_id,
    )
    for registration in upcoming:
        registration.status = "cancelled"
        await registrations.update(registration)
    slots = await SlotRepository(session=db_session).list(association_id=association.id)
    await PreferenceRepository(session=db_session).delete_where(
        Preference.slot_id.in_([s.id for s in slots]), user_id=user_id
    )
    await AbsenceRepository(session=db_session).delete_where(
        association_id=association.id, user_id=user_id
    )
    await NoteRepository(session=db_session).delete_where(
        association_id=association.id, user_id=user_id
    )
