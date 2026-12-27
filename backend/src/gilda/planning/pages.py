import math
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, cast
from uuid import UUID

import msgspec
from datastar_py.litestar import ServerSentEventGenerator
from datastar_py.sse import DatastarEvent
from litestar import Request, get, post
from litestar.di import NamedDependency
from litestar.exceptions import ClientException, NotFoundException, PermissionDeniedException
from litestar.params import FromPath
from litestar.response import Response, Template
from sqlalchemy.ext.asyncio import AsyncSession

from gilda.clock import clock_of
from gilda.core.models import Association, User
from gilda.core.pages import members_in_order
from gilda.core.schemas import LINE_BREAKS, AssociationDetail
from gilda.core.services import AssociationService, ConflictException
from gilda.core.sessions import find_current_user
from gilda.mailer import Language, site_url
from gilda.planning.schemas import (
    LABEL_MAX,
    AbsenceCreate,
    AbsenceRead,
    ClosureCreate,
    ClosureRead,
    MemberFacts,
    PlanningPeriodData,
    PreferenceValue,
    RegistrationRead,
    ScheduleRead,
    SlotCreate,
    StatusChange,
)
from gilda.planning.services import (
    SCHEDULE_MAX_WEEKS,
    AbsenceOrderException,
    AbsenceOverlapException,
    AbsencePastException,
    DateOrderException,
    DatePastException,
    NoteBlankException,
    NoteLineException,
    NoteLongException,
    PastException,
    PlanningService,
    TakenException,
    TimeOrderException,
    check_absence_dates,
    check_dates,
    check_hours,
    note_text,
)
from gilda.web.actions import READ_ACTION
from gilda.web.answers import DatastarResponse
from gilda.web.leaving import redirect, reload
from gilda.web.ordering import name_key
from gilda.web.rendering import (
    format_day,
    fragment,
    interface_language,
    page,
    read_signals_dict,
    translate,
)

# An action that fails on these shows the generic error.
_REFUSALS = (ClientException, NotFoundException, PermissionDeniedException)
_ABSENCE_MESSAGES = {
    AbsenceOrderException: "availability.absenceOrder",
    AbsencePastException: "availability.absencePast",
    AbsenceOverlapException: "availability.absenceOverlap",
}
_ABSENCE_REFUSALS = tuple(_ABSENCE_MESSAGES)
_NOTE_MESSAGES = {
    NoteBlankException: "availability.noteBlank",
    NoteLineException: "availability.noteLine",
    NoteLongException: "availability.noteLong",
}
_NOTE_REFUSALS = tuple(_NOTE_MESSAGES)
_DATE_MESSAGES = {
    DateOrderException: "slots.dateOrder",
    DatePastException: "slots.datePast",
}
_DATE_REFUSALS = tuple(_DATE_MESSAGES)
_MENU_MESSAGES = {
    TakenException: "schedule.taken",
    PastException: "schedule.past",
}


@get("/association/{slug:str}/slots")
async def slots_page(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> Template:
    user = await find_current_user(request, db_session)
    if user is None:
        return page(request, "sign_in.html", message="")
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
    except NotFoundException:
        return page(request, "association_unknown.html", user=user)
    service = PlanningService(db_session, clock_of(request))
    return page(
        request,
        "slots.html",
        user=user,
        association=association,
        period=await service.get_planning_period(user, association.id),
        closures=await service.list_closures(user, association.id),
        slots=await service.list_slots(user, association.id),
        members=members_in_order(association.members),
        values=await _all_preferences(service, user, association),
        link=await _share_link(service, user, association),
        message="",
    )


async def _all_preferences(
    service: PlanningService, user: User, association: AssociationDetail
) -> dict[tuple[UUID, UUID], str]:
    """Each member's preference on each slot that has one, for Members' preferences."""
    if association.role != "manager":
        return {}
    preferences = await service.list_preferences(user, association.id)
    return {(p.user_id, p.slot_id): p.value for p in preferences}


def _error(request: Request[Any, Any, Any], error_id: str, key: str) -> DatastarResponse:
    """The message of a dialog, which stays open."""
    message = translate(interface_language(request), key)
    return DatastarResponse(
        ServerSentEventGenerator.patch_elements(
            fragment(request, "form_error.html", message=message, error_id=error_id)
        )
    )


def _close(*dialogs: str) -> DatastarEvent:
    """Closes these dialogs, those still in the page."""
    return ServerSentEventGenerator.execute_script(
        " ".join(f"document.getElementById('{dialog}')?.close();" for dialog in dialogs)
    )


def _no_error(request: Request[Any, Any, Any], error_id: str) -> DatastarEvent:
    """Hides the message `error_id` of the page."""
    return ServerSentEventGenerator.patch_elements(
        fragment(request, "form_error.html", message="", error_id=error_id)
    )


async def _slots_done(
    request: Request[Any, Any, Any],
    db_session: AsyncSession,
    user: User,
    slug: str,
    *dialogs: str,
    grid: bool = False,
    more: tuple[DatastarEvent, ...] = (),
) -> DatastarResponse:
    """The end of a change: closes its dialogs, then shows Slots as it now is, and, with `grid`,
    Members' preferences."""
    service = PlanningService(db_session, clock_of(request))
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
    except NotFoundException:
        # Removed meanwhile: the page of the same URL says so.
        return DatastarResponse(reload())
    if association.role != "manager":
        # No longer a manager since the change: the whole page offers less.
        return DatastarResponse(reload())
    slots = await service.list_slots(user, association.id)
    shown = [
        fragment(
            request,
            "slots_period.html",
            association=association,
            period=await service.get_planning_period(user, association.id),
        ),
        fragment(
            request,
            "slots_closures.html",
            association=association,
            closures=await service.list_closures(user, association.id),
        ),
        fragment(request, "slots_list.html", association=association, slots=slots),
        fragment(
            request,
            "slots_share_link_line.html",
            association=association,
            link=await _share_link(service, user, association),
        ),
    ]
    events = [
        _close(*dialogs),
        *(ServerSentEventGenerator.patch_elements(part) for part in shown),
        _no_error(request, "share-link-error"),
    ]
    if grid:
        preferences = fragment(
            request,
            "slots_preferences.html",
            association=association,
            slots=slots,
            members=members_in_order(association.members),
            values=await _all_preferences(service, user, association),
        )
        events += [
            ServerSentEventGenerator.patch_elements(preferences),
            ServerSentEventGenerator.execute_script("gildaPreferencesLoaded()"),
            _no_error(request, "members-preferences-error"),
        ]
    return DatastarResponse([*events, *more])


def _asked(signals: dict[str, Any]) -> SlotCreate:
    asked = msgspec.convert({k: signals.get(k) for k in ("weekday", "start", "end")}, SlotCreate)
    check_hours(asked.start, asked.end)
    return asked


@post("/association/{slug:str}/slots/slots", status_code=200)
async def add_slot(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    try:
        asked = _asked(await read_signals_dict(request))
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        added = await PlanningService(db_session, clock_of(request)).add_slot(
            user, association.id, asked.weekday, asked.start, asked.end
        )
    except TimeOrderException:
        return _error(request, "add-slot-error", "slots.timeOrder")
    except ConflictException:
        return _error(request, "add-slot-error", "slots.slotExists")
    except (msgspec.ValidationError, *_REFUSALS):
        return _error(request, "add-slot-error", "error")
    # The next Add a slot opens with the slot just added.
    following = ServerSentEventGenerator.patch_signals(
        {"_nextWeekday": added.weekday, "_nextStart": added.start, "_nextEnd": added.end}
    )
    return await _slots_done(
        request, db_session, user, slug, "add-slot", grid=True, more=(following,)
    )


def _slot_id(value: str) -> UUID:
    try:
        return UUID(value)
    except ValueError:
        raise NotFoundException("Slot not found.") from None


@post("/association/{slug:str}/slots/slots/{slot_id:str}/edit", status_code=200)
async def edit_slot(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    slot_id: FromPath[str],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "edit-slot-error"
    try:
        asked = _asked(await read_signals_dict(request))
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).edit_slot(
            user, association.id, _slot_id(slot_id), asked.weekday, asked.start, asked.end
        )
    except TimeOrderException:
        return _error(request, error_id, "slots.timeOrder")
    except ConflictException:
        return _error(request, error_id, "slots.slotExists")
    except (msgspec.ValidationError, *_REFUSALS):
        return _error(request, error_id, "error")
    return await _slots_done(request, db_session, user, slug, "edit-slot", grid=True)


@post("/association/{slug:str}/slots/slots/{slot_id:str}/delete", status_code=200)
async def delete_slot(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    slot_id: FromPath[str],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).delete_slot(
            user, association.id, _slot_id(slot_id)
        )
    except _REFUSALS:
        return _error(request, "delete-slot-error", "error")
    return await _slots_done(request, db_session, user, slug, "delete-slot", grid=True)


# Members' preferences


@post("/association/{slug:str}/slots/preferences/{slot_id:str}/{user_id:str}", status_code=200)
async def choose_member_preference(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    slot_id: FromPath[str],
    user_id: FromPath[str],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "members-preferences-error"
    value = (await read_signals_dict(request)).get("value")
    if value not in ("", "preferred", "possible", "unavailable"):
        return _error(request, error_id, "error")
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        if association.role != "manager":
            raise PermissionDeniedException("Only managers set the members' preferences.")
        service = PlanningService(db_session, clock_of(request))
        wanted = _slot_id(slot_id)
        slots = await service.list_slots(user, association.id)
        slot = next((s for s in slots if s.id == wanted), None)
        member = next((m for m in association.members if str(m.user_id) == user_id), None)
        if slot is None or member is None:
            raise NotFoundException("Slot or member not found.")
        if value:
            await service.set_preference(
                user, association.id, slot.id, member.user_id, cast("PreferenceValue", value)
            )
        else:
            await service.delete_preference(user, association.id, slot.id, member.user_id)
    except _REFUSALS:
        return _error(request, error_id, "error")
    return DatastarResponse(
        [
            ServerSentEventGenerator.execute_script(
                f"gildaPreferenceSaved('member-preference-{member.user_id}-{slot.id}', '{value}')"
            ),
            _no_error(request, error_id),
        ]
    )


# Planning period


@post("/association/{slug:str}/slots/period", status_code=200)
async def set_period(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "edit-period-error"
    signals = await read_signals_dict(request)
    try:
        asked = msgspec.convert({k: signals.get(k) for k in ("first", "last")}, PlanningPeriodData)
        check_dates(asked.first, asked.last)
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).set_planning_period(
            user, association.id, asked.first, asked.last
        )
    except DateOrderException:
        return _error(request, error_id, "slots.dateOrder")
    except (msgspec.ValidationError, *_REFUSALS):
        return _error(request, error_id, "error")
    return await _slots_done(request, db_session, user, slug, "edit-period")


@post("/association/{slug:str}/slots/period/clear", status_code=200)
async def clear_period(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).clear_planning_period(
            user, association.id
        )
    except _REFUSALS:
        return _error(request, "clear-period-error", "error")
    return await _slots_done(request, db_session, user, slug, "clear-period")


# Closures


def _asked_closure(signals: dict[str, Any]) -> ClosureCreate:
    """The closure of a dialog; an empty Label means none."""
    asked = msgspec.convert({k: signals.get(k) for k in ("first", "last")}, ClosureCreate)
    check_dates(asked.first, asked.last)
    if "label" not in signals:
        raise msgspec.ValidationError("The label is missing.")
    label = signals["label"]
    if label is not None and not isinstance(label, str):
        raise msgspec.ValidationError("The label must be text.")
    if label is not None and len(label) > LABEL_MAX:
        raise msgspec.ValidationError("The label is too long.")
    if label is not None and any(c in LINE_BREAKS for c in label):
        raise msgspec.ValidationError("The label must be on one line.")
    asked.label = (label or "").strip() or None
    return asked


def _closure_id(value: str) -> UUID:
    try:
        return UUID(value)
    except ValueError:
        raise NotFoundException("Closure not found.") from None


@post("/association/{slug:str}/slots/closures", status_code=200)
async def add_closure(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "add-closure-error"
    try:
        asked = _asked_closure(await read_signals_dict(request))
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).add_closure(
            user, association.id, asked.first, asked.last, asked.label
        )
    except _DATE_REFUSALS as refusal:
        return _error(request, error_id, _DATE_MESSAGES[type(refusal)])
    except (msgspec.ValidationError, *_REFUSALS):
        return _error(request, error_id, "error")
    return await _slots_done(request, db_session, user, slug, "add-closure")


@post("/association/{slug:str}/slots/closures/{closure_id:str}/edit", status_code=200)
async def edit_closure(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    closure_id: FromPath[str],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "edit-closure-error"
    try:
        asked = _asked_closure(await read_signals_dict(request))
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).edit_closure(
            user, association.id, _closure_id(closure_id), asked.first, asked.last, asked.label
        )
    except _DATE_REFUSALS as refusal:
        return _error(request, error_id, _DATE_MESSAGES[type(refusal)])
    except (msgspec.ValidationError, *_REFUSALS):
        return _error(request, error_id, "error")
    return await _slots_done(request, db_session, user, slug, "edit-closure")


@post("/association/{slug:str}/slots/closures/{closure_id:str}/delete", status_code=200)
async def delete_closure(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    closure_id: FromPath[str],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).delete_closure(
            user, association.id, _closure_id(closure_id)
        )
    except _REFUSALS:
        return _error(request, "delete-closure-error", "error")
    return await _slots_done(request, db_session, user, slug, "delete-closure")


# Share link


async def _share_link(service: PlanningService, user: User, association: AssociationDetail) -> str:
    """The URL of the association's share link for Share link, empty when there is none or the
    user is no manager."""
    if association.role != "manager":
        return ""
    token = await service.get_share_link(user, association.id)
    return "" if token is None else site_url(f"/shared/{token}")


_NO_COPY = ServerSentEventGenerator.patch_signals({"_copy": ""})
"""The message of the last Copy leaves once the link changed."""


@post("/association/{slug:str}/slots/share-link", status_code=200)
async def create_share_link(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    replaces = (await read_signals_dict(request)).get("replace") is True
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).create_share_link(user, association.id)
    except _REFUSALS:
        error_id = "replace-share-link-error" if replaces else "share-link-error"
        return _error(request, error_id, "error")
    return await _slots_done(
        request, db_session, user, slug, "replace-share-link", more=(_NO_COPY,)
    )


@post("/association/{slug:str}/slots/share-link/revoke", status_code=200)
async def revoke_share_link(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).revoke_share_link(user, association.id)
    except _REFUSALS:
        return _error(request, "revoke-share-link-error", "error")
    return await _slots_done(request, db_session, user, slug, "revoke-share-link", more=(_NO_COPY,))


# My availability


async def _own_preferences(
    service: PlanningService, user: User, association_id: UUID
) -> dict[UUID, str]:
    """The user's own preference on each slot that has one."""
    preferences = await service.list_preferences(user, association_id)
    return {p.slot_id: p.value for p in preferences if p.user_id == user.id}


@get("/association/{slug:str}/availability")
async def availability_page(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> Template:
    user = await find_current_user(request, db_session)
    if user is None:
        return page(request, "sign_in.html", message="")
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
    except NotFoundException:
        return page(request, "association_unknown.html", user=user)
    service = PlanningService(db_session, clock_of(request))
    return page(
        request,
        "availability.html",
        user=user,
        association=association,
        slots=await service.list_slots(user, association.id),
        values=await _own_preferences(service, user, association.id),
        absences=await _upcoming_absences(service, user, association),
        note=(await service.get_note(user, association.id)).text,
    )


@post("/association/{slug:str}/availability/preferences/{slot_id:str}", status_code=200)
async def choose_preference(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    slot_id: FromPath[str],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "preferences-error"
    value = (await read_signals_dict(request)).get("value")
    if value not in ("", "preferred", "possible", "unavailable"):
        return _error(request, error_id, "error")
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        service = PlanningService(db_session, clock_of(request))
        wanted = _slot_id(slot_id)
        slots = await service.list_slots(user, association.id)
        slot = next((s for s in slots if s.id == wanted), None)
        if slot is None:
            raise NotFoundException("Slot not found.")
        if value:
            await service.set_preference(
                user, association.id, slot.id, user.id, cast("PreferenceValue", value)
            )
        else:
            await service.delete_preference(user, association.id, slot.id, user.id)
    except _REFUSALS:
        return _error(request, error_id, "error")
    return DatastarResponse(
        [
            ServerSentEventGenerator.execute_script(
                f"gildaPreferenceSaved('preference-{slot.id}', '{value}')"
            ),
            _no_error(request, error_id),
        ]
    )


# My availability: Absences


async def _upcoming_absences(
    service: PlanningService, user: User, association: AssociationDetail
) -> list[AbsenceRead]:
    """The user's own absences, from those ending today on, by first date."""
    today = service.clock.today(association.timezone)
    absences = await service.list_absences(user, association.id)
    return [a for a in absences if a.last >= today]


async def _availability_done(
    request: Request[Any, Any, Any],
    db_session: AsyncSession,
    user: User,
    slug: str,
    dialog: str,
    covered: list[RegistrationRead] | None = None,
) -> DatastarResponse:
    """The end of a change: closes its dialog, then shows the absences and the note as they now
    are; with `covered`, registrations of the user that an absence covers, asks whether to cancel
    them."""
    service = PlanningService(db_session, clock_of(request))
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
    except NotFoundException:
        # Removed meanwhile: the page of the same URL says so.
        return DatastarResponse(reload())
    absences = await _upcoming_absences(service, user, association)
    note = (await service.get_note(user, association.id)).text
    events = [
        _close(dialog),
        ServerSentEventGenerator.patch_elements(
            fragment(request, "availability_absences.html", absences=absences)
        ),
        ServerSentEventGenerator.patch_elements(
            fragment(request, "availability_note.html", note=note)
        ),
        ServerSentEventGenerator.patch_signals({"_note": note}),
        _no_error(request, "preferences-error"),
    ]
    if covered:
        language = interface_language(request)
        listed = "; ".join(
            f"{format_day(language, r.date)}, {r.start}–{r.end}"  # noqa: RUF001
            for r in covered
        )
        asked = fragment(
            request,
            "availability_absence_registrations.html",
            association=association,
            registration_ids=[str(r.id) for r in covered],
            question=translate(
                language, "availability.askCancelRegistrations", registrations=listed
            ),
        )
        events += [
            ServerSentEventGenerator.patch_elements(asked),
            ServerSentEventGenerator.execute_script(
                "document.getElementById('absence-registrations').showModal()"
            ),
        ]
    return DatastarResponse(events)


class _AskedCancel(msgspec.Struct):
    registrations: list[UUID]


def _asked_absence(signals: dict[str, Any]) -> AbsenceCreate:
    asked = msgspec.convert({k: signals.get(k) for k in ("first", "last")}, AbsenceCreate)
    check_absence_dates(asked.first, asked.last)
    return asked


def _absence_id(value: str) -> UUID:
    try:
        return UUID(value)
    except ValueError:
        raise NotFoundException("Absence not found.") from None


@post("/association/{slug:str}/availability/absences", status_code=200)
async def add_absence(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "add-absence-error"
    try:
        asked = _asked_absence(await read_signals_dict(request))
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        _, covered = await PlanningService(db_session, clock_of(request)).add_absence(
            user, association.id, asked.first, asked.last
        )
    except _ABSENCE_REFUSALS as refusal:
        return _error(request, error_id, _ABSENCE_MESSAGES[type(refusal)])
    except (msgspec.ValidationError, *_REFUSALS):
        return _error(request, error_id, "error")
    return await _availability_done(request, db_session, user, slug, "add-absence", covered)


@post("/association/{slug:str}/availability/absences/{absence_id:str}/edit", status_code=200)
async def edit_absence(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    absence_id: FromPath[str],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "edit-absence-error"
    try:
        asked = _asked_absence(await read_signals_dict(request))
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        _, covered = await PlanningService(db_session, clock_of(request)).edit_absence(
            user, association.id, _absence_id(absence_id), asked.first, asked.last
        )
    except _ABSENCE_REFUSALS as refusal:
        return _error(request, error_id, _ABSENCE_MESSAGES[type(refusal)])
    except (msgspec.ValidationError, *_REFUSALS):
        return _error(request, error_id, "error")
    return await _availability_done(request, db_session, user, slug, "edit-absence", covered)


@post("/association/{slug:str}/availability/cancel-registrations", status_code=200)
async def cancel_registrations(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "absence-registrations-error"
    signals = await read_signals_dict(request)
    try:
        asked = msgspec.convert({"registrations": signals.get("registrations")}, _AskedCancel)
    except msgspec.ValidationError:
        return _error(request, error_id, "error")
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).cancel_registrations(
            user, association.id, set(asked.registrations)
        )
    except _REFUSALS:
        return _error(request, error_id, "error")
    return DatastarResponse(_close("absence-registrations"))


@post("/association/{slug:str}/availability/absences/{absence_id:str}/delete", status_code=200)
async def delete_absence(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    absence_id: FromPath[str],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).delete_absence(
            user, association.id, _absence_id(absence_id)
        )
    except _REFUSALS:
        return _error(request, "delete-absence-error", "error")
    return await _availability_done(request, db_session, user, slug, "delete-absence")


# My availability: Note for the managers


@post("/association/{slug:str}/availability/note", status_code=200)
async def save_note(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "edit-note-error"
    text = (await read_signals_dict(request)).get("text")
    if not isinstance(text, str):
        return _error(request, error_id, "error")
    try:
        text = note_text(text)
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).set_note(user, association.id, text)
    except _NOTE_REFUSALS as refusal:
        return _error(request, error_id, _NOTE_MESSAGES[type(refusal)])
    except _REFUSALS:
        return _error(request, error_id, "error")
    return await _availability_done(request, db_session, user, slug, "edit-note")


@post("/association/{slug:str}/availability/note/delete", status_code=200)
async def delete_note(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).delete_note(user, association.id)
    except _REFUSALS:
        return _error(request, "delete-note-error", "error")
    return await _availability_done(request, db_session, user, slug, "delete-note")


# Schedule

# "More weeks" adds this many weeks, fewer to reach SCHEDULE_MAX_WEEKS.
_MORE_WEEKS = 4


@dataclass
class _Item:
    """An occurrence, or an obsolete registration placed like one."""

    date: date
    start: str
    end: str
    name: str | None
    status: str
    obsolete: bool
    mine: bool
    # The text of the absence icon of the viewer's own occurrence, or "".
    absent: str = ""
    lane: int = 0
    lanes: int = 1
    top: float = 0
    bottom: float = 0

    @property
    def times(self) -> str:
        return f"{_short_clock(self.start)}–{_short_clock(self.end)}"  # noqa: RUF001


@dataclass
class _Day:
    date: date
    items: list[_Item]
    closures: list[ClosureRead]
    past: bool
    within: bool
    after: bool

    @property
    def lanes(self) -> int:
        return max([1, *(item.lanes for item in self.items)])

    @property
    def closed(self) -> bool:
        return bool(self.closures)

    @property
    def closure_labels(self) -> list[str]:
        """The labels of the closures covering the day, by first date, each once."""
        ordered = sorted(self.closures, key=lambda closure: closure.first)
        return list(dict.fromkeys(c.label for c in ordered if c.label))


@dataclass
class _Week:
    monday: date
    days: list[_Day]
    index: int = 0
    today: bool = False
    starts: bool = False
    ends: bool = False
    lines: dict[str, int] = field(default_factory=dict)

    @property
    def number(self) -> int:
        return self.monday.isocalendar().week

    # On a narrow screen the weeks lay out their titles, days and lines as one column, in the
    # order these give: a week's title, its days, and in the gap before each day, or after the
    # last, the lines that sit there.
    @property
    def _base(self) -> int:
        return 100 * (self.index + 1)

    @property
    def title_order(self) -> int:
        return self._base

    def day_order(self, n: int) -> int:
        return self._base + 15 + 10 * n

    def line_order(self, kind: str) -> int:
        return self._base + 10 + self.lines[kind]

    def place_lines(self, today: date, period: PlanningPeriodData | None) -> None:
        """The narrow order of the week's lines: each in the gap before a day, or after the last,
        lines in the same gap by date, Today first among equal dates."""
        dates = [day.date for day in self.days]
        placed: list[tuple[int, date, int, str]] = []
        if self.today:
            gap = next((n for n, d in enumerate(dates) if d >= today), len(dates))
            placed.append((gap, today, 0, "today"))
        if self.starts and period is not None:
            gap = next((n for n, d in enumerate(dates) if d >= period.first), len(dates))
            placed.append((gap, period.first, 1, "start"))
        if self.ends and period is not None:
            gap = next((n + 1 for n in reversed(range(len(dates))) if dates[n] <= period.last), 0)
            placed.append((gap, period.last, 1, "end"))
        placed.sort()
        for rank, (gap, _, _, kind) in enumerate(placed):
            self.lines[kind] = 10 * gap + rank


@dataclass
class _Weeks:
    """What the weeks of the Schedule show, from `first`, a Monday, to `last`, a Sunday."""

    first: date
    last: date
    today: date
    period: PlanningPeriodData | None
    weeks: list[_Week] = field(default_factory=list)
    columns: int = 0
    first_hour: int = 0
    hours: int = 1
    empty: bool = True

    @property
    def more(self) -> bool:
        """Whether "More weeks" shows: while the weeks are fewer than the most it may hold."""
        return (self.last - self.first).days + 1 < SCHEDULE_MAX_WEEKS * 7

    @property
    def ticks(self) -> list[dict[str, Any]]:
        return [
            {
                "hour": self.first_hour + n,
                "p": round(n / self.hours, 4),
                "minor": self.hours > 6 and n % 2 == 1,
            }
            for n in range(self.hours + 1)
        ]


def _minutes(clock: str) -> int:
    hours, minutes = clock.split(":")
    return int(hours) * 60 + int(minutes)


def _short_clock(clock: str) -> str:
    """A time as the Schedule names it, e.g. "10" for 10:00 and "10:30"."""
    hours, minutes = clock.split(":")
    return str(int(hours)) if minutes == "00" else f"{int(hours)}:{minutes}"


def _with_lanes(items: list[_Item]) -> list[_Item]:
    """A day's items by start, each in a lane, so that those that overlap sit side by side."""
    items.sort(key=lambda item: (_minutes(item.start), _minutes(item.end)))
    cluster: list[_Item] = []
    cluster_end = 0
    lane_ends: list[int] = []
    for item in [*items, None]:
        if item is None or _minutes(item.start) >= cluster_end:
            for member in cluster:
                member.lanes = len(lane_ends)
            cluster, lane_ends = [], []
            if item is None:
                break
        free = [n for n, lane_end in enumerate(lane_ends) if lane_end <= _minutes(item.start)]
        if free:
            item.lane = free[0]
            lane_ends[item.lane] = _minutes(item.end)
        else:
            item.lane = len(lane_ends)
            lane_ends.append(_minutes(item.end))
        cluster.append(item)
        cluster_end = max(cluster_end, _minutes(item.end))
    return items


@dataclass
class _Absent:
    """An absence of the viewer's, with the text of its icon."""

    first: date
    last: date
    text: str


async def _own_absences(
    request: Request[Any, Any, Any],
    service: PlanningService,
    user: User,
    association: AssociationDetail,
) -> list[_Absent]:
    """The user's absences in the association, for the icon of their own occurrences."""
    language = interface_language(request)
    return [
        _Absent(a.first, a.last, _absent_text(language, a.first, a.last))
        for a in await service.list_absences(user, association.id)
    ]


def _weeks_view(
    schedule: ScheduleRead,
    period: PlanningPeriodData | None,
    today: date,
    viewer: UUID | None,
    absences: list[_Absent] | None = None,
) -> _Weeks:
    """The weeks of `schedule`; those of `viewer`'s registrations that stand out are marked as
    theirs, none on a Shared schedule, where `viewer` is None; those of their occurrences that one
    of `absences` covers carry its text."""
    first = schedule.from_ - timedelta(days=schedule.from_.weekday())
    last = schedule.to + timedelta(days=6 - schedule.to.weekday())
    view = _Weeks(first=first, last=last, today=today, period=period)
    by_date: dict[date, list[_Item]] = {}
    for occurrence in schedule.occurrences:
        registration = occurrence.registration
        mine = (
            registration is not None
            and registration.user_id == viewer
            and registration.status != "cancelled"
        )
        covering = [a for a in absences or [] if a.first <= occurrence.date <= a.last]
        by_date.setdefault(occurrence.date, []).append(
            _Item(
                date=occurrence.date,
                start=occurrence.start,
                end=occurrence.end,
                name=registration.name if registration else None,
                status=registration.status if registration else "free",
                obsolete=False,
                mine=mine,
                absent=covering[0].text if mine and covering else "",
            )
        )
    for obsolete in schedule.obsolete:
        by_date.setdefault(obsolete.date, []).append(
            _Item(
                date=obsolete.date,
                start=obsolete.start,
                end=obsolete.end,
                name=obsolete.name,
                status=obsolete.status,
                obsolete=True,
                mine=obsolete.user_id == viewer,
            )
        )
    items = [item for day in by_date.values() for item in _with_lanes(day)]
    view.empty = not items
    if items:
        view.first_hour = min(_minutes(item.start) for item in items) // 60
        last_hour = math.ceil(max(_minutes(item.end) for item in items) / 60)
        view.hours = max(1, last_hour - view.first_hour)
        span = view.hours * 60
        for item in items:
            item.top = round((_minutes(item.start) - view.first_hour * 60) / span, 4)
            item.bottom = round((_minutes(item.end) - view.first_hour * 60) / span, 4)
    closed = set(schedule.closed_days)
    columns = sorted({item.date.weekday() for item in items} | {day.weekday() for day in closed})
    view.columns = len(columns)
    monday = first
    while monday <= last:
        # With no occurrence, only the weeks that hold a closed day show.
        if view.empty and not any(monday <= day <= monday + timedelta(days=6) for day in closed):
            monday += timedelta(weeks=1)
            continue
        days = []
        for column in columns:
            day = monday + timedelta(days=column)
            days.append(
                _Day(
                    date=day,
                    items=by_date.get(day, []),
                    closures=[c for c in schedule.closures if c.first <= day <= c.last],
                    past=day < today,
                    within=period is not None and period.first <= day <= period.last,
                    after=period is not None and day > period.last,
                )
            )
        sunday = monday + timedelta(days=6)
        week = _Week(
            monday=monday,
            days=days,
            index=len(view.weeks),
            today=monday <= today <= sunday,
            starts=period is not None and monday <= period.first <= sunday,
            ends=period is not None and monday <= period.last <= sunday,
        )
        week.place_lines(today, period)
        view.weeks.append(week)
        monday += timedelta(weeks=1)
    return view


def _today(request: Request[Any, Any, Any], association: AssociationDetail | Association) -> date:
    return clock_of(request).today(association.timezone)


@get("/association/{slug:str}")
async def schedule_page(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> Template:
    user = await find_current_user(request, db_session)
    if user is None:
        return page(request, "sign_in.html", message="")
    try:
        association = await AssociationService(db_session).detail_by_slug(user, slug)
    except NotFoundException:
        return page(request, "association_unknown.html", user=user)
    service = PlanningService(db_session, clock_of(request))
    schedule = await service.schedule(user, association.id, None)
    period = await service.get_planning_period(user, association.id)
    return page(
        request,
        "schedule.html",
        user=user,
        association=association,
        view=_weeks_view(
            schedule,
            period,
            _today(request, association),
            user.id,
            await _own_absences(request, service, user, association),
        ),
    )


def _shown_range(signals: dict[str, Any]) -> tuple[date, date]:
    """The weeks the Schedule shows, from their first Monday to their last Sunday."""
    first, last = signals.get("from"), signals.get("to")
    if not isinstance(first, str) or not isinstance(last, str):
        raise ClientException("Give the weeks shown.")
    try:
        first_day, last_day = date.fromisoformat(first), date.fromisoformat(last)
    except ValueError as error:
        raise ClientException("Give the weeks shown as dates.") from error
    if last_day < first_day or (last_day - first_day).days >= SCHEDULE_MAX_WEEKS * 7:
        raise ClientException("Give a range of weeks.")
    return first_day, last_day


def _more_weeks_end(monday: date, last: date) -> date:
    """The last day once "More weeks" adds its weeks after `last`, to the weeks from `monday`."""
    return min(
        last + timedelta(days=6 - last.weekday(), weeks=_MORE_WEEKS),
        monday + timedelta(weeks=SCHEDULE_MAX_WEEKS, days=-1),
    )


@post("/association/{slug:str}/weeks", status_code=200)
async def more_weeks(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "weeks-error"
    try:
        first, last = _shown_range(await read_signals_dict(request))
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        service = PlanningService(db_session, clock_of(request))
        first -= timedelta(days=first.weekday())
        last = _more_weeks_end(first, last)
        schedule = await service.schedule(user, association.id, (first, last))
        period = await service.get_planning_period(user, association.id)
    except _REFUSALS:
        return _error(request, error_id, "error")
    shown = fragment(
        request,
        "schedule_weeks.html",
        association=association,
        view=_weeks_view(
            schedule,
            period,
            _today(request, association),
            user.id,
            await _own_absences(request, service, user, association),
        ),
    )
    return DatastarResponse(ServerSentEventGenerator.patch_elements(shown))


def _query_range(request: Request[Any, Any, Any]) -> dict[str, Any]:
    return {key: request.query_params.get(key) for key in ("from", "to")}


@get("/association/{slug:str}/weeks-again", opt=READ_ACTION)
async def weeks_again(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> Response[str]:
    """The weeks from `from` to `to` as they now are, for a Schedule shown again once today
    changes: 401 when signed out, any other failure a plain status."""
    user = await find_current_user(request, db_session)
    if user is None:
        return Response("", status_code=401)
    try:
        first, last = _shown_range(_query_range(request))
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        service = PlanningService(db_session, clock_of(request))
        schedule = await service.schedule(user, association.id, (first, last))
        period = await service.get_planning_period(user, association.id)
    except NotFoundException:
        return Response("", status_code=404)
    except PermissionDeniedException:
        return Response("", status_code=403)
    except ClientException:
        return Response("", status_code=400)
    shown = fragment(
        request,
        "schedule_weeks.html",
        association=association,
        view=_weeks_view(
            schedule,
            period,
            _today(request, association),
            user.id,
            await _own_absences(request, service, user, association),
        ),
    )
    return Response(shown, media_type="text/html")


# Shared schedule, read with a share link's token, signed in or not.


@get("/shared/{token:str}")
async def shared_schedule_page(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], token: FromPath[str]
) -> Template:
    try:
        association, schedule, period = await PlanningService(db_session, clock_of(request)).shared(
            token, None
        )
    except NotFoundException:
        return page(request, "shared_invalid.html")
    return page(
        request,
        "shared_schedule.html",
        association=association,
        token=token,
        view=_weeks_view(schedule, period, _today(request, association), None),
    )


def _gone(request: Request[Any, Any, Any]) -> DatastarResponse:
    """The Shared schedule of a link that is no longer valid, as that link opens."""
    shown = fragment(request, "shared_gone.html")
    return DatastarResponse(
        [
            ServerSentEventGenerator.patch_elements(shown),
            reload(),
        ]
    )


@get("/shared/{token:str}/weeks-again", opt=READ_ACTION)
async def shared_weeks_again(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], token: FromPath[str]
) -> Response[str]:
    """The weeks from `from` to `to` as they now are, for a Shared schedule shown again once
    today changes: 404 when the link is no longer valid, any other failure a plain status."""
    try:
        first, last = _shown_range(_query_range(request))
        association, schedule, period = await PlanningService(db_session, clock_of(request)).shared(
            token, (first, last)
        )
    except NotFoundException:
        return Response("", status_code=404)
    except ClientException:
        return Response("", status_code=400)
    shown = fragment(
        request,
        "schedule_weeks.html",
        association=association,
        shared=token,
        view=_weeks_view(schedule, period, _today(request, association), None),
    )
    return Response(shown, media_type="text/html")


@post("/shared/{token:str}/weeks", status_code=200)
async def shared_more_weeks(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], token: FromPath[str]
) -> DatastarResponse:
    try:
        first, last = _shown_range(await read_signals_dict(request))
        first -= timedelta(days=first.weekday())
        last = _more_weeks_end(first, last)
        association, schedule, period = await PlanningService(db_session, clock_of(request)).shared(
            token, (first, last)
        )
    except NotFoundException:
        return _gone(request)
    except _REFUSALS:
        return _error(request, "weeks-error", "error")
    shown = fragment(
        request,
        "schedule_weeks.html",
        association=association,
        shared=token,
        view=_weeks_view(schedule, period, _today(request, association), None),
    )
    return DatastarResponse(ServerSentEventGenerator.patch_elements(shown))


# The Schedule's menu, opened on an occurrence or an obsolete registration.

_CLOCK = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


@dataclass
class _Name:
    """A member's display name in the manager's menu, which proposes the occurrence to them."""

    user_id: UUID
    name: str
    count: int | None
    preference: PreferenceValue | None
    # The text of the absence icon, or "" when the member is not absent.
    absence: str
    # The text of the note icon, or "".
    note: str

    @property
    def look(self) -> str:
        if self.absence:
            return "absent"
        return f"preference-{self.preference}" if self.preference else ""


@dataclass
class _Menu:
    """What the menu of an occurrence or an obsolete registration offers the user."""

    date: date
    start: str
    end: str
    registration_id: UUID | None = None
    sign_up: bool = False
    confirm: bool = False
    cancel: bool = False
    # A volunteer may take over the registration of another member.
    take_over: bool = False
    # The member whose registration the occurrence holds, when it is not cancelled.
    taken_by: UUID | None = None
    taken_by_name: str = ""
    names: list[_Name] = field(default_factory=list)

    @property
    def times(self) -> str:
        return f"{_short_clock(self.start)}–{_short_clock(self.end)}"  # noqa: RUF001


def _asked_occurrence(signals: dict[str, Any]) -> tuple[date, str, str]:
    day, start, end = signals.get("date"), signals.get("start"), signals.get("end")
    if not all(isinstance(value, str) for value in (day, start, end)):
        raise ClientException("Give the occurrence's date, start and end.")
    if not _CLOCK.match(cast(str, start)) or not _CLOCK.match(cast(str, end)):
        raise ClientException("Give the occurrence's times as HH:MM.")
    try:
        return date.fromisoformat(cast(str, day)), cast(str, start), cast(str, end)
    except ValueError as error:
        raise ClientException("Give the occurrence's date as a date.") from error


def _menu_of(schedule: ScheduleRead, user: User, manages: bool, asked: _Menu) -> _Menu:
    """The menu of the occurrence or obsolete registration `asked` names, without its names."""
    for occurrence in schedule.occurrences:
        if (occurrence.start, occurrence.end) != (asked.start, asked.end):
            continue
        registration = occurrence.registration
        if registration is None or registration.status == "cancelled":
            asked.sign_up = True
            return asked
        allowed = manages or registration.user_id == user.id
        asked.taken_by = registration.user_id
        asked.registration_id = registration.id
        asked.confirm = allowed and registration.status == "proposed"
        asked.cancel = allowed
        asked.take_over = not allowed
        return asked
    for obsolete in schedule.obsolete:
        if (obsolete.start, obsolete.end) == (asked.start, asked.end):
            asked.registration_id = obsolete.id
            asked.cancel = manages or obsolete.user_id == user.id
            return asked
    raise NotFoundException("No occurrence at this time.")


def _absent_text(language: Language, first: date, last: date) -> str:
    """The text of the absence icon of an absence from `first` to `last`."""
    if first == last:
        return translate(language, "schedule.absentOn", date=format_day(language, first))
    return translate(
        language,
        "schedule.absentFrom",
        first=format_day(language, first),
        last=format_day(language, last),
    )


_PREFERENCE_ORDER: dict[PreferenceValue | None, int] = {
    "preferred": 0,
    "possible": 1,
    None: 2,
    "unavailable": 3,
}


def _names(
    language: Language, association: AssociationDetail, facts: list[MemberFacts]
) -> list[_Name]:
    """The members' names of the manager's menu, sorted by R27."""
    display_names = {m.user_id: m.name for m in association.members}
    names = []
    for fact in facts:
        absence = ""
        if fact.absence is not None:
            absence = _absent_text(language, fact.absence.first, fact.absence.last)
        names.append(
            _Name(
                user_id=fact.user_id,
                name=display_names.get(fact.user_id, ""),
                count=fact.count,
                preference=fact.preference,
                absence=absence,
                note=fact.note,
            )
        )
    return sorted(
        names,
        key=lambda n: (
            bool(n.absence),
            0 if n.absence else _PREFERENCE_ORDER[n.preference],
            n.count or 0,
            name_key(n.name),
        ),
    )


async def _weeks_event(
    request: Request[Any, Any, Any],
    service: PlanningService,
    user: User,
    association: AssociationDetail,
    first: date,
    last: date,
) -> DatastarEvent:
    """The weeks from `first` to `last` as they now are."""
    schedule = await service.schedule(user, association.id, (first, last))
    period = await service.get_planning_period(user, association.id)
    shown = fragment(
        request,
        "schedule_weeks.html",
        association=association,
        view=_weeks_view(
            schedule,
            period,
            _today(request, association),
            user.id,
            await _own_absences(request, service, user, association),
        ),
    )
    return ServerSentEventGenerator.patch_elements(shown)


_CLOSE_CONFIRMATIONS = (
    "document.querySelectorAll('#occurrence-menu dialog[open]').forEach((d) => d.close())"
)
_CLOSE_MENU = f"{_CLOSE_CONFIRMATIONS}; document.getElementById('occurrence-menu').hidePopover()"


async def _menu_done(
    request: Request[Any, Any, Any],
    service: PlanningService,
    user: User,
    association: AssociationDetail,
    first: date,
    last: date,
) -> DatastarResponse:
    """The end of a change: closes the menu and its confirmation, then shows the weeks from
    `first` to `last` as they now are."""
    return DatastarResponse(
        [
            ServerSentEventGenerator.execute_script(_CLOSE_MENU),
            await _weeks_event(request, service, user, association, first, last),
        ]
    )


async def _menu_again(
    request: Request[Any, Any, Any],
    service: PlanningService,
    user: User,
    association: AssociationDetail,
    asked: _Menu,
    first: date,
    last: date,
    key: str,
) -> DatastarResponse:
    """A try refused as the menu was out of date: closes the confirmation, then shows the menu as
    it now is, with the message `key`, and the weeks from `first` to `last`."""
    if key == "schedule.past":
        menu = _menu_message(request, asked, key)
    else:
        message = translate(interface_language(request), key)
        menu, _ = await _load_menu(request, service, user, association, asked, first, last, message)
    return DatastarResponse(
        [
            ServerSentEventGenerator.execute_script(_CLOSE_CONFIRMATIONS),
            menu,
            await _weeks_event(request, service, user, association, first, last),
        ]
    )


def _menu_message(request: Request[Any, Any, Any], asked: _Menu | None, key: str) -> DatastarEvent:
    """The menu with its title and a message only."""
    message = translate(interface_language(request), key)
    body = fragment(request, "schedule_menu.html", menu=None, asked=asked, message=message)
    return ServerSentEventGenerator.patch_elements(body)


async def _load_menu(
    request: Request[Any, Any, Any],
    service: PlanningService,
    user: User,
    association: AssociationDetail,
    asked: _Menu,
    first: date,
    last: date,
    message: str = "",
) -> tuple[DatastarEvent, bool]:
    """Fills `asked` and gives the event that shows its menu as it now is, with `message`; or its
    title and "This day is past."; or its title and the generic error. Also whether the day is
    past, the weeks shown being then out of date."""
    try:
        if asked.date < _today(request, association):
            return _menu_message(request, asked, "schedule.past"), True
        schedule = await service.schedule(user, association.id, (asked.date, asked.date))
        manages = association.role == "manager"
        menu = _menu_of(schedule, user, manages, asked)
        if manages and (menu.sign_up or menu.taken_by is not None):
            facts = await service.member_facts(
                user, association.id, asked.date, asked.start, asked.end
            )
            facts = [f for f in facts if f.user_id != menu.taken_by]
            menu.names = _names(interface_language(request), association, facts)
        if menu.taken_by is not None:
            menu.taken_by_name = next(
                (m.name for m in association.members if m.user_id == menu.taken_by), ""
            )
    except _REFUSALS:
        return _menu_message(request, asked, "error"), False
    weeks = {"from": first.isoformat(), "to": last.isoformat()}
    context = {
        "association": association,
        "menu": menu,
        "weeks": weeks,
        "message": message,
        "user_id": user.id,
    }
    shown = fragment(request, "schedule_menu.html", **context)
    if menu.cancel:
        shown += fragment(request, "schedule_cancel.html", **context)
    return ServerSentEventGenerator.patch_elements(shown), False


@post("/association/{slug:str}/menu", status_code=200)
async def occurrence_menu(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    asked: _Menu | None = None
    try:
        signals = await read_signals_dict(request)
        day, start, end = _asked_occurrence(signals)
        asked = _Menu(date=day, start=start, end=end)
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        service = PlanningService(db_session, clock_of(request))
        if "from" in signals or "to" in signals:
            first, last = _shown_range(signals)
        else:
            opened = await service.schedule(user, association.id, None)
            first, last = opened.from_, opened.to
    except _REFUSALS:
        return DatastarResponse(_menu_message(request, asked, "error"))
    menu, past = await _load_menu(request, service, user, association, asked, first, last)
    if not past:
        return DatastarResponse(menu)
    weeks = await _weeks_event(request, service, user, association, first, last)
    return DatastarResponse([menu, weeks])


@post("/association/{slug:str}/sign-up", status_code=200)
async def schedule_sign_up(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    try:
        signals = await read_signals_dict(request)
        day, start, end = _asked_occurrence(signals)
        first, last = _shown_range(signals)
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        service = PlanningService(db_session, clock_of(request))
        await service.register(user, association.id, user.id, day, start, end)
    except (TakenException, PastException) as refusal:
        asked = _Menu(date=day, start=start, end=end)
        key = _MENU_MESSAGES[type(refusal)]
        return await _menu_again(request, service, user, association, asked, first, last, key)
    except _REFUSALS:
        return _error(request, "menu-error", "error")
    return await _menu_done(request, service, user, association, first, last)


@post("/association/{slug:str}/propose", status_code=200)
async def schedule_propose(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "menu-error"
    try:
        signals = await read_signals_dict(request)
        day, start, end = _asked_occurrence(signals)
        first, last = _shown_range(signals)
        if "replacing" in signals:
            error_id = f"move-error-{signals.get('user_id')}"
        try:
            user_id = UUID(signals.get("user_id"))
            replacing = signals.get("replacing")
            replaced = None if replacing is None else UUID(replacing)
        except (TypeError, ValueError, AttributeError) as error:
            raise ClientException("Give the member's user_id.") from error
        if replaced is not None and signals.get("take_over") is True:
            error_id = "take-over-error"
        elif replaced is not None:
            error_id = f"move-error-{user_id}"
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        service = PlanningService(db_session, clock_of(request))
        await service.register(user, association.id, user_id, day, start, end, replaced)
    except (TakenException, PastException) as refusal:
        asked = _Menu(date=day, start=start, end=end)
        key = _MENU_MESSAGES[type(refusal)]
        return await _menu_again(request, service, user, association, asked, first, last, key)
    except _REFUSALS:
        return _error(request, error_id, "error")
    return await _menu_done(request, service, user, association, first, last)


async def _status_changed(
    request: Request[Any, Any, Any],
    db_session: AsyncSession,
    slug: str,
    registration_id: str,
    status: StatusChange,
) -> DatastarResponse:
    """Confirms or cancels a registration (R7), then shows the weeks shown as they now are."""
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    error_id = "menu-error" if status == "confirmed" else "cancel-registration-error"
    try:
        first, last = _shown_range(await read_signals_dict(request))
        try:
            registration = UUID(registration_id)
        except ValueError as error:
            raise NotFoundException("Registration not found.") from error
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        service = PlanningService(db_session, clock_of(request))
        await service.change_status(user, association.id, registration, status)
    except PastException as past:
        given = cast("RegistrationRead", past.registration)
        asked = _Menu(date=given.date, start=given.start, end=given.end)
        return await _menu_again(
            request, service, user, association, asked, first, last, "schedule.past"
        )
    except _REFUSALS:
        return _error(request, error_id, "error")
    return await _menu_done(request, service, user, association, first, last)


@post("/association/{slug:str}/registrations/{registration_id:str}/confirm", status_code=200)
async def confirm_registration(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    registration_id: FromPath[str],
) -> DatastarResponse:
    return await _status_changed(request, db_session, slug, registration_id, "confirmed")


@post("/association/{slug:str}/registrations/{registration_id:str}/cancel", status_code=200)
async def cancel_registration(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    registration_id: FromPath[str],
) -> DatastarResponse:
    return await _status_changed(request, db_session, slug, registration_id, "cancelled")
