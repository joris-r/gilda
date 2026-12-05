# ruff: noqa: RUF001  (times are written with an en dash, as the screens show them)
"""A new or edited absence that covers the user's registrations offers to cancel them, on My
availability; "Yes, cancel them" runs Cancel absence registrations."""

import re
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest

from tests.conftest import clock
from tests.page import buttons_named, dialog_named, parse, text_of
from tests.planning.conftest import (
    GENERIC,
    WEEKDAYS,
    Planning,
    add_absence_of,
    add_absence_on_screen,
    add_slot,
    added_id,
    create_association,
    day_shown,
    edit_absence,
    patched,
    propose,
    sign_up,
    unique_email,
)

UNKNOWN_ID = "00000000-0000-4000-8000-000000000000"

# Wednesday 4 November 2026, noon in Paris.
NOW = datetime(2026, 11, 4, 11, 0, tzinfo=UTC)
TODAY = date(2026, 11, 4)

SHORT_WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
ASKED = re.compile(r"You are registered during this absence: (.*)\. Cancel these registrations\?")


def day(offset: int) -> str:
    """The date `offset` days after Wednesday 4 November 2026."""
    return (TODAY + timedelta(days=offset)).isoformat()


def label(offset: int, start: str = "10:00", end: str = "13:00") -> str:
    """How the confirmation shows a registration `offset` days after 4 November 2026."""
    shown_day = TODAY + timedelta(days=offset)
    weekday = SHORT_WEEKDAYS[shown_day.weekday()]
    month = MONTHS[shown_day.month - 1]
    return f"{weekday} {shown_day.day} {month} {shown_day.year}, {start}–{end}"


@pytest.fixture
def planning(client: Any, new_client: Callable[[], Any]) -> Planning:
    """Alice's association, open every day from 10:00 to 13:00; Bruno and Chloé volunteer in
    it, on Wednesday 4 November 2026 at noon in Paris."""
    clock.move_to(NOW)
    planning = Planning(client, new_client)
    for weekday in WEEKDAYS:
        planning.add_slot(weekday, "10:00", "13:00")
    return planning


def bruno_signs_up(planning: Planning, offset: int, start: str = "10:00") -> dict[str, Any]:
    """Bruno signs up himself, confirmed, from `start` to 13:00, or 09:00 for an earlier start."""
    end = "13:00" if start == "10:00" else "09:00"
    return planning.registered(planning.bruno_client, planning.bruno, day(offset), start, end)


def proposed_to_bruno(planning: Planning, offset: int) -> dict[str, Any]:
    """Alice proposes the occurrence to Bruno."""
    return planning.registered(planning.alice_client, planning.bruno, day(offset), "10:00", "13:00")


def adds(planning: Planning, as_client: Any, first: int, last: int) -> tuple[str, Any]:
    """Submits "Add an absence" from `first` to `last` days after today, signed in on
    `as_client`; returns the absence's id, which no screen shows, and the response."""
    answer: list[Any] = []

    def add() -> None:
        answer.append(add_absence_on_screen(as_client, planning.slug, day(first), day(last)))

    absence_id = added_id("absence", planning.id, add)
    assert GENERIC not in text_of(patched(answer[0]))
    return absence_id, answer[0]


def edits(planning: Planning, as_client: Any, absence_id: str, first: int, last: int) -> Any:
    """Saves "Edit the absence" with dates `first` to `last` days after today."""
    response = edit_absence(as_client, planning.slug, absence_id, day(first), day(last))
    assert GENERIC not in text_of(patched(response))
    return response


def _dialog_names(fragment: str) -> list[str]:
    """The accessible name of each dialog of a piece of HTML, open or not."""
    root = parse(fragment)
    by_id = {e.get("id"): e for e in root.elements(hidden=True) if e.get("id")}
    names = []
    for dialog in root.elements("dialog", hidden=True):
        labelled = by_id.get(dialog.get("aria-labelledby"))
        names.append(dialog.get("aria-label") or (labelled.text if labelled is not None else ""))
    return names


def offered(response: Any) -> list[str] | None:
    """The registrations that the confirmation of the response lists, as it shows them, or None
    when the response holds no confirmation that offers to cancel registrations."""
    found = [m for name in _dialog_names(patched(response)) if (m := ASKED.fullmatch(name))]
    assert len(found) <= 1, found
    return found[0].group(1).split("; ") if found else None


def absences_listed(response: Any) -> list[str]:
    """The absences that the response shows, as the lines of its list of absences."""
    found = [e for e in parse(patched(response)).elements() if e.get("id") == "absences"]
    assert len(found) == 1, found
    return [line.text for line in found[0].elements("li")]


def registered_elsewhere(planning: Planning, offset: int) -> tuple[dict[str, Any], str]:
    """Bruno creates another association, open on the weekday `offset` days after today from
    10:00 to 13:00, and signs up there on that day; returns it and the registration's id."""
    other = create_association(planning.bruno_client, "Repair Café Belleville")
    weekday = WEEKDAYS[(TODAY + timedelta(days=offset)).weekday()]
    add_slot(planning.bruno_client, other, weekday, "10:00", "13:00")
    weeks = {"from": day(offset), "to": day(offset)}

    def register() -> None:
        bruno = planning.bruno_client
        response = propose(
            bruno, other["slug"], planning.bruno["id"], day(offset), "10:00", "13:00", weeks
        )
        assert GENERIC not in text_of(patched(response))

    return other, added_id("registration", other["id"], register)


def yes_cancel_them(as_client: Any, slug: str, absence_id: str, ids: list[str]) -> Any:
    """Clicks "Yes, cancel them" in the confirmation that adding or editing the absence opened,
    which listed the registrations `ids`."""
    return as_client.post(
        f"/association/{slug}/availability/absences/{absence_id}/cancel-registrations",
        json={"registrations": ids},
    )


def shows(planning: Planning, offset: int) -> str:
    """What Alice's Schedule shows on the day `offset` days after 4 November 2026."""
    return day_shown(planning.alice_client, planning.slug, day(offset))


def ids(*registrations: dict[str, Any]) -> list[str]:
    return [registration["id"] for registration in registrations]


class TestAddingAnAbsence:
    # /planning/operations/add-absence/added
    # /planning/ui/my-availability/absence-registrations
    def test_lists_the_registrations_it_covers_by_date_then_start(self, planning: Planning) -> None:
        planning.add_slot(WEEKDAYS[(TODAY + timedelta(days=2)).weekday()], "08:00", "09:00")
        bruno_signs_up(planning, 2)
        proposed_to_bruno(planning, 1)
        bruno_signs_up(planning, 2, "08:00")

        _, response = adds(planning, planning.bruno_client, 1, 3)

        assert offered(response) == [label(1), label(2, "08:00", "09:00"), label(2)]

    # /planning/ui/my-availability/absence-registrations
    # /ui/forms/confirmation
    def test_the_confirmation_asks_with_yes_cancel_them_and_keep_them(
        self, planning: Planning
    ) -> None:
        bruno_signs_up(planning, 1)
        bruno_signs_up(planning, 3)

        _, response = adds(planning, planning.bruno_client, 1, 3)

        question = (
            "You are registered during this absence: "
            f"{label(1)}; {label(3)}. Cancel these registrations?"
        )
        dialog = dialog_named(patched(response), question)
        assert buttons_named(dialog.html, "Yes, cancel them")
        assert buttons_named(dialog.html, "Keep them")

    # /planning/operations/add-absence/added
    # /planning/ui/my-availability/absence-registrations
    # /planning/ui/my-availability/absences
    def test_shows_the_absence_added_with_the_offer(self, planning: Planning) -> None:
        bruno_signs_up(planning, 1)

        _, response = adds(planning, planning.bruno_client, 1, 1)

        assert offered(response) == [label(1)]
        assert absences_listed(response) == ["Thu 5 Nov 2026"]

    # /planning/operations/add-absence/added
    def test_covers_its_first_and_last_dates_and_none_outside(self, planning: Planning) -> None:
        for offset in (1, 2, 4, 5):
            bruno_signs_up(planning, offset)

        _, response = adds(planning, planning.bruno_client, 2, 4)

        assert offered(response) == [label(2), label(4)]

    # /planning/operations/add-absence/added
    def test_leaves_out_cancelled_obsolete_and_other_members_registrations(
        self, planning: Planning
    ) -> None:
        cancelled = bruno_signs_up(planning, 1)
        planning.cancel(planning.bruno_client, cancelled)
        obsolete_slot = planning.add_slot(
            WEEKDAYS[(TODAY + timedelta(days=2)).weekday()], "15:00", "16:00"
        )
        planning.registered(planning.bruno_client, planning.bruno, day(2), "15:00", "16:00")
        planning.delete_slot(obsolete_slot)
        planning.registered(planning.chloe_client, planning.chloe, day(3), "10:00", "13:00")
        bruno_signs_up(planning, 4)

        _, response = adds(planning, planning.bruno_client, 1, 5)

        assert offered(response) == [label(4)]

    # /planning/operations/add-absence/added
    def test_leaves_out_registrations_of_another_association(self, planning: Planning) -> None:
        registered_elsewhere(planning, 1)
        bruno_signs_up(planning, 2)

        _, response = adds(planning, planning.bruno_client, 1, 2)

        assert offered(response) == [label(2)]

    # /planning/operations/add-absence/added
    def test_leaves_out_registrations_dated_before_today(self, planning: Planning) -> None:
        bruno_signs_up(planning, 1)
        bruno_signs_up(planning, 2)
        bruno_signs_up(planning, 3)
        # Two days pass: the first registration is now yesterday's, the second today's.
        clock.shift(timedelta(days=2))

        _, response = adds(planning, planning.bruno_client, 1, 3)

        assert offered(response) == [label(2), label(3)]

    # /planning/operations/add-absence/added
    # /planning/ui/my-availability/absence-registrations
    def test_covering_no_registration_offers_nothing(self, planning: Planning) -> None:
        bruno_signs_up(planning, 1)
        planning.registered(planning.chloe_client, planning.chloe, day(3), "10:00", "13:00")

        _, response = adds(planning, planning.bruno_client, 2, 4)

        assert offered(response) is None
        assert absences_listed(response) == ["Fri 6 Nov 2026 – Sun 8 Nov 2026"]

    # /planning/ui/my-availability/absence-registrations
    # /core/ui/header/language
    def test_in_french(self, planning: Planning) -> None:
        bruno_signs_up(planning, 1)
        bruno_signs_up(planning, 3)
        planning.bruno_client.cookies.set("language", "fr")

        _, response = adds(planning, planning.bruno_client, 1, 3)

        question = (
            "Vous avez des inscriptions pendant cette absence : jeu. 5 nov. 2026, 10:00–13:00; "
            "sam. 7 nov. 2026, 10:00–13:00. Les annuler ?"
        )
        dialog = dialog_named(patched(response), question)
        assert buttons_named(dialog.html, "Oui, les annuler")
        assert buttons_named(dialog.html, "Les garder")


class TestEditingAnAbsence:
    # /planning/operations/edit-absence/edited
    # /planning/ui/my-availability/edit-absence-registrations
    def test_lists_only_the_registrations_it_did_not_cover_before(self, planning: Planning) -> None:
        for offset in (1, 3, 5, 6):
            bruno_signs_up(planning, offset)
        absence_id, _ = adds(planning, planning.bruno_client, 1, 2)

        response = edits(planning, planning.bruno_client, absence_id, 1, 5)

        assert offered(response) == [label(3), label(5)]

    # /planning/operations/edit-absence/edited
    def test_lists_them_by_date_then_start(self, planning: Planning) -> None:
        planning.add_slot(WEEKDAYS[(TODAY + timedelta(days=4)).weekday()], "08:00", "09:00")
        bruno_signs_up(planning, 4)
        proposed_to_bruno(planning, 3)
        bruno_signs_up(planning, 4, "08:00")
        absence_id, _ = adds(planning, planning.bruno_client, 1, 2)

        response = edits(planning, planning.bruno_client, absence_id, 1, 4)

        assert offered(response) == [label(3), label(4, "08:00", "09:00"), label(4)]

    # /planning/operations/edit-absence/edited
    def test_a_registration_made_while_it_covered_its_date_is_not_new(
        self, planning: Planning
    ) -> None:
        absence_id, _ = adds(planning, planning.bruno_client, 1, 3)
        bruno_signs_up(planning, 2)
        bruno_signs_up(planning, 4)

        response = edits(planning, planning.bruno_client, absence_id, 1, 4)

        assert offered(response) == [label(4)]

    # /planning/operations/edit-absence/edited
    # /planning/ui/my-availability/edit-absence-registrations
    # /planning/ui/my-availability/absences
    @pytest.mark.parametrize(("first", "last"), [(1, 2), (2, 2), (4, 4)])
    def test_covering_no_new_registration_offers_nothing(
        self, planning: Planning, first: int, last: int
    ) -> None:
        bruno_signs_up(planning, 2)
        absence_id, _ = adds(planning, planning.bruno_client, 1, 3)

        response = edits(planning, planning.bruno_client, absence_id, first, last)

        assert offered(response) is None
        assert len(absences_listed(response)) == 1

    # /planning/operations/edit-absence/edited
    def test_leaves_out_registrations_dated_before_today(self, planning: Planning) -> None:
        bruno_signs_up(planning, 1)
        bruno_signs_up(planning, 3)
        absence_id, _ = adds(planning, planning.bruno_client, 4, 5)
        # Two days pass: the first registration is now yesterday's.
        clock.shift(timedelta(days=2))

        response = edits(planning, planning.bruno_client, absence_id, 1, 5)

        assert offered(response) == [label(3)]

    # /planning/ui/my-availability/edit-absence-registrations
    def test_asks_as_adding_does(self, planning: Planning) -> None:
        bruno_signs_up(planning, 3)
        absence_id, _ = adds(planning, planning.bruno_client, 1, 2)

        response = edits(planning, planning.bruno_client, absence_id, 1, 3)

        question = (
            f"You are registered during this absence: {label(3)}. Cancel these registrations?"
        )
        dialog = dialog_named(patched(response), question)
        assert buttons_named(dialog.html, "Yes, cancel them")
        assert buttons_named(dialog.html, "Keep them")


class TestCancellingThem:
    # /planning/operations/cancel-absence-registrations/cancelled
    # /planning/ui/my-availability/absence-registrations
    def test_cancels_the_registrations_listed(self, planning: Planning) -> None:
        confirmed = bruno_signs_up(planning, 1)
        proposed = proposed_to_bruno(planning, 2)
        bruno_signs_up(planning, 5)
        absence_id, response = adds(planning, planning.bruno_client, 1, 3)
        assert offered(response) == [label(1), label(2)]

        response = yes_cancel_them(
            planning.bruno_client, planning.slug, absence_id, ids(confirmed, proposed)
        )

        assert GENERIC not in text_of(patched(response))
        assert shows(planning, 1) == "[~~Bruno~~]"
        assert shows(planning, 2) == "[~~Bruno~~]"
        assert shows(planning, 5) == "[Bruno]"

    # /planning/operations/cancel-absence-registrations/cancelled
    def test_cancels_only_the_registrations_given(self, planning: Planning) -> None:
        first = bruno_signs_up(planning, 1)
        absence_id, _ = adds(planning, planning.bruno_client, 1, 3)
        bruno_signs_up(planning, 2)

        response = yes_cancel_them(planning.bruno_client, planning.slug, absence_id, ids(first))

        assert GENERIC not in text_of(patched(response))
        assert shows(planning, 1) == "[~~Bruno~~]"
        assert shows(planning, 2) == "[Bruno]"

    # /planning/operations/cancel-absence-registrations/cancelled
    def test_a_registration_given_that_the_absence_no_longer_covers_stays(
        self, planning: Planning
    ) -> None:
        first = bruno_signs_up(planning, 1)
        second = bruno_signs_up(planning, 2)
        absence_id, _ = adds(planning, planning.bruno_client, 1, 2)
        edits(planning, planning.bruno_client, absence_id, 1, 1)

        response = yes_cancel_them(
            planning.bruno_client, planning.slug, absence_id, ids(first, second)
        )

        assert GENERIC not in text_of(patched(response))
        assert shows(planning, 1) == "[~~Bruno~~]"
        assert shows(planning, 2) == "[Bruno]"

    # /planning/operations/cancel-absence-registrations/cancelled
    def test_a_registration_given_dated_before_today_stays(self, planning: Planning) -> None:
        first = bruno_signs_up(planning, 1)
        second = bruno_signs_up(planning, 2)
        absence_id, _ = adds(planning, planning.bruno_client, 1, 2)
        # Two days pass: the first registration is now yesterday's, the second today's.
        clock.shift(timedelta(days=2))

        response = yes_cancel_them(
            planning.bruno_client, planning.slug, absence_id, ids(first, second)
        )

        assert GENERIC not in text_of(patched(response))
        assert shows(planning, 1) == "[Bruno]"
        assert shows(planning, 2) == "[~~Bruno~~]"

    # /planning/operations/cancel-absence-registrations/cancelled
    def test_a_registration_given_already_cancelled_stays_cancelled(
        self, planning: Planning
    ) -> None:
        first = bruno_signs_up(planning, 1)
        second = bruno_signs_up(planning, 2)
        absence_id, _ = adds(planning, planning.bruno_client, 1, 2)
        planning.cancel(planning.bruno_client, first)

        response = yes_cancel_them(
            planning.bruno_client, planning.slug, absence_id, ids(first, second)
        )

        assert GENERIC not in text_of(patched(response))
        assert shows(planning, 1) == "[~~Bruno~~]"
        assert shows(planning, 2) == "[~~Bruno~~]"

    # /planning/operations/cancel-absence-registrations/member
    def test_a_non_member_cancels_nothing(
        self, planning: Planning, new_client: Callable[[], Any]
    ) -> None:
        registration = bruno_signs_up(planning, 1)
        absence_id, _ = adds(planning, planning.bruno_client, 1, 2)
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))

        yes_cancel_them(other, planning.slug, absence_id, ids(registration))

        assert shows(planning, 1) == "[Bruno]"

    # /planning/operations/cancel-absence-registrations/unknown
    # /ui/errors/generic
    def test_another_members_absence_is_refused(self, planning: Planning) -> None:
        registration = bruno_signs_up(planning, 1)
        absence_id, _ = adds(planning, planning.bruno_client, 1, 2)

        for as_client in (planning.chloe_client, planning.alice_client):
            response = yes_cancel_them(as_client, planning.slug, absence_id, ids(registration))

            assert GENERIC in text_of(patched(response))
        assert shows(planning, 1) == "[Bruno]"

    # /planning/operations/cancel-absence-registrations/unknown
    # /ui/errors/generic
    def test_an_absence_of_another_association_is_refused(self, planning: Planning) -> None:
        registration = bruno_signs_up(planning, 1)
        other = create_association(planning.bruno_client, "Repair Café Belleville")
        absence_id = add_absence_of(planning.bruno_client, other, day(1), day(2))["id"]

        response = yes_cancel_them(
            planning.bruno_client, planning.slug, absence_id, ids(registration)
        )

        assert GENERIC in text_of(patched(response))
        assert shows(planning, 1) == "[Bruno]"

    # /planning/operations/cancel-absence-registrations/unknown
    # /ui/errors/generic
    def test_an_unknown_absence_is_refused(self, planning: Planning) -> None:
        registration = bruno_signs_up(planning, 1)

        response = yes_cancel_them(
            planning.bruno_client, planning.slug, UNKNOWN_ID, ids(registration)
        )

        assert GENERIC in text_of(patched(response))
        assert shows(planning, 1) == "[Bruno]"

    # /planning/operations/cancel-absence-registrations/not-own
    # /ui/errors/generic
    def test_another_members_registration_is_refused_and_cancels_nothing(
        self, planning: Planning
    ) -> None:
        own = bruno_signs_up(planning, 1)
        chloes = planning.registered(
            planning.chloe_client, planning.chloe, day(2), "10:00", "13:00"
        )
        absence_id, _ = adds(planning, planning.bruno_client, 1, 2)

        response = yes_cancel_them(
            planning.bruno_client, planning.slug, absence_id, ids(own, chloes)
        )

        assert GENERIC in text_of(patched(response))
        assert shows(planning, 1) == "[Bruno]"
        assert shows(planning, 2) == "[Chloé]"

    # /planning/operations/cancel-absence-registrations/not-own
    # /ui/errors/generic
    def test_a_registration_that_does_not_exist_is_refused_and_cancels_nothing(
        self, planning: Planning
    ) -> None:
        own = bruno_signs_up(planning, 1)
        absence_id, _ = adds(planning, planning.bruno_client, 1, 2)

        response = yes_cancel_them(
            planning.bruno_client, planning.slug, absence_id, [own["id"], UNKNOWN_ID]
        )

        assert GENERIC in text_of(patched(response))
        assert shows(planning, 1) == "[Bruno]"

    # /planning/operations/cancel-absence-registrations/not-own
    # /ui/errors/generic
    def test_a_registration_of_another_association_is_refused_and_cancels_nothing(
        self, planning: Planning
    ) -> None:
        own = bruno_signs_up(planning, 1)
        other, elsewhere = registered_elsewhere(planning, 2)
        absence_id, _ = adds(planning, planning.bruno_client, 1, 2)

        response = yes_cancel_them(
            planning.bruno_client, planning.slug, absence_id, [own["id"], elsewhere]
        )

        assert GENERIC in text_of(patched(response))
        assert shows(planning, 1) == "[Bruno]"
        assert day_shown(planning.bruno_client, other["slug"], day(2)) == "[Bruno]"
