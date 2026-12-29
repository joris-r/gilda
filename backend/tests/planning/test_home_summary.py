# ruff: noqa: RUF001  (times and ranges are written with an en dash, and lines end with a chevron)
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest

from tests.conftest import clock
from tests.core.conftest import Listed, leaves, listed, my_associations_listed, patched
from tests.page import Element, collapsed, current_tabs, header_path, links_named, parse, part
from tests.planning.conftest import (
    GENERIC,
    WEEKDAYS,
    Planning,
    add_absence,
    add_absence_of,
    add_slot,
    create_association,
    shown_text,
    sign_up,
    sign_up_for,
    unique_email,
)
from tests.planning.conftest import set_period as set_period_on_screen

NAME = "Jardin partagé des Lilas"
UNKNOWN_ID = "00000000-0000-4000-8000-000000000000"

# Wednesday 4 November 2026, 10:00 in Paris.
NOW = datetime(2026, 11, 4, 9, 0, tzinfo=UTC)
TODAY = date(2026, 11, 4)

SHORT_WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
NO_LONGER = ": this slot no longer takes place."
PROPOSED = ": proposed to you, confirm or cancel it."
NO_UPCOMING = "No upcoming registration until "
# Without a planning period reaching further, the last date of the Schedule's default range:
# six weeks from Monday 26 October 2026, Sunday 6 December 2026.
SIX_WEEKS = 32


def day(offset: int) -> str:
    """The date `offset` days after today."""
    return (TODAY + timedelta(days=offset)).isoformat()


def label(offset: int, start: str = "10:00", end: str = "13:00") -> str:
    """How a registration `offset` days after today shows its date and times."""
    shown_day = TODAY + timedelta(days=offset)
    weekday = SHORT_WEEKDAYS[shown_day.weekday()]
    month = MONTHS[shown_day.month - 1]
    return f"{weekday} {shown_day.day} {month} {shown_day.year}, {start}–{end}"


def date_label(offset: int) -> str:
    """How the date `offset` days after today shows, e.g. the horizon."""
    return label(offset).split(",")[0]


def confirmed_line(offset: int, start: str = "10:00", end: str = "13:00") -> str:
    return f"{label(offset, start, end)} Bruno ›"


def proposed_line(offset: int) -> str:
    return f"{label(offset)} Bruno ?{PROPOSED} ›"


def obsolete_line(offset: int, start: str = "10:00", end: str = "13:00") -> str:
    return f"{label(offset, start, end)} Bruno{NO_LONGER} OK ›"


@pytest.fixture
def planning(client: Any, new_client: Callable[[], Any]) -> Planning:
    """Alice's association, open every day from 10:00 to 13:00; Bruno volunteers in it, on
    Wednesday 4 November 2026."""
    clock.move_to(NOW)
    planning = Planning(client, new_client)
    for weekday in WEEKDAYS:
        planning.add_slot(weekday, "10:00", "13:00")
    return planning


def set_period(planning: Planning, first: int, last: int) -> None:
    """Alice sets the planning period from `first` to `last` days after today."""
    planning.set_period(day(first), day(last))


def entry(as_client: Any, name: str = NAME) -> Listed:
    """The association named `name` as My associations lists it."""
    found = [item for item in my_associations_listed(as_client) if item.name == name]
    assert len(found) == 1, found
    return found[0]


def bruno_lines(planning: Planning) -> list[str]:
    return entry(planning.bruno_client).lines


def bruno_rows(planning: Planning) -> list[str]:
    """Bruno's registrations, with "Later" where it shows among them."""
    return entry(planning.bruno_client).rows


def upcoming(planning: Planning) -> list[str]:
    return [line for line in bruno_lines(planning) if NO_LONGER not in line]


def obsolete(planning: Planning) -> list[str]:
    return [line for line in bruno_lines(planning) if NO_LONGER in line]


def confirmed(planning: Planning, offset: int, start: str = "10:00", end: str = "13:00") -> Any:
    """Bruno signs up himself."""
    return planning.registered(planning.bruno_client, planning.bruno, day(offset), start, end)


def proposed(planning: Planning, offset: int) -> Any:
    """Alice proposes the occurrence to Bruno."""
    return planning.registered(planning.alice_client, planning.bruno, day(offset), "10:00", "13:00")


def slot_on(offset: int, planning: Planning, start: str, end: str) -> dict[str, Any]:
    """Adds a slot on the weekday `offset` days after today."""
    weekday = WEEKDAYS[(TODAY + timedelta(days=offset)).weekday()]
    return planning.add_slot(weekday, start, end)


def reminds(planning: Planning) -> bool:
    return "No registration yet for the planning period" in entry(planning.bruno_client).text


def ok_on_summary(as_client: Any, slug: str, registration_id: str) -> Any:
    """Clicks "OK" on an obsolete registration on My associations."""
    return as_client.post(f"/association/{slug}/summary/{registration_id}/cancel", json={})


def association_item(page: str, name: str = NAME) -> Element:
    """The item of My associations that lists the association named `name`."""
    for item in parse(part(page, "main")).outermost("li"):
        links = list(item.elements("a"))
        if links and links[0].text == name:
            return item
    raise AssertionError(f"{name} is not listed")


def registrations_of(page: str, name: str = NAME) -> list[Element]:
    """The registrations that My associations shows under the association named `name`."""
    return association_item(page, name).outermost("li")


def other_user(new_client: Callable[[], Any]) -> Any:
    """Zoé, signed in on her own client, who is not a member."""
    other = new_client()
    sign_up(other, "Zoé", unique_email("Zoe"))
    return other


class TestMyAssociations:
    # /home/ui/page-my-associations/soon
    # /home/ui/page-my-associations/later
    # /home/ui/page-my-associations/obsolete
    # /home/ui/page-my-associations/acknowledge
    # /home/ui/page-my-associations/proposed
    # /home/ui/page-my-associations/registration
    # /home/ui/page-my-associations/until
    # /home/ui/page-my-associations/no-registration
    # /home/ui/page-my-associations/choose
    # /home/ui/page-my-associations/no-upcoming
    # /home/ui/page-my-associations/dates
    def test_example(self, planning: Planning) -> None:
        set_period(planning, -2, 21)
        confirmed(planning, 1)
        proposed(planning, 10)
        confirmed(planning, 8)
        planning.add_closure(day(8), day(8))
        repair = create_association(planning.bruno_client, "Repair Café Belleville")
        text = shown_text(
            set_period_on_screen(planning.bruno_client, repair["slug"], day(-2), day(21))
        )
        assert GENERIC not in text, text
        create_association(planning.bruno_client, "Atelier vélo")

        jardin = entry(planning.bruno_client)
        assert jardin.rows == [confirmed_line(1), "Later", obsolete_line(8), proposed_line(10)]
        assert "Until Sun 6 Dec 2026" in jardin.text
        assert "No upcoming registration" not in jardin.text
        assert "No registration yet" not in jardin.text

        repair_cafe = entry(planning.bruno_client, "Repair Café Belleville")
        assert repair_cafe.lines == []
        assert "No registration yet for the planning period, 2–25 Nov 2026." in repair_cafe.text
        assert "Choose your slots" in repair_cafe.text
        assert "No upcoming registration" not in repair_cafe.text
        assert "Until" not in repair_cafe.text

        atelier = entry(planning.bruno_client, "Atelier vélo")
        assert atelier.lines == []
        assert "No upcoming registration until Sun 6 Dec 2026." in atelier.text
        assert "Choose your slots" not in atelier.text
        assert "Until" not in atelier.text

    # /home/ui/page-my-associations/soon
    # /home/ui/page-my-associations/later
    # /home/ui/page-my-associations/obsolete
    # /home/ui/page-my-associations/acknowledge
    # /home/ui/page-my-associations/proposed
    # /home/ui/page-my-associations/until
    # /home/ui/page-my-associations/no-registration
    # /home/ui/page-my-associations/choose
    # /home/ui/page-my-associations/no-upcoming
    # /core/ui/component-header/language-change
    def test_in_french(self, planning: Planning) -> None:
        confirmed(planning, 1)
        proposed(planning, 10)
        confirmed(planning, 8)
        planning.add_closure(day(8), day(8))
        repair = create_association(planning.bruno_client, "Repair Café Belleville")
        text = shown_text(
            set_period_on_screen(planning.bruno_client, repair["slug"], day(-2), day(21))
        )
        assert GENERIC not in text, text
        create_association(planning.bruno_client, "Atelier vélo")
        planning.bruno_client.cookies.set("language", "fr")

        jardin = entry(planning.bruno_client)
        assert jardin.rows == [
            "jeu. 5 nov. 2026, 10:00–13:00 Bruno ›",
            "Plus tard",
            "jeu. 12 nov. 2026, 10:00–13:00 Bruno : ce créneau n'a plus lieu. OK ›",
            "sam. 14 nov. 2026, 10:00–13:00 Bruno ? : proposé, à confirmer ou annuler. ›",
        ]
        assert "Jusqu'au dim. 6 déc. 2026" in jardin.text
        repair_cafe = entry(planning.bruno_client, "Repair Café Belleville").text
        assert "Aucune inscription pour la période de planning, 2–25 nov. 2026." in repair_cafe
        assert "Choisir mes créneaux" in repair_cafe
        atelier = entry(planning.bruno_client, "Atelier vélo").text
        assert "Aucune inscription à venir jusqu'au dim. 6 déc. 2026." in atelier

    # /home/operations/list-my-associations/upcoming
    # /home/operations/list-my-associations/obsolete
    # /home/ui/page-my-associations/no-upcoming
    def test_shows_only_the_signed_in_users_registrations(self, planning: Planning) -> None:
        planning.registered(planning.chloe_client, planning.chloe, day(2), "10:00", "13:00")
        planning.registered(planning.alice_client, planning.chloe, day(3), "10:00", "13:00")
        planning.add_closure(day(3), day(3))

        assert bruno_lines(planning) == []
        assert NO_UPCOMING in entry(planning.bruno_client).text

    # /home/ui/page-my-associations/soon
    # /home/ui/page-my-associations/registration
    def test_a_confirmed_registration_has_no_mark_and_no_action(self, planning: Planning) -> None:
        confirmed(planning, 1)

        assert bruno_lines(planning) == [confirmed_line(1)]

    def test_escapes_the_display_name(self, client: Any, new_client: Callable[[], Any]) -> None:
        clock.move_to(NOW)
        sign_up(client, "<b>Alice</b>", unique_email("Alice"))
        association = create_association(client)
        add_slot(client, association, WEEKDAYS[TODAY.weekday()], "10:00", "13:00")
        in_a_week = day(7)
        weeks = {"from": in_a_week, "to": in_a_week}
        text = shown_text(
            sign_up_for(client, association["slug"], in_a_week, "10:00", "13:00", weeks)
        )
        assert GENERIC not in text, text

        page = client.get("/").text

        # Raw: the escaping shows only in the markup.
        assert "<b>Alice</b>" not in page
        assert entry(client).lines[0].endswith(" <b>Alice</b> ›")


class TestSoonAndLater:
    # /home/ui/page-my-associations/soon
    def test_the_next_seven_days_obsolete_and_upcoming_together_by_date_then_start(
        self, planning: Planning
    ) -> None:
        early = slot_on(3, planning, "08:00", "09:00")
        late = slot_on(3, planning, "14:00", "16:00")
        confirmed(planning, 1)
        proposed(planning, 2)
        confirmed(planning, 3, "08:00", "09:00")
        confirmed(planning, 3)
        confirmed(planning, 3, "14:00", "16:00")
        planning.add_closure(day(1), day(1))
        planning.delete_slot(early)
        planning.delete_slot(late)

        assert bruno_rows(planning) == [
            obsolete_line(1),
            proposed_line(2),
            obsolete_line(3, "08:00", "09:00"),
            confirmed_line(3),
            obsolete_line(3, "14:00", "16:00"),
        ]

    # /home/ui/page-my-associations/soon
    # /home/ui/page-my-associations/later
    def test_six_days_after_today_comes_first_seven_days_after_is_later(
        self, planning: Planning
    ) -> None:
        confirmed(planning, 7)
        confirmed(planning, 6)
        confirmed(planning, 0)

        assert bruno_rows(planning) == [
            confirmed_line(0),
            confirmed_line(6),
            "Later",
            confirmed_line(7),
        ]

    # /home/ui/page-my-associations/later
    def test_the_later_ones_obsolete_and_upcoming_together_by_date_then_start(
        self, planning: Planning
    ) -> None:
        late = slot_on(10, planning, "14:00", "16:00")
        confirmed(planning, 1)
        proposed(planning, 9)
        confirmed(planning, 8)
        confirmed(planning, 10, "14:00", "16:00")
        confirmed(planning, 10)
        planning.add_closure(day(8), day(8))
        planning.delete_slot(late)

        assert bruno_rows(planning) == [
            confirmed_line(1),
            "Later",
            obsolete_line(8),
            proposed_line(9),
            confirmed_line(10),
            obsolete_line(10, "14:00", "16:00"),
        ]

    # /home/ui/page-my-associations/later
    def test_with_only_later_ones_later_comes_first(self, planning: Planning) -> None:
        proposed(planning, 7)

        assert bruno_rows(planning) == ["Later", proposed_line(7)]

    # /home/ui/page-my-associations/later
    # /home/ui/page-my-associations/obsolete
    def test_an_obsolete_one_alone_is_later_too(self, planning: Planning) -> None:
        confirmed(planning, 8)
        planning.add_closure(day(8), day(8))

        assert bruno_rows(planning) == ["Later", obsolete_line(8)]

    # /home/ui/page-my-associations/soon
    # /home/ui/page-my-associations/later
    def test_without_later_ones_no_later(self, planning: Planning) -> None:
        confirmed(planning, 6)
        confirmed(planning, 5)
        planning.add_closure(day(5), day(5))

        listed_entry = entry(planning.bruno_client)
        assert listed_entry.rows == [obsolete_line(5), confirmed_line(6)]
        assert "Later" not in listed_entry.text

    # /home/ui/page-my-associations/soon
    # /home/ui/page-my-associations/later
    def test_a_later_one_comes_first_once_within_six_days_of_today(
        self, planning: Planning
    ) -> None:
        confirmed(planning, 1)
        confirmed(planning, 8)
        assert bruno_rows(planning) == [confirmed_line(1), "Later", confirmed_line(8)]

        # Thursday 5 November, at noon in Paris.
        clock.move_to(datetime(2026, 11, 5, 11, 0, tzinfo=UTC))

        assert bruno_rows(planning) == [confirmed_line(1), "Later", confirmed_line(8)]

        # Friday 6 November, at noon in Paris: the registration of 12 November is six days
        # after today.
        clock.move_to(datetime(2026, 11, 6, 11, 0, tzinfo=UTC))

        assert bruno_rows(planning) == [confirmed_line(8)]


class TestObsolete:
    # /home/operations/list-my-associations/obsolete
    # /planning/model/registration/obsolete
    def test_a_removed_slot_makes_its_registrations_obsolete(self, planning: Planning) -> None:
        slot = slot_on(2, planning, "14:00", "16:00")
        confirmed(planning, 2, "14:00", "16:00")
        planning.delete_slot(slot)

        assert obsolete(planning) == [obsolete_line(2, "14:00", "16:00")]

    # /home/operations/list-my-associations/obsolete
    # /home/operations/list-my-associations/upcoming
    # /planning/model/registration/obsolete
    def test_a_closure_makes_its_registrations_obsolete(self, planning: Planning) -> None:
        confirmed(planning, 3)
        proposed(planning, 4)
        confirmed(planning, 6)
        planning.add_closure(day(3), day(4))

        assert obsolete(planning) == [obsolete_line(3), obsolete_line(4)]
        assert upcoming(planning) == [confirmed_line(6)]

    # /home/ui/page-my-associations/obsolete
    # /home/ui/page-my-associations/acknowledge
    # /home/ui/page-my-associations/proposed
    # /home/operations/list-my-associations/upcoming
    def test_a_proposed_one_shows_only_its_obsolete_note_and_ok(self, planning: Planning) -> None:
        proposed(planning, 4)
        planning.add_closure(day(4), day(4))

        assert bruno_lines(planning) == [obsolete_line(4)]

    # /home/operations/list-my-associations/obsolete
    # /planning/model/registration/obsolete
    def test_an_edited_slot_makes_its_registrations_obsolete(self, planning: Planning) -> None:
        slot = slot_on(2, planning, "14:00", "16:00")
        confirmed(planning, 2, "14:00", "16:00")
        planning.edit_slot(slot, slot["weekday"], "15:00", "17:00")

        assert obsolete(planning) == [obsolete_line(2, "14:00", "16:00")]

    # /home/operations/list-my-associations/obsolete
    # /home/operations/list-my-associations/horizon
    def test_up_to_the_horizon(self, planning: Planning) -> None:
        confirmed(planning, SIX_WEEKS)
        confirmed(planning, SIX_WEEKS + 1)
        planning.add_closure(day(SIX_WEEKS), day(SIX_WEEKS + 1))

        assert obsolete(planning) == [obsolete_line(SIX_WEEKS)]

    # /home/operations/list-my-associations/obsolete
    # /home/operations/list-my-associations/horizon
    def test_up_to_the_horizon_a_planning_period_extends(self, planning: Planning) -> None:
        # Monday 14 December: the default range then ends on Sunday 27 December.
        set_period(planning, 5, 40)
        confirmed(planning, 53)
        confirmed(planning, 54)
        planning.add_closure(day(53), day(54))

        assert obsolete(planning) == [obsolete_line(53)]

    # /home/operations/list-my-associations/obsolete
    def test_sorted_by_date_then_start(self, planning: Planning) -> None:
        slot_on(2, planning, "08:00", "09:00")
        confirmed(planning, 2)
        proposed(planning, 1)
        confirmed(planning, 2, "08:00", "09:00")
        planning.add_closure(day(1), day(2))

        assert obsolete(planning) == [
            obsolete_line(1),
            obsolete_line(2, "08:00", "09:00"),
            obsolete_line(2),
        ]

    # /home/operations/list-my-associations/obsolete
    def test_today_is_included_and_earlier_dates_are_not(self, planning: Planning) -> None:
        confirmed(planning, 1)
        confirmed(planning, 2)
        planning.add_closure(day(1), day(2))

        clock.shift(timedelta(days=2))

        assert obsolete(planning) == [obsolete_line(2)]

    # /home/operations/list-my-associations/obsolete
    # /planning/model/registration/obsolete
    # /home/ui/page-my-associations/no-upcoming
    def test_cancelled_registrations_are_not_listed(self, planning: Planning) -> None:
        registration = confirmed(planning, 2)
        planning.add_closure(day(2), day(2))
        planning.cancel(planning.bruno_client, registration)

        assert bruno_lines(planning) == []
        assert NO_UPCOMING in entry(planning.bruno_client).text

    # /home/operations/list-my-associations/obsolete
    def test_only_the_signed_in_users_registrations(self, planning: Planning) -> None:
        planning.registered(planning.chloe_client, planning.chloe, day(2), "10:00", "13:00")
        planning.add_closure(day(2), day(2))

        assert bruno_lines(planning) == []
        assert NO_UPCOMING in entry(planning.bruno_client).text

    # /home/ui/page-my-associations/no-upcoming
    def test_with_only_obsolete_ones_no_upcoming_registration(self, planning: Planning) -> None:
        confirmed(planning, 2)
        planning.add_closure(day(2), day(2))

        assert NO_UPCOMING in entry(planning.bruno_client).text


class TestUpcoming:
    # /home/operations/list-my-associations/upcoming
    def test_obsolete_registrations_are_not_upcoming(self, planning: Planning) -> None:
        slot = slot_on(2, planning, "14:00", "16:00")
        confirmed(planning, 2, "14:00", "16:00")
        planning.delete_slot(slot)

        assert upcoming(planning) == []
        assert obsolete(planning) == [obsolete_line(2, "14:00", "16:00")]

    # /home/operations/list-my-associations/upcoming
    # /home/ui/page-my-associations/no-upcoming
    def test_cancelled_registrations_are_not_shown(self, planning: Planning) -> None:
        registration = confirmed(planning, 2)
        planning.cancel(planning.bruno_client, registration)

        assert bruno_lines(planning) == []
        assert NO_UPCOMING in entry(planning.bruno_client).text

    # /home/operations/list-my-associations/upcoming
    def test_sorted_by_date_then_start(self, planning: Planning) -> None:
        slot_on(2, planning, "08:00", "09:00")
        confirmed(planning, 2)
        proposed(planning, 1)
        confirmed(planning, 2, "08:00", "09:00")

        assert upcoming(planning) == [
            proposed_line(1),
            confirmed_line(2, "08:00", "09:00"),
            confirmed_line(2),
        ]

    # /home/operations/list-my-associations/upcoming
    def test_today_is_included(self, planning: Planning) -> None:
        confirmed(planning, 0)
        proposed(planning, 1)

        assert upcoming(planning) == [confirmed_line(0), proposed_line(1)]

    # /home/operations/list-my-associations/upcoming
    def test_registrations_before_today_are_not_shown(self, planning: Planning) -> None:
        confirmed(planning, 1)
        proposed(planning, 2)
        confirmed(planning, 3)

        clock.shift(timedelta(days=3))

        assert upcoming(planning) == [confirmed_line(3)]

    # /home/operations/list-my-associations/upcoming
    # /home/operations/list-my-associations/horizon
    def test_without_period_up_to_six_weeks_from_the_monday_before_last(
        self, planning: Planning
    ) -> None:
        proposed(planning, SIX_WEEKS - 1)
        confirmed(planning, SIX_WEEKS)
        proposed(planning, SIX_WEEKS + 1)
        confirmed(planning, SIX_WEEKS + 2)

        assert upcoming(planning) == [proposed_line(SIX_WEEKS - 1), confirmed_line(SIX_WEEKS)]

    # /home/operations/list-my-associations/upcoming
    # /home/operations/list-my-associations/horizon
    @pytest.mark.parametrize(
        ("last", "horizon"),
        [
            # Monday 14 December: up to the Sunday of the following week, 27 December.
            (40, 53),
            # Sunday 13 December: up to the following Sunday, 20 December.
            (39, 46),
        ],
    )
    def test_up_to_the_end_of_the_week_after_the_periods_last_date(
        self, planning: Planning, last: int, horizon: int
    ) -> None:
        set_period(planning, 5, last)
        proposed(planning, horizon - 1)
        confirmed(planning, horizon)
        proposed(planning, horizon + 1)
        confirmed(planning, horizon + 2)

        assert upcoming(planning) == [proposed_line(horizon - 1), confirmed_line(horizon)]

    # /home/operations/list-my-associations/upcoming
    # /home/operations/list-my-associations/horizon
    @pytest.mark.parametrize(("first", "last"), [(0, 10), (-5, 0), (-10, -1)])
    def test_a_period_ending_sooner_does_not_shorten_the_six_weeks(
        self, planning: Planning, first: int, last: int
    ) -> None:
        set_period(planning, first, last)
        confirmed(planning, SIX_WEEKS)
        confirmed(planning, SIX_WEEKS + 1)

        assert upcoming(planning) == [confirmed_line(SIX_WEEKS)]

    # /home/operations/list-my-associations/upcoming
    # /home/ui/page-my-associations/no-upcoming
    # /home/ui/page-my-associations/until
    def test_with_only_later_ones_no_upcoming_registration_until_the_horizon(
        self, planning: Planning
    ) -> None:
        confirmed(planning, SIX_WEEKS + 1)
        proposed(planning, SIX_WEEKS + 2)

        listed_entry = entry(planning.bruno_client)
        assert listed_entry.lines == []
        assert "No upcoming registration until Sun 6 Dec 2026." in listed_entry.text
        assert "Until" not in listed_entry.text


class TestHorizon:
    # /home/ui/page-my-associations/until
    # /home/operations/list-my-associations/listed
    def test_until_the_horizon_after_the_upcoming_registrations(self, planning: Planning) -> None:
        confirmed(planning, 1)

        listed_entry = entry(planning.bruno_client)
        until = f"Until {date_label(SIX_WEEKS)}"
        assert until in listed_entry.text
        assert "No upcoming registration" not in listed_entry.text
        whole = collapsed(association_item(planning.bruno_client.get("/").text).text)
        assert whole.index(confirmed_line(1)) < whole.index(until), whole

    # /home/ui/page-my-associations/until
    # /home/ui/page-my-associations/no-upcoming
    def test_with_only_obsolete_ones_no_until(self, planning: Planning) -> None:
        confirmed(planning, 2)
        planning.add_closure(day(2), day(2))

        listed_entry = entry(planning.bruno_client)
        assert listed_entry.lines == [obsolete_line(2)]
        assert "Until" not in listed_entry.text
        assert "No upcoming registration until Sun 6 Dec 2026." in listed_entry.text
        whole = collapsed(association_item(planning.bruno_client.get("/").text).text)
        assert whole.index(obsolete_line(2)) < whole.index(NO_UPCOMING), whole

    # /home/ui/page-my-associations/no-upcoming
    # /home/operations/list-my-associations/horizon
    def test_no_upcoming_registration_until_a_horizon_a_planning_period_extends(
        self, planning: Planning
    ) -> None:
        set_period(planning, 1, 40)
        confirmed(planning, 1)

        # Saturday 7 November, at noon in Paris: the registration is past and still counts in
        # the period.
        clock.move_to(datetime(2026, 11, 7, 11, 0, tzinfo=UTC))

        listed_entry = entry(planning.bruno_client)
        assert listed_entry.lines == []
        assert "No upcoming registration until Sun 27 Dec 2026." in listed_entry.text

    # /home/operations/list-my-associations/horizon
    def test_the_horizon_follows_today(self, planning: Planning) -> None:
        # Monday 9 November, at noon in Paris: six weeks from Monday 2 November.
        clock.move_to(datetime(2026, 11, 9, 11, 0, tzinfo=UTC))

        text = entry(planning.bruno_client).text
        assert "No upcoming registration until Sun 13 Dec 2026." in text

    # /home/ui/page-my-associations/until
    # /home/operations/list-my-associations/horizon
    def test_each_association_has_its_own_horizon(self, planning: Planning) -> None:
        set_period(planning, 1, 40)
        confirmed(planning, 1)
        create_association(planning.bruno_client, "Atelier vélo")

        assert "Until Sun 27 Dec 2026" in entry(planning.bruno_client).text
        atelier = entry(planning.bruno_client, "Atelier vélo").text
        assert "No upcoming registration until Sun 6 Dec 2026." in atelier


class TestProposed:
    # /home/ui/page-my-associations/proposed
    # /home/ui/page-my-associations/registration
    def test_a_proposed_registration_has_its_note_and_no_action(self, planning: Planning) -> None:
        proposed(planning, 1)

        assert bruno_lines(planning) == [proposed_line(1)]
        page = planning.bruno_client.get("/").text
        registration = registrations_of(page)[0]
        assert [b.text for b in registration.elements("button")] == []


class TestNoRegistrationYet:
    # /home/ui/page-my-associations/no-registration
    # /home/ui/page-my-associations/no-upcoming
    def test_reminds_when_the_user_has_no_registration_in_the_period(
        self, planning: Planning
    ) -> None:
        set_period(planning, 2, 25)

        assert reminds(planning)
        assert "No upcoming registration" not in entry(planning.bruno_client).text

    # /home/ui/page-my-associations/no-registration
    # /home/operations/list-my-associations/period
    # /home/operations/list-my-associations/upcoming
    def test_reminds_alongside_registrations_outside_the_period(self, planning: Planning) -> None:
        set_period(planning, 2, 10)
        confirmed(planning, 1)
        proposed(planning, 26)

        assert reminds(planning)
        assert upcoming(planning) == [confirmed_line(1), proposed_line(26)]

    # /home/ui/page-my-associations/no-registration
    # /home/ui/page-my-associations/soon
    # /home/ui/page-my-associations/later
    # /home/ui/page-my-associations/until
    def test_the_reminder_comes_first_above_the_registrations(self, planning: Planning) -> None:
        set_period(planning, 2, 10)
        confirmed(planning, 1)
        confirmed(planning, 26)

        shown = association_item(planning.bruno_client.get("/").text).text
        reminder = shown.index("No registration yet for the planning period")
        assert reminder < shown.index(label(1)) < shown.index("Later") < shown.index(label(26))
        assert shown.index(label(26)) < shown.index("Until ")

    # /home/ui/page-my-associations/no-registration
    # /home/operations/list-my-associations/period
    # /planning/model/registration/active
    @pytest.mark.parametrize("offset", [2, 4, 6])
    @pytest.mark.parametrize("register", [confirmed, proposed])
    def test_a_confirmed_or_proposed_one_within_the_period_both_dates_included(
        self, planning: Planning, offset: int, register: Callable[[Planning, int], Any]
    ) -> None:
        set_period(planning, 2, 6)
        register(planning, offset)

        assert not reminds(planning)
        assert len(bruno_lines(planning)) == 1

    # /home/ui/page-my-associations/no-registration
    # /home/operations/list-my-associations/period
    # /planning/model/registration/active
    def test_a_cancelled_one_does_not_count(self, planning: Planning) -> None:
        set_period(planning, 2, 6)
        planning.cancel(planning.bruno_client, confirmed(planning, 3))

        assert reminds(planning)

    # /home/ui/page-my-associations/no-registration
    # /home/operations/list-my-associations/period
    # /planning/model/registration/active
    def test_an_obsolete_one_does_not_count(self, planning: Planning) -> None:
        set_period(planning, 0, 10)
        slot = slot_on(2, planning, "14:00", "16:00")
        confirmed(planning, 2, "14:00", "16:00")
        planning.delete_slot(slot)

        assert reminds(planning)

    # /home/ui/page-my-associations/no-registration
    # /home/operations/list-my-associations/period
    def test_another_members_registration_does_not_count(self, planning: Planning) -> None:
        set_period(planning, 0, 10)
        planning.registered(planning.chloe_client, planning.chloe, day(2), "10:00", "13:00")

        assert reminds(planning)

    # /home/ui/page-my-associations/no-registration
    # /home/operations/list-my-associations/period
    # /home/ui/page-my-associations/no-upcoming
    def test_registrations_of_the_period_before_today_count(self, planning: Planning) -> None:
        set_period(planning, 1, 10)
        confirmed(planning, 1)

        clock.shift(timedelta(days=3))

        assert not reminds(planning)
        assert NO_UPCOMING in entry(planning.bruno_client).text

    # /home/ui/page-my-associations/no-registration
    def test_a_period_ending_today_reminds(self, planning: Planning) -> None:
        set_period(planning, -5, 0)

        assert reminds(planning)

    # /home/ui/page-my-associations/no-registration
    # /home/ui/page-my-associations/no-upcoming
    def test_a_period_ended_no_longer_reminds(self, planning: Planning) -> None:
        set_period(planning, -5, -1)

        assert not reminds(planning)
        assert NO_UPCOMING in entry(planning.bruno_client).text

    # /home/ui/page-my-associations/no-registration
    # /core/model/association/today
    # /home/ui/page-my-associations/no-upcoming
    def test_after_midnight_in_paris_a_period_that_ended_yesterday_no_longer_reminds(
        self, planning: Planning
    ) -> None:
        set_period(planning, -5, 0)

        # 23:30 in UTC is already the next day in Paris.
        clock.move_to(datetime(2026, 11, 4, 23, 30, tzinfo=UTC))

        assert not reminds(planning)
        assert NO_UPCOMING in entry(planning.bruno_client).text

    # /home/ui/page-my-associations/no-registration
    # /home/ui/page-my-associations/choose
    # /home/ui/page-my-associations/no-upcoming
    def test_without_period_no_reminder(self, planning: Planning) -> None:
        assert not reminds(planning)
        assert "Choose your slots" not in entry(planning.bruno_client).text
        assert NO_UPCOMING in entry(planning.bruno_client).text

    # /home/ui/page-my-associations/choose-click
    def test_choose_your_slots_leads_to_the_associations_schedule(self, planning: Planning) -> None:
        set_period(planning, 2, 25)

        page = planning.bruno_client.get("/").text

        links = links_named(page, "Choose your slots")
        assert len(links) == 1
        href = links[0].get("href")
        assert href
        schedule = planning.bruno_client.get(href)
        assert schedule.status_code == 200
        assert current_tabs(schedule.text) == ["Schedule"]
        assert header_path(schedule.text) == ["My associations", NAME]

    # /home/ui/page-my-associations/dates
    # /core/ui/component-header/language-change
    @pytest.mark.parametrize(
        ("first", "last", "english", "french"),
        [
            (-2, 21, "2–25 Nov 2026", "2–25 nov. 2026"),
            (-7, 21, "28 Oct – 25 Nov 2026", "28 oct. – 25 nov. 2026"),
            (54, 65, "28 Dec 2026 – 8 Jan 2027", "28 déc. 2026 – 8 janv. 2027"),
            (0, 0, "4 Nov 2026", "4 nov. 2026"),
        ],
    )
    def test_the_periods_dates(
        self, planning: Planning, first: int, last: int, english: str, french: str
    ) -> None:
        set_period(planning, first, last)

        assert f"for the planning period, {english}." in entry(planning.bruno_client).text
        planning.bruno_client.cookies.set("language", "fr")
        assert f"pour la période de planning, {french}." in entry(planning.bruno_client).text


class TestScheduleLink:
    # /home/ui/page-my-associations/registration-click
    def test_each_registration_but_its_ok_is_one_link_to_the_associations_schedule(
        self, planning: Planning
    ) -> None:
        confirmed(planning, 1)
        proposed(planning, 2)
        confirmed(planning, 3)
        planning.add_closure(day(3), day(3))

        page = planning.bruno_client.get("/").text

        registrations = registrations_of(page)
        assert len(registrations) == 3
        for registration in registrations:
            links = list(registration.elements("a"))
            assert len(links) == 1, registration.html
            assert [b.text for b in links[0].elements("button")] == []
            href = links[0].get("href")
            assert href
            schedule = planning.bruno_client.get(href)
            assert schedule.status_code == 200
            assert current_tabs(schedule.text) == ["Schedule"]
            assert header_path(schedule.text) == ["My associations", NAME]
        ok = [b for r in registrations for b in r.elements("button")]
        assert [b.text for b in ok] == ["OK"]

    # /home/ui/page-my-associations/registration-click
    def test_each_slot_has_its_own_address(self, planning: Planning) -> None:
        slot_on(1, planning, "14:00", "16:00")
        confirmed(planning, 1)
        confirmed(planning, 1, "14:00", "16:00")
        confirmed(planning, 2)

        page = planning.bruno_client.get("/").text

        hrefs = [next(r.elements("a")).get("href") for r in registrations_of(page)]
        assert len(set(hrefs)) == 3, hrefs

    # /home/ui/page-my-associations/registration-click
    def test_each_association_leads_to_its_own_schedule(self, planning: Planning) -> None:
        confirmed(planning, 1)
        repair = create_association(planning.bruno_client, "Repair Café Belleville")
        add_slot(
            planning.bruno_client,
            repair,
            WEEKDAYS[(TODAY + timedelta(days=1)).weekday()],
            "10:00",
            "13:00",
        )
        weeks = {"from": day(1), "to": day(1)}
        text = shown_text(
            sign_up_for(planning.bruno_client, repair["slug"], day(1), "10:00", "13:00", weeks)
        )
        assert GENERIC not in text, text

        page = planning.bruno_client.get("/").text

        for name in [NAME, "Repair Café Belleville"]:
            [registration] = registrations_of(page, name)
            href = next(registration.elements("a")).get("href")
            assert href
            schedule = planning.bruno_client.get(href)
            assert schedule.status_code == 200
            assert header_path(schedule.text) == ["My associations", name]


class TestOk:
    # /home/ui/page-my-associations/acknowledge-click
    # /home/ui/page-my-associations/acknowledge-click/cancel
    # /home/ui/page-my-associations/show
    # /planning/operations/change-registration/cancel
    def test_cancels_it_and_it_no_longer_shows(self, planning: Planning) -> None:
        confirmed(planning, 1)
        registration = confirmed(planning, 5)
        planning.add_closure(day(5), day(5))

        response = ok_on_summary(planning.bruno_client, planning.slug, registration["id"])
        text = shown_text(response)

        assert GENERIC not in text
        assert listed(patched(response)) == [entry(planning.bruno_client)]
        assert bruno_lines(planning) == [confirmed_line(1)]

    # /home/ui/page-my-associations/acknowledge-click
    # /planning/operations/change-registration/cancel
    def test_cancels_an_obsolete_proposed_one(self, planning: Planning) -> None:
        registration = proposed(planning, 5)
        planning.add_closure(day(5), day(5))

        text = shown_text(ok_on_summary(planning.bruno_client, planning.slug, registration["id"]))

        assert GENERIC not in text
        assert bruno_lines(planning) == []

    # /planning/operations/change-registration/already
    # /home/ui/page-my-associations/acknowledge-click/already
    # /home/ui/page-my-associations/show
    def test_a_registration_already_cancelled_no_longer_shows(self, planning: Planning) -> None:
        confirmed(planning, 1)
        registration = confirmed(planning, 5)
        planning.add_closure(day(5), day(5))
        planning.cancel(planning.bruno_client, registration)

        response = ok_on_summary(planning.bruno_client, planning.slug, registration["id"])

        assert GENERIC not in shown_text(response)
        assert listed(patched(response)) == [entry(planning.bruno_client)]
        assert bruno_lines(planning) == [confirmed_line(1)]

    # /planning/operations/change-registration/forbidden
    # /home/ui/page-my-associations/acknowledge-click/forbidden
    def test_another_volunteer_does_not_cancel(self, planning: Planning) -> None:
        registration = confirmed(planning, 5)
        planning.add_closure(day(5), day(5))

        text = shown_text(ok_on_summary(planning.chloe_client, planning.slug, registration["id"]))

        assert GENERIC in text
        assert bruno_lines(planning) == [obsolete_line(5)]

    # /planning/operations/change-registration/unknown
    # /home/ui/page-my-associations/acknowledge-click/unknown
    @pytest.mark.parametrize("registration_id", [UNKNOWN_ID, "not-an-id"])
    def test_an_unknown_registration_shows_the_generic_error(
        self, planning: Planning, registration_id: str
    ) -> None:
        text = shown_text(ok_on_summary(planning.bruno_client, planning.slug, registration_id))

        assert GENERIC in text

    # /planning/operations/change-registration/unknown
    # /home/ui/page-my-associations/acknowledge-click/unknown
    def test_a_registration_of_another_association_shows_the_generic_error(
        self, planning: Planning
    ) -> None:
        registration = confirmed(planning, 5)
        planning.add_closure(day(5), day(5))
        other = create_association(planning.bruno_client, "Repair Café Belleville")

        text = shown_text(ok_on_summary(planning.bruno_client, other["slug"], registration["id"]))

        assert GENERIC in text
        assert bruno_lines(planning) == [obsolete_line(5)]

    # /planning/operations/change-registration/signed-out
    # /common/ui/general/signed-out
    def test_signed_out_leads_to_sign_in_and_changes_nothing(
        self, planning: Planning, new_client: Callable[[], Any]
    ) -> None:
        registration = confirmed(planning, 5)
        planning.add_closure(day(5), day(5))

        response = ok_on_summary(new_client(), planning.slug, registration["id"])

        assert leaves(response)
        assert bruno_lines(planning) == [obsolete_line(5)]

    # /planning/operations/change-registration/member
    # /home/ui/page-my-associations/acknowledge-click/member
    def test_a_non_member_is_shown_the_generic_error_and_changes_nothing(
        self, planning: Planning, new_client: Callable[[], Any]
    ) -> None:
        registration = confirmed(planning, 5)
        planning.add_closure(day(5), day(5))

        response = ok_on_summary(other_user(new_client), planning.slug, registration["id"])

        assert GENERIC in shown_text(response)
        assert bruno_lines(planning) == [obsolete_line(5)]

    # /planning/operations/change-registration/past
    # /home/ui/page-my-associations/acknowledge-click/past
    def test_a_registration_now_past_shows_the_generic_error_and_changes_nothing(
        self, planning: Planning
    ) -> None:
        registration = confirmed(planning, 1)
        planning.add_closure(day(1), day(1))
        assert bruno_lines(planning) == [obsolete_line(1)]
        clock.shift(timedelta(days=2))

        text = shown_text(ok_on_summary(planning.bruno_client, planning.slug, registration["id"]))

        assert GENERIC in text
        # Seen again from the day before, it is not cancelled.
        clock.shift(timedelta(days=-2))
        assert bruno_lines(planning) == [obsolete_line(1)]

    # /home/ui/page-my-associations/show
    # /home/ui/page-my-associations/show/listed
    def test_lists_every_association_again_as_it_is_now(self, planning: Planning) -> None:
        registration = confirmed(planning, 5)
        planning.add_closure(day(5), day(5))
        create_association(planning.bruno_client, "Atelier vélo")
        # Monday 9 November, at noon in Paris: the horizon is a week later.
        before = entry(planning.bruno_client, "Atelier vélo").text
        assert "No upcoming registration until Sun 6 Dec 2026." in before
        clock.move_to(datetime(2026, 11, 9, 11, 0, tzinfo=UTC))

        response = ok_on_summary(planning.bruno_client, planning.slug, registration["id"])

        assert GENERIC not in shown_text(response)
        again = listed(patched(response))
        assert [item.name for item in again] == ["Atelier vélo", NAME]
        for item in again:
            assert "No upcoming registration until Sun 13 Dec 2026." in item.text


AWAY = ": you're away that day."


def away_line(offset: int) -> str:
    return f"{label(offset)} Bruno{AWAY} ›"


class TestAway:
    # /home/operations/list-my-associations/away
    # /home/ui/page-my-associations/away
    # /home/ui/page-my-associations/registration
    def test_an_upcoming_registration_an_absence_covers_says_so(self, planning: Planning) -> None:
        add_absence(planning.bruno_client, planning, day(2), day(3))
        confirmed(planning, 1)
        confirmed(planning, 2)
        confirmed(planning, 3)
        confirmed(planning, 4)

        assert bruno_lines(planning) == [
            confirmed_line(1),
            away_line(2),
            away_line(3),
            confirmed_line(4),
        ]

    # /home/ui/page-my-associations/away
    # /home/ui/page-my-associations/later
    def test_under_later_too(self, planning: Planning) -> None:
        add_absence(planning.bruno_client, planning, day(10), day(10))
        confirmed(planning, 1)
        confirmed(planning, 10)

        assert bruno_rows(planning) == [confirmed_line(1), "Later", away_line(10)]

    # /home/ui/page-my-associations/away
    # /home/ui/page-my-associations/proposed
    # /home/ui/page-my-associations/registration
    def test_a_proposed_one_has_its_proposed_note_first(self, planning: Planning) -> None:
        add_absence(planning.bruno_client, planning, day(2), day(2))
        proposed(planning, 2)

        assert bruno_lines(planning) == [f"{label(2)} Bruno ?{PROPOSED} You're away that day. ›"]

    # /home/operations/list-my-associations/away
    # /home/ui/page-my-associations/obsolete
    def test_not_on_an_obsolete_one(self, planning: Planning) -> None:
        add_absence(planning.bruno_client, planning, day(2), day(3))
        confirmed(planning, 2)
        confirmed(planning, 3)
        planning.add_closure(day(2), day(2))

        assert bruno_lines(planning) == [obsolete_line(2), away_line(3)]

    # /home/operations/list-my-associations/away
    def test_not_for_another_members_absence_or_another_associations(
        self, planning: Planning
    ) -> None:
        add_absence(planning.chloe_client, planning, day(1), day(3))
        other = create_association(planning.bruno_client, "Repair Café Belleville")
        add_absence_of(planning.bruno_client, other, day(1), day(2))
        add_absence(planning.bruno_client, planning, day(3), day(3))
        confirmed(planning, 1)
        confirmed(planning, 2)
        confirmed(planning, 3)

        assert bruno_lines(planning) == [confirmed_line(1), confirmed_line(2), away_line(3)]

    # /home/ui/page-my-associations/away
    # /core/ui/component-header/language-change
    def test_in_french(self, planning: Planning) -> None:
        add_absence(planning.bruno_client, planning, day(1), day(2))
        confirmed(planning, 1)
        proposed(planning, 2)
        planning.bruno_client.cookies.set("language", "fr")

        assert bruno_lines(planning) == [
            "jeu. 5 nov. 2026, 10:00–13:00 Bruno : absence prévue ce jour-là. ›",
            "ven. 6 nov. 2026, 10:00–13:00 Bruno ? : proposé, à confirmer ou annuler. "
            "Absence prévue ce jour-là. ›",
        ]
