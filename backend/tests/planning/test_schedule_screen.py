# ruff: noqa: RUF001  (lines are written with a middle dot and dates with an en dash)
import re
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest

from tests.conftest import clock
from tests.core.conftest import SIGN_IN_TITLE, delete_association, leaves, patched, unique_slug
from tests.page import (
    button_after_every,
    buttons_named,
    current_tabs,
    header_path,
    header_path_links,
    header_tabs,
    heading_of,
    links_named,
    parse,
)
from tests.planning.conftest import (
    GENERIC,
    WEEKDAYS,
    Planning,
    add_absence,
    add_absence_of,
    add_closure_on_screen,
    add_member,
    create_association,
    day_in,
    day_label,
    day_of_week,
    day_shown,
    headings_of,
    more_weeks,
    opens_menu,
    own_in,
    own_shown,
    part,
    schedule_entries,
    schedule_page,
    schedule_shown,
    set_period,
    shown_text,
    sign_up,
    sign_up_for,
    text_of,
    unique_email,
    weeks_again,
)

NAME = "Jardin partagé des Lilas"
UNKNOWN = "This association does not exist or you are not a member."
UNKNOWN_ID = "00000000-0000-4000-8000-000000000000"
EMPTY = "No openings in these weeks."

# Monday 9 November 2026, 00:30 in Paris, still Sunday 8 November in UTC.
NOW = datetime(2026, 11, 8, 23, 30, tzinfo=UTC)
WEEKS_OPENED = ["Week 45", "Week 46", "Week 47", "Week 48", "Week 49", "Week 50"]


def other_user(new_client: Callable[[], Any]) -> Any:
    """Zoé, signed in on her own client, who is not a member."""
    other = new_client()
    sign_up(other, "Zoé", unique_email("Zoe"))
    return other


def items(day: str) -> list[str]:
    """The occurrences and obsolete registrations a day shows, sorted, as their placement on
    the screen, not their order, follows their times."""
    return sorted(re.findall(r"\[[^\]]*\]", day))


def today_in_paris() -> date:
    return clock.today("Europe/Paris")


def thursdays(first: int, last: int) -> list[str]:
    """The Thursdays of the weeks `first` to `last` weeks after the current one."""
    return [day_of_week("thursday", n) for n in range(first, last + 1)]


def period_set(planning: Planning, first: str, last: str) -> None:
    text = shown_text(set_period(planning.alice_client, planning.slug, first, last))
    assert GENERIC not in text, text


def cancelled(planning: Planning, as_client: Any, registration: dict[str, Any]) -> None:
    planning.cancel(as_client, registration)


@pytest.fixture
def thursdays_on_now(client: Any, new_client: Callable[[], Any]) -> Iterator[Planning]:
    """Alice's association, open on Thursdays from 10:00 to 13:00, on Monday 9 November in
    Paris."""
    planning = Planning(client, new_client)
    planning.add_slot("thursday", "10:00", "13:00")
    clock.move_to(NOW)
    yield planning


class TestScheduleHeader:
    # /core/ui/component-header/path
    # /core/ui/component-header/home
    # /core/ui/component-header/name
    # /planning/ui/page-schedule/header
    # /core/ui/component-header/home-click
    # /core/ui/component-header/name-click
    # /core/ui/component-header/menu
    def test_shows_the_path_from_my_associations_to_the_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        page = schedule_page(planning.bruno_client, planning.slug)

        assert header_path(page) == ["My associations", NAME]
        assert header_path_links(page) == {
            "My associations": "/",
            NAME: f"/association/{planning.slug}",
        }
        assert "Bruno" in text_of(part(page, "header"))

    # /planning/ui/component-weeks/more
    def test_the_path_and_tabs_stand_for_the_title(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        main = text_of(part(schedule_page(client, planning.slug), "main"))

        assert "More weeks" in main
        assert NAME not in main
        assert "My availability" not in main

    # /core/ui/component-header/tabs
    def test_shows_the_tabs_with_schedule_current(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        here = f"/association/{planning.slug}"

        for as_client in (planning.alice_client, planning.bruno_client):
            page = schedule_page(as_client, planning.slug)
            assert header_tabs(page) == [
                ("Schedule", here),
                ("My availability", f"{here}/availability"),
                ("Slots", f"{here}/slots"),
                ("Association", f"{here}/association"),
            ]
            assert current_tabs(page) == ["Schedule"]

    # /core/ui/component-header/tabs
    # /core/ui/component-header/language-change
    def test_the_tabs_follow_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        client.cookies.set("language", "fr")

        page = schedule_page(client, planning.slug)

        assert [name for name, _ in header_tabs(page)] == [
            "Planning",
            "Mes disponibilités",
            "Créneaux",
            "Association",
        ]
        assert current_tabs(page) == ["Planning"]

    # /core/ui/page-sign-in
    # /planning/operations/get-schedule/signed-out
    def test_signed_out_shows_sign_in(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        response = new_client().get(f"/association/{planning.slug}")

        assert response.status_code == 200
        assert heading_of(response.text) == SIGN_IN_TITLE
        # Raw: the association's name leaks nowhere, in an attribute either.
        assert NAME not in response.text


class TestUnknownAssociation:
    # /core/ui/page-unknown-association/message
    # /core/ui/page-unknown-association/back
    # /core/ui/page-unknown-association/back-click
    # /core/ui/page-unknown-association/status
    # /planning/ui/page-schedule/show
    # /planning/ui/page-schedule/show/member
    # /planning/operations/get-schedule/member
    def test_an_unknown_slug_says_so_with_a_way_back_to_my_associations(self, client: Any) -> None:
        sign_up(client, "Alice")

        response = client.get(f"/association/{unique_slug()}")

        assert response.status_code == 200
        main = part(response.text, "main")
        assert UNKNOWN in text_of(main)
        assert "/" in [link.get("href") for link in links_named(main, "Back to My associations")]
        assert "Page not found" not in text_of(response.text)

    # /core/ui/page-unknown-association/message
    # /planning/ui/page-schedule/show/member
    # /planning/operations/get-schedule/member
    def test_an_association_of_others_says_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        response = other_user(new_client).get(f"/association/{planning.slug}")

        assert response.status_code == 200
        assert UNKNOWN in text_of(response.text)
        # Raw: neither the association's name nor its schedule leak, in an attribute either.
        assert NAME not in response.text
        assert "Week" not in response.text

    # /core/ui/page-unknown-association/message
    # /planning/ui/page-schedule/show/member
    # /planning/operations/get-schedule/member
    def test_a_deleted_association_says_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        shown_text(delete_association(client, planning.slug))

        response = planning.bruno_client.get(f"/association/{planning.slug}")

        assert response.status_code == 200
        assert UNKNOWN in text_of(response.text)

    # /core/ui/page-unknown-association/message
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any) -> None:
        sign_up(client, "Alice")
        client.cookies.set("language", "fr")

        page = client.get(f"/association/{unique_slug()}").text

        assert "Cette association n'existe pas ou vous n'en êtes pas membre." in text_of(page)


class TestDefaultWeeks:
    # /planning/model/schedule/default-dates
    # /planning/ui/component-weeks/weeks
    # /planning/ui/component-weeks/week
    # /planning/ui/page-schedule/show/schedule
    # /planning/ui/page-schedule/weeks
    def test_without_a_period_six_weeks_from_the_week_before_todays(
        self, thursdays_on_now: Planning
    ) -> None:
        entries = schedule_shown(thursdays_on_now.bruno_client, thursdays_on_now.slug)

        assert headings_of(entries) == WEEKS_OPENED
        weeks = [entry for entry in entries if isinstance(entry, tuple)]
        assert weeks[0] == ("Week 45", ["Thu 5 Nov []"])
        assert weeks[-1] == ("Week 50", ["Thu 10 Dec []"])

    # /planning/model/schedule/default-dates
    # /planning/ui/component-weeks/week
    # /planning/ui/component-weeks/day
    def test_each_week_shows_every_occurrence_of_its_days(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        for weekday in WEEKDAYS:
            planning.add_slot(weekday, "10:00", "13:00")

        clock.move_to(NOW)
        entries = schedule_shown(planning.bruno_client, planning.slug)

        weeks = [entry for entry in entries if isinstance(entry, tuple)]
        assert weeks[1] == (
            "Week 46",
            [
                "Mon 9 Nov []",
                "Tue 10 Nov []",
                "Wed 11 Nov []",
                "Thu 12 Nov []",
                "Fri 13 Nov []",
                "Sat 14 Nov []",
                "Sun 15 Nov []",
            ],
        )
        assert [len(days) for _, days in weeks] == [7] * 6

    # /planning/model/schedule/default-dates
    def test_the_last_day_is_the_sunday_of_the_sixth_week(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        for weekday in WEEKDAYS:
            planning.add_slot(weekday, "10:00", "13:00")

        clock.move_to(NOW)
        entries = schedule_shown(planning.bruno_client, planning.slug)

        weeks = [entry for entry in entries if isinstance(entry, tuple)]
        assert weeks[0][1][0] == "Mon 2 Nov []"
        assert weeks[-1] == (
            "Week 50",
            [
                "Mon 7 Dec []",
                "Tue 8 Dec []",
                "Wed 9 Dec []",
                "Thu 10 Dec []",
                "Fri 11 Dec []",
                "Sat 12 Dec []",
                "Sun 13 Dec []",
            ],
        )

    # /planning/model/schedule/default-dates
    # /planning/ui/component-weeks/weeks
    @pytest.mark.parametrize(
        ("last", "weeks"),
        [
            ("2026-12-02", WEEKS_OPENED),
            ("2026-12-06", WEEKS_OPENED),
            ("2026-12-07", [*WEEKS_OPENED, "Week 51"]),
            ("2026-12-13", [*WEEKS_OPENED, "Week 51"]),
            ("2026-12-14", [*WEEKS_OPENED, "Week 51", "Week 52"]),
            (
                "2027-01-10",
                [*WEEKS_OPENED, "Week 51", "Week 52", "Week 53", "Week 1", "Week 2"],
            ),
        ],
    )
    def test_reaches_the_end_of_the_week_after_the_periods_last_date(
        self, client: Any, new_client: Callable[[], Any], last: str, weeks: list[str]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        period_set(planning, "2026-11-10", last)

        clock.move_to(NOW)
        entries = schedule_shown(planning.bruno_client, planning.slug)

        assert headings_of(entries) == weeks

    # /planning/model/schedule/default-dates
    # /planning/ui/component-weeks/weeks
    @pytest.mark.parametrize(
        ("last", "count"),
        [("2027-04-04", 23), ("2027-04-11", 24), ("2027-04-12", 24), ("2027-12-31", 24)],
    )
    def test_stops_at_24_weeks(
        self, client: Any, new_client: Callable[[], Any], last: str, count: int
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        period_set(planning, "2026-11-10", last)

        clock.move_to(NOW)
        headings = headings_of(schedule_shown(planning.bruno_client, planning.slug))

        assert len(headings) == count
        assert headings[0] == "Week 45"
        # Weeks 45 to 53 of 2026, then those of 2027.
        assert headings[-1] == f"Week {count - 9}"

    # /planning/model/schedule/default-dates
    def test_a_past_period_leaves_six_weeks(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        period_set(planning, "2026-10-01", "2026-10-20")

        clock.move_to(NOW)
        entries = schedule_shown(planning.bruno_client, planning.slug)

        assert headings_of(entries) == WEEKS_OPENED

    # /planning/model/schedule/default-dates
    def test_a_manager_sees_the_same_weeks(self, thursdays_on_now: Planning) -> None:
        manager = schedule_shown(thursdays_on_now.alice_client, thursdays_on_now.slug)
        volunteer = schedule_shown(thursdays_on_now.bruno_client, thursdays_on_now.slug)

        assert manager == volunteer


class TestToday:
    # /core/model/association/today
    # /planning/ui/component-weeks/today-line
    # /planning/model/schedule/default-dates
    # /core/model/association/timezone
    @pytest.mark.parametrize(
        ("now", "line", "first_week"),
        [
            (NOW, "Today · Monday 9 November 2026", "Week 45"),
            (
                datetime(2026, 11, 8, 22, 30, tzinfo=UTC),
                "Today · Sunday 8 November 2026",
                "Week 44",
            ),
            (
                datetime(2026, 7, 5, 22, 30, tzinfo=UTC),
                "Today · Monday 6 July 2026",
                "Week 27",
            ),
        ],
        ids=["after_midnight_in_paris", "before_midnight_in_paris", "summer_time"],
    )
    def test_today_is_the_date_in_the_associations_timezone(
        self,
        client: Any,
        new_client: Callable[[], Any],
        now: datetime,
        line: str,
        first_week: str,
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        clock.move_to(now)
        entries = schedule_shown(planning.bruno_client, planning.slug)

        assert line in entries
        assert headings_of(entries)[0] == first_week


class TestTodayAndPeriodLines:
    # /planning/ui/component-weeks/today-line
    def test_the_today_line_separates_the_past_weeks_from_the_current_week(
        self, thursdays_on_now: Planning
    ) -> None:
        entries = schedule_shown(thursdays_on_now.bruno_client, thursdays_on_now.slug)

        assert [e if isinstance(e, str) else e[0] for e in entries] == [
            "Week 45",
            "Today · Monday 9 November 2026",
            *WEEKS_OPENED[1:],
        ]

    # /planning/ui/component-weeks/today-line
    def test_the_today_line_shows_today_without_time_travel(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        today = today_in_paris()
        months = [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ]
        line = (
            f"Today · {WEEKDAYS[today.weekday()].title()} {today.day} "
            f"{months[today.month - 1]} {today.year}"
        )

        entries = schedule_shown(planning.bruno_client, planning.slug)

        assert entries.index(line) == 1
        assert headings_of(entries)[1] == f"Week {today.isocalendar().week}"

    # /planning/ui/component-weeks/start-line
    # /planning/ui/component-weeks/end-line
    def test_the_period_lines_sit_before_the_week_of_its_first_date_and_after_that_of_its_last(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        period_set(planning, "2026-11-17", "2026-11-25")

        clock.move_to(NOW)
        entries = schedule_shown(planning.bruno_client, planning.slug)

        assert [e if isinstance(e, str) else e[0] for e in entries] == [
            "Week 45",
            "Today · Monday 9 November 2026",
            "Week 46",
            "Planning start · Tuesday 17 November 2026",
            "Week 47",
            "Week 48",
            "Planning end · Wednesday 25 November 2026",
            "Week 49",
            "Week 50",
        ]

    # /planning/ui/component-weeks/line-order
    def test_the_today_line_comes_first_when_both_fall_at_the_same_place(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        period_set(planning, "2026-11-10", "2026-11-10")

        clock.move_to(NOW)
        entries = schedule_shown(planning.bruno_client, planning.slug)

        assert [e if isinstance(e, str) else e[0] for e in entries] == [
            "Week 45",
            "Today · Monday 9 November 2026",
            "Planning start · Tuesday 10 November 2026",
            "Week 46",
            "Planning end · Tuesday 10 November 2026",
            *WEEKS_OPENED[2:],
        ]

    # /planning/ui/component-weeks/line-order
    def test_the_planning_end_line_comes_before_the_today_line_at_the_same_place(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        period_set(planning, "2026-11-03", "2026-11-05")

        clock.move_to(NOW)
        entries = schedule_shown(planning.bruno_client, planning.slug)

        assert [e if isinstance(e, str) else e[0] for e in entries] == [
            "Planning start · Tuesday 3 November 2026",
            "Week 45",
            "Planning end · Thursday 5 November 2026",
            "Today · Monday 9 November 2026",
            *WEEKS_OPENED[1:],
        ]

    # /planning/ui/component-weeks/end-line
    # /planning/ui/component-weeks/line-order
    def test_a_period_that_started_before_the_shown_weeks_shows_only_its_last_line(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        period_set(planning, "2026-10-01", "2026-11-25")

        clock.move_to(NOW)
        entries = schedule_shown(planning.bruno_client, planning.slug)

        lines = [entry for entry in entries if isinstance(entry, str)]
        assert lines == [
            "Today · Monday 9 November 2026",
            "Planning end · Wednesday 25 November 2026",
        ]

    # /planning/ui/component-weeks/start-line
    # /planning/ui/component-weeks/end-line
    def test_without_a_period_or_with_a_past_one_shows_no_period_line(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        clock.move_to(NOW)
        without = schedule_shown(planning.bruno_client, planning.slug)
        period_set(planning, "2026-10-01", "2026-10-20")

        clock.move_to(NOW)
        past = schedule_shown(planning.bruno_client, planning.slug)

        for entries in (without, past):
            assert [e for e in entries if isinstance(e, str)] == ["Today · Monday 9 November 2026"]

    # /planning/ui/component-weeks/today-line
    # /planning/ui/component-weeks/start-line
    # /planning/ui/component-weeks/end-line
    # /core/ui/component-header/language-change
    def test_follow_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        period_set(planning, "2026-11-17", "2026-11-25")
        planning.bruno_client.cookies.set("language", "fr")

        clock.move_to(NOW)
        entries = schedule_shown(planning.bruno_client, planning.slug)

        assert [e if isinstance(e, str) else e[0] for e in entries][:5] == [
            "Semaine 45",
            "Aujourd'hui · lundi 9 novembre 2026",
            "Semaine 46",
            "Début de planification · mardi 17 novembre 2026",
            "Semaine 47",
        ]
        assert "Fin de planification · mercredi 25 novembre 2026" in entries


class TestColumns:
    # /planning/ui/component-weeks/day
    def test_one_column_per_weekday_on_which_an_occurrence_falls(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("saturday", "10:00", "13:00")
        planning.add_slot("thursday", "14:00", "17:00")
        planning.add_slot("thursday", "10:00", "13:00")

        clock.move_to(NOW)
        entries = schedule_shown(planning.bruno_client, planning.slug)

        weeks = [entry for entry in entries if isinstance(entry, tuple)]
        assert weeks[1] == ("Week 46", ["Thu 12 Nov [] []", "Sat 14 Nov []"])

    # /planning/ui/component-weeks/closed
    def test_a_weekday_closed_in_one_week_keeps_its_column(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")

        clock.move_to(NOW)
        shown_text(add_closure_on_screen(client, planning.slug, "2026-11-14", "2026-11-14", "Fête"))
        entries = schedule_shown(planning.bruno_client, planning.slug)

        weeks = [entry for entry in entries if isinstance(entry, tuple)]
        assert weeks[1] == ("Week 46", ["Thu 12 Nov []", "Sat 14 Nov Closed Fête"])

    # /core/ui/component-header/language-change
    def test_day_labels_follow_the_language(self, thursdays_on_now: Planning) -> None:
        thursdays_on_now.bruno_client.cookies.set("language", "fr")

        entries = schedule_shown(thursdays_on_now.bruno_client, thursdays_on_now.slug)

        weeks = [entry for entry in entries if isinstance(entry, tuple)]
        assert weeks[1] == ("Semaine 46", ["jeu. 12 nov. []"])


class TestTimeScale:
    def test_runs_from_the_earliest_start_to_the_latest_end_rounded_to_whole_hours(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:30", "13:00")
        planning.add_slot("saturday", "14:00", "16:15")

        page = schedule_page(planning.bruno_client, planning.slug)

        main = parse(page).first("main")
        weeks = [e for e in main.elements("section") if "week" in e.classes]
        assert len(weeks) == 6
        for week in weeks:
            [axis] = [e for e in week.elements("div") if "axis" in e.classes]
            ticks = [tick.text for tick in axis.elements("span") if "tick" in tick.classes]
            assert ticks == [f"{hour}h" for hour in range(10, 18)], week


class TestOccurrences:
    # /planning/ui/component-weeks/day
    def test_each_day_is_a_group_named_by_its_day(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")

        page = schedule_page(planning.bruno_client, planning.slug)

        names = [e.get("aria-label") for e in parse(page).elements() if e.get("role") == "group"]
        assert names
        assert day_label(thursday) in names
        assert len(set(names)) == len(names)

    # /planning/ui/component-weeks/occurrence
    def test_without_a_registration_an_occurrence_is_empty(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        assert day_shown(planning.bruno_client, planning.slug, day_of_week("thursday")) == "[]"

    # /planning/ui/component-weeks/occurrence
    # /planning/ui/component-weeks/placed
    def test_shows_its_registrations_display_name_and_no_times(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")

        assert day_shown(planning.chloe_client, planning.slug, thursday) == "[Bruno]"

    # /planning/ui/component-weeks/occurrence
    def test_a_proposed_registration_shows_a_question_mark(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(client, planning.bruno, thursday, "10:00", "13:00")

        assert day_shown(planning.chloe_client, planning.slug, thursday) == "[Bruno ?]"

    # /planning/ui/component-weeks/occurrence
    def test_a_cancelled_registration_shows_its_name_struck(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        registration = planning.registered(
            planning.bruno_client, planning.bruno, thursday, "10:00", "13:00"
        )
        cancelled(planning, planning.bruno_client, registration)

        assert day_shown(planning.chloe_client, planning.slug, thursday) == "[~~Bruno~~]"

    # /planning/ui/component-weeks/occurrence
    # /planning/model/schedule/stands-for
    # /planning/model/schedule/schedule-of
    def test_shows_the_latest_cancelled_registration_when_none_other(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        for volunteer_client, volunteer in [
            (planning.bruno_client, planning.bruno),
            (planning.chloe_client, planning.chloe),
        ]:
            registration = planning.registered(
                volunteer_client, volunteer, thursday, "10:00", "13:00"
            )
            cancelled(planning, volunteer_client, registration)

        assert day_shown(client, planning.slug, thursday) == "[~~Chloé~~]"

    # /planning/ui/component-weeks/occurrence
    # /planning/model/schedule/stands-for
    def test_shows_a_new_registration_over_a_cancelled_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        cancelled(planning, planning.chloe_client, registration)
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")

        assert day_shown(client, planning.slug, thursday) == "[Bruno]"

    # /planning/ui/component-weeks/occurrence
    # /planning/model/schedule/stands-for
    def test_each_occurrence_of_a_day_shows_its_own_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "14:00", "17:00")
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(planning.bruno_client, planning.bruno, thursday, "14:00", "17:00")

        assert items(day_shown(client, planning.slug, thursday)) == ["[Bruno]", "[]"]

    # /planning/ui/component-weeks/placed
    # /planning/model/schedule/default-dates
    # /planning/ui/component-weeks/obsolete
    def test_occurrences_and_obsolete_registrations_come_by_date_then_start(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("saturday", "09:00", "10:00")
        planning.add_slot("thursday", "14:00", "17:00")
        obsolete = planning.add_slot("thursday", "11:00", "12:00")
        planning.add_slot("thursday", "10:00", "13:00")
        thursday, saturday = day_of_week("thursday"), day_of_week("saturday")
        planning.registered(planning.bruno_client, planning.bruno, thursday, "11:00", "12:00")
        planning.delete_slot(obsolete)

        main = parse(part(schedule_page(client, planning.slug), "main"))
        days = [
            (group.get("aria-label"), [item.get("aria-label") for item in group.elements("li")])
            for group in main.elements()
            if group.get("role") == "group"
        ]

        shown_weeks = range(-1, 5)
        dates = [
            day_of_week(weekday, week)
            for week in shown_weeks
            for weekday in ("thursday", "saturday")
        ]
        assert [label for label, _ in days] == [day_label(day) for day in dates]
        by_day = dict(days)
        assert by_day[day_label(thursday)] == ["10–13", "11–12 Bruno obsolete", "14–17"]
        assert by_day[day_label(saturday)] == ["9–10"]
        assert by_day[day_label(day_of_week("thursday", 2))] == ["10–13", "14–17"]

    # /planning/ui/component-weeks/occurrence
    def test_one_occurrence_per_week(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        days = thursdays(1, 3)
        for day, (volunteer_client, volunteer) in zip(
            days,
            [
                (planning.bruno_client, planning.bruno),
                (planning.chloe_client, planning.chloe),
                (planning.bruno_client, planning.bruno),
            ],
            strict=True,
        ):
            planning.registered(volunteer_client, volunteer, day, "10:00", "13:00")

        entries = schedule_shown(client, planning.slug)

        assert [day_in(entries, day) for day in days] == ["[Bruno]", "[Chloé]", "[Bruno]"]

    # /planning/model/schedule/schedule-of
    def test_shows_only_the_occurrences_of_its_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        other = Planning(new_client(), new_client)
        other.add_slot("saturday", "10:00", "13:00")
        other.registered(other.bruno_client, other.bruno, day_of_week("saturday"), "10:00", "13:00")

        entries = schedule_shown(client, planning.slug)

        weeks = [entry for entry in entries if isinstance(entry, tuple)]
        assert all(len(days) == 1 for _, days in weeks)
        assert day_label(day_of_week("saturday")) not in str(entries)

    def test_escapes_the_display_name(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        volunteer = new_client()
        email = unique_email("Zoe")
        user = sign_up(volunteer, "<b>Zoé</b>", email)
        add_member(client, planning.slug, "<b>Zoé</b>", email)
        planning.registered(volunteer, user, day_of_week("thursday"), "10:00", "13:00")

        page = schedule_page(client, planning.slug)

        # Raw: the escaping shows only in the markup.
        assert "<b>Zoé</b>" not in page
        assert "&lt;b&gt;Zoé&lt;/b&gt;" in page


class TestNoOpenings:
    # /planning/ui/component-weeks/empty
    def test_without_an_occurrence_says_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        main = text_of(part(schedule_page(client, planning.slug), "main"))

        assert EMPTY in main

    # /planning/ui/component-weeks/empty
    def test_with_an_occurrence_says_nothing_of_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        page = schedule_page(client, planning.slug)

        assert day_in(schedule_entries(page), day_of_week("thursday")) == "[]"
        assert EMPTY not in text_of(part(page, "main"))

    # /planning/ui/component-weeks/empty
    def test_with_only_an_obsolete_registration_says_nothing_of_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")
        planning.registered(client, planning.bruno, day_of_week("thursday"), "10:00", "13:00")
        planning.delete_slot(slot)

        page = schedule_page(client, planning.slug)

        assert "Bruno" in day_in(schedule_entries(page), day_of_week("thursday"))
        assert EMPTY not in text_of(part(page, "main"))

    # /planning/ui/component-weeks/empty
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        client.cookies.set("language", "fr")

        main = text_of(part(schedule_page(client, planning.slug), "main"))

        assert "Aucune ouverture sur ces semaines." in main

    # /planning/ui/component-weeks/empty
    # /planning/ui/component-weeks/weeks
    def test_without_a_slot_no_week_shows_and_no_today_line(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        clock.move_to(NOW)
        entries = schedule_shown(client, planning.slug)

        assert entries == []

    # /planning/ui/component-weeks/empty
    # /planning/ui/component-weeks/weeks
    # /planning/ui/component-weeks/day
    def test_with_only_closed_days_says_so_above_the_weeks_that_hold_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("saturday", "10:00", "13:00")

        clock.move_to(NOW)
        planning.add_closure("2026-11-02", "2026-12-13", "Vacances")
        main = text_of(part(schedule_page(client, planning.slug), "main"))
        entries = schedule_shown(client, planning.slug)

        assert EMPTY in main
        assert main.index(EMPTY) < main.index("Week 45")
        saturdays = ["Nov 7", "Nov 14", "Nov 21", "Nov 28", "Dec 5", "Dec 12"]
        days = [f"Sat {s.split()[1]} {s.split()[0]} Closed Vacances" for s in saturdays]
        assert entries == [
            ("Week 45", [days[0]]),
            "Today · Monday 9 November 2026",
            ("Week 46", [days[1]]),
            ("Week 47", [days[2]]),
            ("Week 48", [days[3]]),
            ("Week 49", [days[4]]),
            ("Week 50", [days[5]]),
        ]

    # /planning/ui/component-weeks/empty
    def test_with_a_closed_day_and_an_occurrence_says_nothing_of_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        clock.move_to(NOW)
        planning.add_closure("2026-11-12", "2026-11-12", "Travaux")
        page = schedule_page(client, planning.slug)

        assert day_in(schedule_entries(page), "2026-11-19") == "[]"
        assert EMPTY not in text_of(part(page, "main"))

    # /planning/ui/component-weeks/empty
    # /core/ui/component-header/language-change
    def test_with_only_closed_days_follows_the_language(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("saturday", "10:00", "13:00")
        client.cookies.set("language", "fr")

        clock.move_to(NOW)
        planning.add_closure("2026-11-02", "2026-12-13", "Vacances")
        main = text_of(part(schedule_page(client, planning.slug), "main"))

        assert main.index("Aucune ouverture sur ces semaines.") < main.index("Semaine 45")


class TestClosures:
    # /planning/ui/component-weeks/closed
    def test_a_day_covered_by_a_closure_shows_closed_and_its_label(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        saturday = day_of_week("saturday")
        planning.add_closure(saturday, saturday, "Fête du quartier")

        entries = schedule_shown(planning.bruno_client, planning.slug)

        assert day_in(entries, saturday) == "Closed Fête du quartier"
        assert day_in(entries, day_of_week("saturday", 2)) == "[]"

    # /planning/ui/component-weeks/closed
    def test_a_day_under_several_closures_shows_their_labels_by_first_date(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        saturday = day_of_week("saturday")
        planning.add_closure(saturday, saturday, "Fête")
        planning.add_closure(day_of_week("thursday"), saturday)
        planning.add_closure(day_of_week("friday"), saturday, "Travaux")
        planning.add_closure(day_of_week("monday"), day_of_week("sunday", 2), "Travaux")

        entries = schedule_shown(planning.bruno_client, planning.slug)

        assert day_in(entries, saturday) == "Closed Travaux · Fête"
        assert day_in(entries, day_of_week("thursday")) == "Closed Travaux"
        assert day_in(entries, day_of_week("thursday", 2)) == "Closed Travaux"
        assert day_in(entries, day_of_week("saturday", 3)) == "[]"

    # /planning/ui/component-weeks/closed
    # /planning/operations/add-closure/added
    def test_a_closure_without_a_label_shows_closed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.add_closure(thursday, thursday)

        assert day_shown(planning.bruno_client, planning.slug, thursday) == "Closed"

    # /planning/ui/component-weeks/closed
    # /planning/model/date-range/within
    def test_covers_each_day_from_its_first_to_its_last(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        planning.add_closure(day_of_week("saturday", 1), day_of_week("thursday", 2), "Fête")

        entries = schedule_shown(client, planning.slug)

        assert [
            day_in(entries, day)
            for day in [
                day_of_week("thursday", 1),
                day_of_week("saturday", 1),
                day_of_week("thursday", 2),
                day_of_week("saturday", 2),
            ]
        ] == ["[]", "Closed Fête", "Closed Fête", "[]"]

    # /planning/ui/component-weeks/closed
    # /planning/model/schedule/schedule-of
    def test_a_closure_that_started_before_the_shown_weeks_shows_on_its_shown_days(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_closure(day_of_week("monday", 1), day_of_week("sunday", 4), "Travaux")
        # Five weeks pass: the closure now ended before the current week.
        clock.shift(timedelta(weeks=5))

        entries = schedule_shown(client, planning.slug)

        assert day_in(entries, day_of_week("thursday", -1)) == "Closed Travaux"
        assert day_in(entries, day_of_week("thursday", 0)) == "[]"

    # /planning/ui/component-weeks/closed
    # /planning/ui/component-weeks/obsolete
    # /planning/model/registration/obsolete
    def test_the_closure_hides_the_registration_held_on_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("saturday", "10:00", "13:00")
        saturday = day_of_week("saturday")
        planning.registered(planning.bruno_client, planning.bruno, saturday, "10:00", "13:00")
        planning.add_closure(saturday, saturday, "Fête du quartier")

        assert day_shown(client, planning.slug, saturday) == (
            "Closed Fête du quartier [Bruno obsolete]"
        )

    # /planning/ui/component-weeks/closed
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.add_closure(thursday, thursday, "Fête")
        client.cookies.set("language", "fr")

        entries = schedule_shown(client, planning.slug)

        days = [text for entry in entries if isinstance(entry, tuple) for text in entry[1]]
        assert any(text.endswith(" Fermé Fête") for text in days), days


class TestClosedDays:
    # /planning/model/schedule/schedule-of
    # /planning/ui/component-weeks/day
    def test_a_closed_day_shows_though_no_occurrence_falls_on_its_weekday(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")

        clock.move_to(NOW)
        planning.add_closure("2026-11-06", "2026-12-13", "Vacances")
        entries = schedule_shown(planning.bruno_client, planning.slug)

        saturdays = ["2026-11-07", "2026-11-14", "2026-11-21", "2026-11-28", "2026-12-05"]
        assert [day_in(entries, day) for day in saturdays] == ["Closed Vacances"] * 5
        assert day_in(entries, "2026-12-12") == "Closed Vacances"
        assert day_in(entries, "2026-11-05") == "[]"
        assert day_in(entries, "2026-11-12") == "Closed Vacances"

    # /planning/model/schedule/schedule-of
    # /planning/ui/component-weeks/day
    def test_a_date_that_is_not_on_a_slots_weekday_is_not_a_closed_day(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        clock.move_to(NOW)
        planning.add_closure("2026-11-14", "2026-11-18", "Travaux")
        entries = schedule_shown(planning.bruno_client, planning.slug)

        assert day_in(entries, "2026-11-19") == "[]"
        days = [text for entry in entries if isinstance(entry, tuple) for text in entry[1]]
        assert all(text.startswith("Thu ") for text in days), days

    # /planning/model/schedule/schedule-of
    # /planning/ui/component-weeks/day
    def test_a_closure_after_the_shown_weeks_shows_once_they_are_added(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")

        clock.move_to(NOW)
        planning.add_closure("2026-12-14", "2026-12-20", "Fêtes")
        before = schedule_shown(planning.bruno_client, planning.slug)
        more = schedule_entries(
            patched(more_weeks(planning.bruno_client, planning.slug, "2026-11-02", "2026-12-13"))
        )

        assert "Closed" not in str(before)
        assert day_in(more, "2026-12-19") == "Closed Fêtes"

    # /planning/ui/component-weeks/day
    # /planning/model/schedule/schedule-of
    def test_the_weeks_added_show_the_closed_days_of_the_whole_range(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("saturday", "10:00", "13:00")

        clock.move_to(NOW)
        planning.add_closure("2026-11-02", "2026-12-13", "Vacances")
        response = more_weeks(planning.bruno_client, planning.slug, "2026-11-02", "2026-12-13")

        entries = schedule_entries(patched(response))
        assert len(headings_of(entries)) == 10
        assert day_in(entries, "2026-11-07") == "Closed Vacances"
        assert day_in(entries, "2026-12-19") == "[]"

    # /planning/ui/component-weeks/day
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        client.cookies.set("language", "fr")

        clock.move_to(NOW)
        planning.add_closure("2026-11-06", "2026-12-13", "Vacances")
        entries = schedule_shown(client, planning.slug)

        days = [text for entry in entries if isinstance(entry, tuple) for text in entry[1]]
        assert any(
            text.startswith("sam. 7 nov.") and text.endswith(" Fermé Vacances") for text in days
        )


class TestWeeksAgain:
    """The weeks shown again once today changes: a Schedule that stays open, as it now is."""

    FIRST, LAST = "2026-11-02", "2026-12-13"

    # /planning/ui/page-schedule/new-day
    # /planning/operations/get-schedule/schedule
    def test_shows_the_same_weeks_as_they_now_are(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now
        planning.registered(planning.chloe_client, planning.chloe, "2026-11-12", "10:00", "13:00")

        response = weeks_again(planning.bruno_client, planning.slug, self.FIRST, self.LAST)

        assert response.status_code == 200
        entries = schedule_entries(response.text)
        assert headings_of(entries) == WEEKS_OPENED
        assert day_in(entries, "2026-11-12") == "[Chloé]"
        assert "Today · Monday 9 November 2026" in entries

    # /planning/ui/page-schedule/new-day
    def test_keeps_the_weeks_added_by_more_weeks(self, thursdays_on_now: Planning) -> None:
        response = weeks_again(
            thursdays_on_now.bruno_client, thursdays_on_now.slug, self.FIRST, "2027-01-10"
        )

        assert response.status_code == 200
        assert len(headings_of(schedule_entries(response.text))) == 10
        assert buttons_named(response.text, "More weeks", hidden=True)

    # /planning/ui/page-schedule/new-day
    # /core/model/association/today
    def test_follows_the_new_today(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now
        before = weeks_again(planning.bruno_client, planning.slug, self.FIRST, self.LAST).text
        assert opens_menu(before, "2026-11-12")

        # 00:30 in Paris on Friday 13 November, still Thursday in UTC.
        clock.move_to(datetime(2026, 11, 12, 23, 30, tzinfo=UTC))
        after = weeks_again(planning.bruno_client, planning.slug, self.FIRST, self.LAST).text

        assert "Today · Monday 9 November 2026" in schedule_entries(before)
        assert "Today · Friday 13 November 2026" in schedule_entries(after)
        assert not opens_menu(after, "2026-11-12")
        assert opens_menu(after, "2026-11-19")

    # /planning/ui/page-schedule/new-day
    def test_a_volunteer_and_a_manager_get_the_same_weeks(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now

        manager = weeks_again(planning.alice_client, planning.slug, self.FIRST, self.LAST)
        volunteer = weeks_again(planning.bruno_client, planning.slug, self.FIRST, self.LAST)

        assert headings_of(schedule_entries(manager.text)) == WEEKS_OPENED
        assert schedule_entries(manager.text) == schedule_entries(volunteer.text)

    # /planning/operations/get-schedule/signed-out
    def test_signed_out_is_refused_as_such(
        self, thursdays_on_now: Planning, new_client: Callable[[], Any]
    ) -> None:
        response = weeks_again(new_client(), thursdays_on_now.slug, self.FIRST, self.LAST)

        assert response.status_code == 401
        # Raw: no part of the schedule leaks, in an attribute either.
        assert "Week" not in response.text

    # /planning/ui/page-schedule/new-day/member
    # /planning/operations/get-schedule/member
    def test_a_user_who_is_not_a_member_is_refused_otherwise(
        self, thursdays_on_now: Planning, new_client: Callable[[], Any]
    ) -> None:
        response = weeks_again(other_user(new_client), thursdays_on_now.slug, self.FIRST, self.LAST)

        assert response.status_code >= 400
        assert response.status_code != 401
        # Raw: no part of the schedule leaks, in an attribute either.
        assert "Week" not in response.text

    # /common/api-server/general/malformed
    # /planning/model/date-range/order
    def test_reversed_dates_are_refused_otherwise(self, thursdays_on_now: Planning) -> None:
        response = weeks_again(
            thursdays_on_now.bruno_client, thursdays_on_now.slug, self.LAST, self.FIRST
        )

        assert response.status_code >= 400
        assert response.status_code != 401
        # Raw: no part of the schedule leaks, in an attribute either.
        assert "Week" not in response.text

    # /planning/ui/page-schedule/new-day
    # /planning/operations/get-schedule/long
    # /planning/operations/get-schedule/schedule
    # /planning/ui/component-weeks/more
    def test_shows_168_dates_without_more_weeks(self, thursdays_on_now: Planning) -> None:
        response = weeks_again(
            thursdays_on_now.bruno_client, thursdays_on_now.slug, self.FIRST, "2027-04-18"
        )

        assert response.status_code == 200
        headings = headings_of(schedule_entries(response.text))
        assert len(headings) == 24
        assert headings[-1] == "Week 15"
        assert not buttons_named(response.text, "More weeks", hidden=True)

    # /planning/operations/get-schedule/long
    def test_more_than_168_dates_are_refused_otherwise(self, thursdays_on_now: Planning) -> None:
        response = weeks_again(
            thursdays_on_now.bruno_client, thursdays_on_now.slug, self.FIRST, "2027-04-19"
        )

        assert response.status_code >= 400
        assert response.status_code != 401
        # Raw: no part of the schedule leaks, in an attribute either.
        assert "Week" not in response.text


class TestObsoleteRegistrations:
    # /planning/ui/component-weeks/obsolete
    # /planning/model/registration/obsolete
    def test_a_registration_whose_slot_was_deleted_shows_on_its_day_marked_obsolete(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(client, planning.bruno, thursday, "10:00", "13:00")
        planning.delete_slot(slot)

        assert day_shown(planning.bruno_client, planning.slug, thursday) == "[Bruno ? obsolete]"

    # /planning/ui/component-weeks/obsolete
    # /planning/model/registration/obsolete
    def test_a_registration_whose_slot_changed_hours_is_obsolete(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")
        planning.delete_slot(slot)
        planning.add_slot("thursday", "10:00", "12:00")

        assert items(day_shown(client, planning.slug, thursday)) == ["[Bruno obsolete]", "[]"]

    # /planning/ui/component-weeks/obsolete
    # /planning/model/registration/obsolete
    def test_a_registration_whose_slot_was_edited_is_obsolete(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")

        planning.edit_slot(slot, "thursday", "14:00", "17:00")

        assert items(day_shown(client, planning.slug, thursday)) == ["[Bruno obsolete]", "[]"]

    # /planning/ui/component-weeks/obsolete
    # /planning/model/registration/obsolete
    def test_a_registration_on_a_date_an_edited_closure_covers_is_obsolete(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        saturday = day_of_week("saturday")
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")
        closure = planning.add_closure(saturday, saturday, "Fête du quartier")

        planning.edit_closure(closure, thursday, thursday, "Fête du quartier")

        entries = schedule_shown(client, planning.slug)
        assert day_in(entries, thursday) == "Closed Fête du quartier [Bruno obsolete]"
        assert day_in(entries, saturday) == "[]"

    # /planning/model/registration/obsolete
    def test_a_cancelled_registration_is_never_obsolete(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        registration = planning.registered(
            planning.bruno_client, planning.bruno, thursday, "10:00", "13:00"
        )
        cancelled(planning, planning.bruno_client, registration)
        planning.delete_slot(slot)

        assert "Bruno" not in str(schedule_shown(client, planning.slug))

    # /planning/model/registration/obsolete
    # /planning/ui/component-weeks/occurrence
    # /planning/model/occurrence/occurs
    def test_comes_back_as_the_occurrences_registration_when_the_slot_does(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")
        planning.delete_slot(slot)
        planning.add_slot("thursday", "10:00", "13:00")

        assert day_shown(client, planning.slug, thursday) == "[Bruno]"

    # /planning/ui/component-weeks/obsolete
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")
        planning.registered(client, planning.bruno, day_of_week("thursday"), "10:00", "13:00")
        planning.delete_slot(slot)
        client.cookies.set("language", "fr")

        assert "[Bruno ? obsolète]" in str(schedule_shown(client, planning.slug))


class TestMoreWeeks:
    # /planning/ui/component-weeks/more
    def test_is_at_the_end(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        main = part(schedule_page(planning.bruno_client, planning.slug), "main")

        assert parse(main).first("section")
        assert button_after_every(main, "More weeks", "section")

    # /planning/ui/component-weeks/more
    # /planning/model/schedule/default-dates
    @pytest.mark.parametrize(
        ("last", "more"), [("2027-04-04", True), ("2027-04-11", False), ("2027-12-31", False)]
    )
    def test_shows_while_the_schedule_holds_fewer_than_24_weeks(
        self, client: Any, new_client: Callable[[], Any], last: str, more: bool
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        period_set(planning, "2026-11-10", last)

        clock.move_to(NOW)
        main = part(schedule_page(planning.bruno_client, planning.slug), "main")

        assert parse(main).first("section")
        assert bool(buttons_named(main, "More weeks")) == more

    # /planning/ui/component-weeks/more
    # /planning/ui/component-weeks/empty
    def test_counts_the_weeks_not_shown(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        period_set(planning, "2026-11-10", "2027-12-31")

        clock.move_to(NOW)
        main = part(schedule_page(planning.bruno_client, planning.slug), "main")

        assert EMPTY in text_of(main)
        assert not buttons_named(main, "More weeks")

    # /planning/ui/page-schedule/more-weeks
    # /planning/ui/page-schedule/more-weeks/schedule
    # /planning/ui/component-weeks/more
    # /planning/model/schedule/more-dates
    # /planning/operations/get-schedule/schedule
    @pytest.mark.parametrize(
        ("last", "count", "more"),
        [("2027-03-14", 23, True), ("2027-03-21", 24, False), ("2027-03-28", 24, False)],
    )
    def test_adds_fewer_to_reach_24_weeks(
        self, thursdays_on_now: Planning, last: str, count: int, more: bool
    ) -> None:
        planning = thursdays_on_now

        response = more_weeks(planning.bruno_client, planning.slug, "2026-11-02", last)

        headings = headings_of(schedule_entries(patched(response)))
        assert len(headings) == count
        assert headings[0] == "Week 45"
        # Weeks 45 to 53 of 2026, then those of 2027.
        assert headings[-1] == f"Week {count - 9}"
        assert bool(buttons_named(patched(response), "More weeks")) == more

    # /planning/operations/get-schedule/long
    def test_shown_weeks_holding_more_than_168_dates_are_refused(
        self, thursdays_on_now: Planning
    ) -> None:
        planning = thursdays_on_now

        text = shown_text(
            more_weeks(planning.bruno_client, planning.slug, "2026-11-02", "2027-04-25")
        )

        assert GENERIC in text
        assert "Week" not in text

    # /planning/ui/page-schedule/more-weeks
    # /planning/ui/page-schedule/more-weeks/schedule
    # /planning/model/schedule/more-dates
    # /planning/operations/get-schedule/schedule
    def test_adds_the_four_weeks_that_follow(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now

        response = more_weeks(planning.bruno_client, planning.slug, "2026-11-02", "2026-12-13")

        entries = schedule_entries(patched(response))
        assert headings_of(entries) == [
            *WEEKS_OPENED,
            "Week 51",
            "Week 52",
            "Week 53",
            "Week 1",
        ]
        assert "Today · Monday 9 November 2026" in entries
        assert len(buttons_named(patched(response), "More weeks")) == 1

    # /planning/ui/page-schedule/more-weeks
    # /planning/ui/page-schedule/more-weeks/schedule
    # /planning/model/schedule/more-dates
    # /planning/operations/get-schedule/schedule
    def test_adds_four_more_each_time(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now

        response = more_weeks(planning.bruno_client, planning.slug, "2026-11-02", "2027-01-10")

        assert headings_of(schedule_entries(patched(response)))[-5:] == [
            "Week 1",
            "Week 2",
            "Week 3",
            "Week 4",
            "Week 5",
        ]
        assert len(headings_of(schedule_entries(patched(response)))) == 14

    # /planning/ui/page-schedule/more-weeks
    # /planning/ui/page-schedule/more-weeks/schedule
    def test_the_weeks_added_show_their_occurrences_closures_and_period_line(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        late_thursday, late_saturday = day_of_week("thursday", 7), day_of_week("saturday", 7)
        planning.registered(planning.bruno_client, planning.bruno, late_thursday, "10:00", "13:00")
        planning.add_closure(late_saturday, late_saturday, "Fête")

        response = more_weeks(
            planning.chloe_client,
            planning.slug,
            day_of_week("monday", -1),
            day_of_week("sunday", 4),
        )

        entries = schedule_entries(patched(response))
        assert len(headings_of(entries)) == 10
        assert day_in(entries, late_thursday) == "[Bruno]"
        assert day_in(entries, late_saturday) == "Closed Fête"

    # /planning/model/date-range/order
    # /common/api-server/general/malformed
    def test_shown_weeks_that_end_before_they_start_are_refused(
        self, thursdays_on_now: Planning
    ) -> None:
        planning = thursdays_on_now

        text = shown_text(
            more_weeks(planning.bruno_client, planning.slug, "2026-12-28", "2026-11-02")
        )

        assert GENERIC in text
        assert "Week" not in text

    # /planning/ui/page-schedule/more-weeks/schedule
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now
        planning.bruno_client.cookies.set("language", "fr")

        response = more_weeks(planning.bruno_client, planning.slug, "2026-11-02", "2026-12-13")
        text = shown_text(response)

        assert headings_of(schedule_entries(patched(response)))[-1] == "Semaine 1"
        assert "Plus de semaines" in text

    # /common/api-server/general/malformed
    @pytest.mark.parametrize(
        "body",
        [
            {"to": "2026-12-13"},
            {"from": "2026-11-02"},
            {"from": "2026-11-02", "to": "13/12/2026"},
            {"from": "", "to": "2026-12-13"},
            {"from": "2026-12-13", "to": "2026-11-02"},
        ],
    )
    def test_a_missing_or_invalid_range_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(client.post(f"/association/{planning.slug}/weeks", json=body))

        assert GENERIC in text
        assert "Week" not in text

    # /planning/operations/get-schedule/member
    # /planning/ui/general/member
    def test_a_non_member_sees_none_of_the_weeks(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")

        response = more_weeks(
            other_user(new_client), planning.slug, day_of_week("monday"), day_of_week("sunday")
        )

        assert GENERIC in shown_text(response)
        # Raw: no part of the schedule leaks, in an attribute either.
        assert "Bruno" not in response.text
        assert "Week" not in response.text

    # /planning/operations/get-schedule/signed-out
    # /common/ui/general/signed-out
    def test_signed_out_leads_to_sign_in(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        response = more_weeks(
            new_client(), planning.slug, day_of_week("monday"), day_of_week("sunday")
        )
        text = shown_text(response)

        assert leaves(response)
        assert "Week" not in text


class TestOwnOccurrences:
    """Which occurrences and obsolete registrations stand out as the user's."""

    # /planning/ui/component-weeks/own
    def test_the_users_registration_stands_out_to_them_alone(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        bruno_day, chloe_day, free_day = thursdays(1, 3)
        planning.registered(planning.bruno_client, planning.bruno, bruno_day, "10:00", "13:00")
        planning.registered(planning.chloe_client, planning.chloe, chloe_day, "10:00", "13:00")

        assert day_shown(planning.bruno_client, planning.slug, chloe_day) == "[Chloé]"
        assert own_shown(planning.bruno_client, planning.slug, bruno_day) == ["Bruno"]
        assert own_shown(planning.bruno_client, planning.slug, chloe_day) == []
        assert own_shown(planning.bruno_client, planning.slug, free_day) == []
        assert own_shown(planning.chloe_client, planning.slug, bruno_day) == []
        assert own_shown(planning.chloe_client, planning.slug, chloe_day) == ["Chloé"]
        assert own_shown(client, planning.slug, bruno_day) == []
        assert own_shown(client, planning.slug, chloe_day) == []

    # /planning/ui/component-weeks/own
    def test_a_registration_proposed_to_the_user_stands_out_to_them(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(client, planning.bruno, thursday, "10:00", "13:00")

        assert own_shown(planning.bruno_client, planning.slug, thursday) == ["Bruno ?"]
        assert day_shown(client, planning.slug, thursday) == "[Bruno ?]"
        assert own_shown(client, planning.slug, thursday) == []

    # /planning/ui/component-weeks/own
    def test_the_users_cancelled_registration_does_not_stand_out(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday, other = thursdays(1, 2)
        registration = planning.registered(
            planning.bruno_client, planning.bruno, thursday, "10:00", "13:00"
        )
        planning.registered(planning.bruno_client, planning.bruno, other, "10:00", "13:00")
        cancelled(planning, planning.bruno_client, registration)

        assert day_shown(planning.bruno_client, planning.slug, thursday) == "[~~Bruno~~]"
        assert own_shown(planning.bruno_client, planning.slug, thursday) == []
        assert own_shown(planning.bruno_client, planning.slug, other) == ["Bruno"]

    # /planning/ui/component-weeks/own
    def test_the_users_obsolete_registration_stands_out_to_them(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")
        planning.delete_slot(slot)

        assert own_shown(planning.bruno_client, planning.slug, thursday) == ["Bruno obsolete"]
        assert day_shown(planning.chloe_client, planning.slug, thursday) == "[Bruno obsolete]"
        assert own_shown(planning.chloe_client, planning.slug, thursday) == []

    # /planning/ui/component-weeks/own
    def test_the_users_past_registration_stands_out_to_them(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        # Noon in Paris on Monday 9 November 2026, then on Friday 13 November.
        clock.move_to(datetime(2026, 11, 9, 11, 0, tzinfo=UTC))
        planning.registered(planning.bruno_client, planning.bruno, "2026-11-12", "10:00", "13:00")
        clock.move_to(datetime(2026, 11, 13, 11, 0, tzinfo=UTC))

        page = part(schedule_page(planning.bruno_client, planning.slug), "main")

        assert not opens_menu(page, "2026-11-12")
        assert own_in(page, "2026-11-12") == ["Bruno"]
        assert own_shown(planning.chloe_client, planning.slug, "2026-11-12") == []

    # /planning/ui/component-weeks/own
    # /planning/ui/page-schedule/more-weeks/schedule
    def test_in_the_weeks_more_weeks_adds(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now
        planning.registered(planning.bruno_client, planning.bruno, "2026-12-17", "10:00", "13:00")

        bruno = more_weeks(planning.bruno_client, planning.slug, "2026-11-02", "2026-12-13")
        chloe = more_weeks(planning.chloe_client, planning.slug, "2026-11-02", "2026-12-13")

        assert own_in(patched(bruno), "2026-12-17") == ["Bruno"]
        assert day_in(schedule_entries(patched(chloe)), "2026-12-17") == "[Bruno]"
        assert own_in(patched(chloe), "2026-12-17") == []

    # /planning/ui/component-weeks/own
    # /planning/ui/page-schedule/new-day
    def test_in_the_weeks_shown_again(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now
        planning.registered(planning.bruno_client, planning.bruno, "2026-11-12", "10:00", "13:00")

        bruno = weeks_again(planning.bruno_client, planning.slug, "2026-11-02", "2026-12-13")
        chloe = weeks_again(planning.chloe_client, planning.slug, "2026-11-02", "2026-12-13")

        assert bruno.status_code == 200
        assert own_in(bruno.text, "2026-11-12") == ["Bruno"]
        assert day_in(schedule_entries(chloe.text), "2026-11-12") == "[Bruno]"
        assert own_in(chloe.text, "2026-11-12") == []

    # /planning/ui/component-weeks/own
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_an_occurrence_the_user_signs_up_for_stands_out_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")

        response = sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")

        assert day_in(schedule_entries(patched(response)), thursday) == "[Bruno]"
        assert own_in(patched(response), thursday) == ["Bruno"]


Marked = tuple[str, list[tuple[str | None, str | None]]]


def marked_in(fragment: str, day: str, group: str | None = None) -> list[Marked]:
    """Each occurrence or obsolete registration on `day`, in a piece of the Schedule, as its text
    and the title and accessible name of each icon it has: an element in it with an
    aria-label. The day is the group labelled `group`, or else as day_label gives it."""
    name = group or day_label(day)
    groups = [
        e
        for e in parse(fragment).elements()
        if e.get("role") == "group" and e.get("aria-label") == name
    ]
    assert len(groups) == 1, (day, fragment)
    return [
        (
            item.text,
            [(e.get("title"), e.get("aria-label")) for e in item.elements() if e.has("aria-label")],
        )
        for item in groups[0].elements("li")
    ]


def marked_shown(as_client: Any, slug: str, day: str, group: str | None = None) -> list[Marked]:
    """What marked_in reads on the Schedule as it opens."""
    return marked_in(part(schedule_page(as_client, slug), "main"), day, group)


def absent(text: str) -> tuple[str, str]:
    """An absence icon whose text, as title and accessible name, is `text`."""
    return (text, text)


class TestOwnAbsent:
    """The absence icon on the user's own occurrences that one of their absences covers."""

    # /planning/ui/component-weeks/own-absent
    # /planning/model/absence/covers
    def test_the_users_occurrence_an_absence_covers_has_the_absence_icon(
        self, thursdays_on_now: Planning
    ) -> None:
        planning = thursdays_on_now
        add_absence(planning.bruno_client, planning, "2026-11-10", "2026-11-12")
        planning.registered(planning.bruno_client, planning.bruno, "2026-11-12", "10:00", "13:00")
        planning.registered(planning.bruno_client, planning.bruno, "2026-11-19", "10:00", "13:00")

        bruno, slug = planning.bruno_client, planning.slug
        icon = absent("Absent Tue 10 Nov 2026 – Thu 12 Nov 2026")
        assert marked_shown(bruno, slug, "2026-11-12") == [("Bruno", [icon])]
        assert marked_shown(bruno, slug, "2026-11-19") == [("Bruno", [])]
        assert own_shown(bruno, slug, "2026-11-12") == ["Bruno"]

    # /planning/ui/component-weeks/own-absent
    def test_a_proposed_registration_on_a_single_day_absence(
        self, thursdays_on_now: Planning
    ) -> None:
        planning = thursdays_on_now
        add_absence(planning.bruno_client, planning, "2026-11-26", "2026-11-26")
        planning.registered(planning.alice_client, planning.bruno, "2026-11-26", "10:00", "13:00")

        marked = marked_shown(planning.bruno_client, planning.slug, "2026-11-26")

        assert marked == [("Bruno ?", [absent("Absent Thu 26 Nov 2026")])]

    # /planning/ui/component-weeks/own-absent
    def test_only_the_user_sees_it_on_their_own(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now
        add_absence(planning.bruno_client, planning, "2026-11-12", "2026-11-12")
        add_absence(planning.chloe_client, planning, "2026-11-12", "2026-11-19")
        planning.registered(planning.bruno_client, planning.bruno, "2026-11-12", "10:00", "13:00")
        planning.registered(planning.bruno_client, planning.bruno, "2026-11-19", "10:00", "13:00")

        slug = planning.slug
        assert marked_shown(planning.chloe_client, slug, "2026-11-12") == [("Bruno", [])]
        assert marked_shown(planning.chloe_client, slug, "2026-11-19") == [("Bruno", [])]
        assert marked_shown(planning.alice_client, slug, "2026-11-12") == [("Bruno", [])]
        assert marked_shown(planning.bruno_client, slug, "2026-11-19") == [("Bruno", [])]
        icon = absent("Absent Thu 12 Nov 2026")
        assert marked_shown(planning.bruno_client, slug, "2026-11-12") == [("Bruno", [icon])]

    # /planning/ui/component-weeks/own-absent
    # /planning/model/absence/covers
    def test_not_on_a_cancelled_or_obsolete_registration(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now
        add_absence(planning.bruno_client, planning, "2026-11-12", "2026-11-19")
        bruno = planning.bruno_client
        cancelled_one = planning.registered(bruno, planning.bruno, "2026-11-12", "10:00", "13:00")
        planning.cancel(bruno, cancelled_one)
        slot = planning.add_slot("thursday", "15:00", "16:00")
        planning.registered(bruno, planning.bruno, "2026-11-19", "15:00", "16:00")
        planning.delete_slot(slot)
        planning.registered(bruno, planning.bruno, "2026-11-19", "10:00", "13:00")

        icon = absent("Absent Thu 12 Nov 2026 – Thu 19 Nov 2026")
        assert marked_shown(bruno, planning.slug, "2026-11-12") == [("Bruno", [])]
        assert marked_shown(bruno, planning.slug, "2026-11-19") == [
            ("Bruno", [icon]),
            ("Bruno obsolete", []),
        ]

    # /planning/ui/component-weeks/own-absent
    # /planning/model/absence/covers
    def test_not_for_an_absence_in_another_association(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now
        other = create_association(planning.bruno_client, "Repair Café Belleville")
        add_absence_of(planning.bruno_client, other, "2026-11-12", "2026-11-12")
        planning.registered(planning.bruno_client, planning.bruno, "2026-11-12", "10:00", "13:00")

        marked = marked_shown(planning.bruno_client, planning.slug, "2026-11-12")

        assert marked == [("Bruno", [])]

    # /planning/ui/component-weeks/own-absent
    # /planning/ui/page-schedule/more-weeks/schedule
    def test_in_the_weeks_more_weeks_adds(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now
        add_absence(planning.bruno_client, planning, "2026-12-17", "2026-12-17")
        planning.registered(planning.bruno_client, planning.bruno, "2026-12-17", "10:00", "13:00")

        response = more_weeks(planning.bruno_client, planning.slug, "2026-11-02", "2026-12-13")

        assert marked_in(patched(response), "2026-12-17") == [
            ("Bruno", [absent("Absent Thu 17 Dec 2026")])
        ]

    # /planning/ui/component-weeks/own-absent
    # /planning/ui/page-schedule/new-day
    def test_in_the_weeks_shown_again(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now
        add_absence(planning.bruno_client, planning, "2026-11-12", "2026-11-12")
        planning.registered(planning.bruno_client, planning.bruno, "2026-11-12", "10:00", "13:00")

        bruno = weeks_again(planning.bruno_client, planning.slug, "2026-11-02", "2026-12-13")

        assert bruno.status_code == 200
        assert marked_in(bruno.text, "2026-11-12") == [
            ("Bruno", [absent("Absent Thu 12 Nov 2026")])
        ]

    # /planning/ui/component-weeks/own-absent
    # /core/ui/component-header/language-change
    def test_in_french(self, thursdays_on_now: Planning) -> None:
        planning = thursdays_on_now
        add_absence(planning.bruno_client, planning, "2026-11-10", "2026-11-12")
        planning.registered(planning.bruno_client, planning.bruno, "2026-11-12", "10:00", "13:00")
        planning.bruno_client.cookies.set("language", "fr")

        marked = marked_shown(planning.bruno_client, planning.slug, "2026-11-12", "jeu. 12 nov.")

        assert marked == [("Bruno", [absent("Absent du mar. 10 nov. 2026 au jeu. 12 nov. 2026")])]
