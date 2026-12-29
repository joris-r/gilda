# ruff: noqa: RUF001  (times and dates are written with an en dash, as the screen shows them)
from collections.abc import Callable
from datetime import date, timedelta
from typing import Any

import pytest

from tests.conftest import clock
from tests.core.conftest import (
    SIGN_IN_TITLE,
    delete_association,
    patched,
    unique_slug,
)
from tests.page import (
    Element,
    buttons_named,
    current_tabs,
    dialog_named,
    dialog_opened_by,
    fields_labelled,
    header_path,
    header_path_links,
    header_tabs,
    heading_of,
    links_named,
    parse,
)
from tests.planning.conftest import (
    GENERIC,
    MONTHS,
    Planning,
    add_absence,
    add_absence_of,
    add_absence_on_screen,
    add_slot,
    availability_lines,
    availability_page,
    availability_section,
    create_association,
    delete_absence,
    delete_note,
    edit_absence,
    lines_of,
    notes_offered,
    part,
    preferences_stored,
    save_note,
    section_of,
    selected_option,
    set_my_preference,
    shown_text,
    sign_up,
    text_of,
    unique_email,
    write_note,
)

NAME = "Jardin partagé des Lilas"
UNKNOWN = "This association does not exist or you are not a member."
UNKNOWN_ID = "00000000-0000-4000-8000-000000000000"
THU = "Thu 10:00–13:00"
ORDER = "The end date can't be before the start date."
PAST = "The end date can't be before today."
OVERLAP = "This absence overlaps another one."


def preferences_shown(
    client: Any, slug: str, heading: str = "My preferences"
) -> list[tuple[str, str]]:
    """Each line of My preferences: its slot, and the value its selector shows."""
    section = section_of(availability_page(client, slug), heading)
    lines = []
    for item in parse(section).outermost("li"):
        selects = list(item.elements("select"))
        assert len(selects) == 1, item
        slot = item.text_with(lambda e: "" if e.tag == "select" else None)
        lines.append((slot, selected_option(selects[0].html)[1]))
    return lines


def selector_labels(client: Any, slug: str, heading: str = "My preferences") -> list[str]:
    """The labels of the options of the first selector of My preferences, in order."""
    select = parse(section_of(availability_page(client, slug), heading)).first("select")
    return [option.text for option in select.elements("option")]


def chosen(planning: Planning, as_client: Any, slot: dict[str, Any], value: str) -> None:
    text = shown_text(set_my_preference(as_client, planning.slug, slot["id"], value))
    assert GENERIC not in text, text


def stored(planning: Planning) -> set[tuple[str, str, str]]:
    """The preferences of the association, as Alice's Members' preferences shows them."""
    return preferences_stored(planning.alice_client, planning.slug)


def other_user(new_client: Callable[[], Any]) -> Any:
    """Zoé, signed in on her own client, who is not a member."""
    other = new_client()
    sign_up(other, "Zoé", unique_email("Zoe"))
    return other


class TestMyPreferences:
    # /planning/ui/page-my-availability/preferences
    # /planning/ui/page-my-availability/slot
    def test_lists_each_slot_with_its_selector(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")

        assert preferences_shown(planning.bruno_client, planning.slug) == [
            ("Thursday 10:00–13:00", "—"),
            ("Saturday 10:00–13:00", "—"),
        ]

    # /planning/ui/page-my-availability/preferences
    def test_slots_are_listed_by_weekday_then_start(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("saturday", "10:00", "13:00")
        planning.add_slot("thursday", "13:00", "16:00")
        planning.add_slot("monday", "18:30", "20:15")
        planning.add_slot("thursday", "10:00", "13:00")

        assert [slot for slot, _ in preferences_shown(planning.bruno_client, planning.slug)] == [
            "Monday 18:30–20:15",
            "Thursday 10:00–13:00",
            "Thursday 13:00–16:00",
            "Saturday 10:00–13:00",
        ]

    # /planning/ui/component-preference/choice
    def test_the_selector_offers_none_preferred_possible_and_unavailable(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        assert selector_labels(planning.bruno_client, planning.slug) == [
            "—",
            "Preferred",
            "Possible",
            "Unavailable",
        ]

    # /planning/ui/page-my-availability/preferences
    # /planning/operations/show-availability/shown
    # /planning/ui/page-my-availability/preference
    # /planning/ui/page-my-availability/current
    # /planning/ui/page-my-availability/show/shown
    def test_each_selector_shows_the_members_own_preference(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        saturday = planning.add_slot("saturday", "10:00", "13:00")
        chosen(planning, planning.bruno_client, thursday, "preferred")
        chosen(planning, planning.chloe_client, saturday, "unavailable")
        chosen(planning, planning.chloe_client, thursday, "possible")

        assert preferences_shown(planning.bruno_client, planning.slug) == [
            ("Thursday 10:00–13:00", "Preferred"),
            ("Saturday 10:00–13:00", "—"),
        ]
        assert preferences_shown(planning.chloe_client, planning.slug) == [
            ("Thursday 10:00–13:00", "Possible"),
            ("Saturday 10:00–13:00", "Unavailable"),
        ]

    # /planning/ui/page-my-availability/preferences
    # /planning/operations/show-availability/shown
    def test_a_manager_sees_their_own_preferences_too(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen(planning, planning.bruno_client, thursday, "unavailable")
        chosen(planning, client, thursday, "possible")

        assert preferences_shown(client, planning.slug) == [("Thursday 10:00–13:00", "Possible")]

    # /planning/ui/page-my-availability/preferences
    def test_without_a_slot_shows_none(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        page = availability_page(planning.bruno_client, planning.slug)

        assert text_of(section_of(page, "My preferences")) == "My preferences None"

    # /planning/ui/page-my-availability/preferences
    def test_shows_only_the_slots_of_its_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        other = create_association(client, "Repair Café Belleville")
        add_slot(client, other, "saturday", "14:00", "18:00")

        assert preferences_shown(client, planning.slug) == [("Thursday 10:00–13:00", "—")]

    # /core/ui/component-header/language-change
    # /planning/ui/page-my-availability/preferences
    # /planning/ui/component-preference/choice
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen(planning, planning.bruno_client, thursday, "preferred")
        planning.bruno_client.cookies.set("language", "fr")

        assert preferences_shown(planning.bruno_client, planning.slug, "Mes préférences") == [
            ("Jeudi 10:00–13:00", "Préféré")
        ]
        labels = selector_labels(planning.bruno_client, planning.slug, "Mes préférences")
        assert labels == ["—", "Préféré", "Possible", "Indisponible"]

    # /core/ui/component-header/language-change
    # /planning/ui/page-my-availability/preferences
    def test_without_a_slot_shows_none_in_french(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        client.cookies.set("language", "fr")

        page = availability_page(client, planning.slug)

        assert text_of(section_of(page, "Mes préférences")) == "Mes préférences Aucun"

    # /core/ui/page-sign-in
    # /planning/operations/show-availability/signed-out
    def test_signed_out_shows_sign_in(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        response = new_client().get(f"/association/{planning.slug}/availability")

        assert response.status_code == 200
        assert heading_of(response.text) == SIGN_IN_TITLE
        # Raw: the association's name leaks nowhere, in an attribute either.
        assert NAME not in response.text


class TestMyAvailabilityHeader:
    # /core/ui/component-header/path
    # /core/ui/component-header/home
    # /core/ui/component-header/name
    # /planning/ui/page-my-availability/header
    # /core/ui/component-header/home-click
    # /core/ui/component-header/name-click
    # /core/ui/component-header/menu
    def test_shows_the_path_from_my_associations_to_the_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        page = availability_page(planning.bruno_client, planning.slug)

        assert header_path(page) == ["My associations", NAME]
        assert header_path_links(page) == {
            "My associations": "/",
            NAME: f"/association/{planning.slug}",
        }
        assert "Bruno" in text_of(part(page, "header"))

    # /core/ui/component-header/tabs
    def test_shows_the_tabs_with_my_availability_current(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        here = f"/association/{planning.slug}"

        page = availability_page(client, planning.slug)

        assert header_tabs(page) == [
            ("Schedule", here),
            ("My availability", f"{here}/availability"),
            ("Slots", f"{here}/slots"),
            ("Association", f"{here}/association"),
        ]
        assert current_tabs(page) == ["My availability"]

    # /planning/ui/page-my-availability/preferences
    def test_the_path_and_tabs_stand_for_the_title(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        main = text_of(part(availability_page(client, planning.slug), "main"))

        assert "My preferences" in main
        assert "My availability" not in main
        assert NAME not in main

    # /core/ui/component-header/tabs
    # /core/ui/component-header/language-change
    def test_in_french_the_tab_is_mes_disponibilites(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        client.cookies.set("language", "fr")

        page = availability_page(client, planning.slug)

        assert current_tabs(page) == ["Mes disponibilités"]


class TestUnknownAssociation:
    # /core/ui/page-unknown-association/message
    # /core/ui/page-unknown-association/back
    # /core/ui/page-unknown-association/back-click
    # /core/ui/page-unknown-association/status
    # /planning/ui/page-my-availability/show
    # /planning/ui/page-my-availability/show/member
    # /planning/operations/show-availability/member
    def test_an_unknown_slug_says_so_with_a_way_back_to_my_associations(self, client: Any) -> None:
        sign_up(client, "Alice")

        response = client.get(f"/association/{unique_slug()}/availability")

        assert response.status_code == 200
        main = part(response.text, "main")
        assert UNKNOWN in text_of(main)
        assert "/" in [link.get("href") for link in links_named(main, "Back to My associations")]
        assert "Page not found" not in text_of(response.text)

    # /core/ui/page-unknown-association/message
    # /planning/ui/page-my-availability/show/member
    # /planning/operations/show-availability/member
    def test_an_association_of_others_says_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        response = other_user(new_client).get(f"/association/{planning.slug}/availability")

        assert response.status_code == 200
        assert UNKNOWN in text_of(response.text)
        # Raw: neither the association's name nor its slots leak, in an attribute either.
        assert NAME not in response.text
        assert "Thursday" not in response.text

    # /core/ui/page-unknown-association/message
    # /planning/ui/page-my-availability/show/member
    # /planning/operations/show-availability/member
    def test_a_deleted_association_says_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        shown_text(delete_association(client, planning.slug))

        response = planning.bruno_client.get(f"/association/{planning.slug}/availability")

        assert response.status_code == 200
        assert UNKNOWN in text_of(response.text)

    # /core/ui/component-header/language-change
    # /core/ui/page-unknown-association/message
    def test_follows_the_language(self, client: Any) -> None:
        sign_up(client, "Alice")
        client.cookies.set("language", "fr")

        page = client.get(f"/association/{unique_slug()}/availability").text

        assert "Cette association n'existe pas ou vous n'en êtes pas membre." in text_of(page)


class TestChoosingAPreference:
    # /planning/ui/component-preference/choice-change
    # /planning/operations/set-preference/set
    @pytest.mark.parametrize(
        ("value", "label"),
        [("preferred", "Preferred"), ("possible", "Possible"), ("unavailable", "Unavailable")],
    )
    def test_saves_it_at_once(
        self, client: Any, new_client: Callable[[], Any], value: str, label: str
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")

        chosen(planning, planning.bruno_client, thursday, value)

        assert preferences_shown(planning.bruno_client, planning.slug) == [
            ("Thursday 10:00–13:00", label)
        ]
        assert stored(planning) == {("Bruno", THU, value)}

    # /planning/operations/set-preference/set
    def test_replaces_the_previous_one(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen(planning, planning.bruno_client, thursday, "preferred")

        chosen(planning, planning.bruno_client, thursday, "unavailable")

        assert stored(planning) == {("Bruno", THU, "unavailable")}

    # /planning/ui/component-preference/choice-change
    # /planning/operations/set-preference/deleted
    def test_none_deletes_it(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen(planning, planning.bruno_client, thursday, "preferred")

        chosen(planning, planning.bruno_client, thursday, "")

        assert preferences_shown(planning.bruno_client, planning.slug) == [
            ("Thursday 10:00–13:00", "—")
        ]
        assert stored(planning) == set()

    # /planning/operations/set-preference/deleted
    def test_none_without_a_preference_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")

        chosen(planning, planning.bruno_client, thursday, "")

        assert stored(planning) == set()

    # /planning/operations/show-availability/shown
    # /planning/operations/set-preference/set
    def test_sets_only_the_members_own_preference_on_that_slot(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        chosen(planning, planning.chloe_client, thursday, "possible")

        chosen(planning, planning.bruno_client, thursday, "preferred")

        assert stored(planning) == {
            ("Bruno", THU, "preferred"),
            ("Chloé", THU, "possible"),
        }
        assert ("Saturday 10:00–13:00", "—") in preferences_shown(
            planning.bruno_client, planning.slug
        )

    # /planning/operations/show-availability/shown
    # /planning/operations/set-preference/set
    def test_a_manager_sets_their_own(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")

        chosen(planning, client, thursday, "possible")

        assert stored(planning) == {("Alice", THU, "possible")}

    # /common/api-server/general/malformed
    @pytest.mark.parametrize("body", [{"value": "maybe"}, {"value": None}, {}])
    def test_a_missing_or_invalid_value_shows_the_generic_error_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen(planning, planning.bruno_client, thursday, "preferred")

        response = planning.bruno_client.post(
            f"/association/{planning.slug}/availability/preferences/{thursday['id']}", json=body
        )

        assert GENERIC in shown_text(response)
        assert stored(planning) == {("Bruno", THU, "preferred")}

    # /planning/ui/component-preference/choice-change/unknown
    # /planning/ui/page-my-availability/failed
    # /planning/operations/set-preference/unknown
    def test_an_unknown_slot_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        response = set_my_preference(planning.bruno_client, planning.slug, UNKNOWN_ID, "preferred")
        text = shown_text(response)

        assert GENERIC in text
        assert stored(planning) == set()

    # /planning/ui/component-preference/choice-change/unknown
    # /planning/ui/page-my-availability/failed
    # /planning/operations/set-preference/unknown
    def test_a_slot_of_another_association_shows_the_generic_error_and_sets_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville")
        slot = add_slot(client, other, "saturday", "14:00", "18:00")

        text = shown_text(set_my_preference(client, planning.slug, slot["id"], "preferred"))

        assert GENERIC in text
        assert preferences_stored(client, other["slug"]) == set()

    # /planning/operations/set-preference/member
    def test_a_non_member_sets_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")

        set_my_preference(other_user(new_client), planning.slug, thursday["id"], "preferred")

        assert stored(planning) == set()

    # /planning/ui/component-preference/choice-change/member
    # /planning/operations/set-preference/member
    def test_a_non_member_deletes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen(planning, planning.bruno_client, thursday, "preferred")

        text = shown_text(
            set_my_preference(other_user(new_client), planning.slug, thursday["id"], "")
        )

        assert GENERIC in text
        assert stored(planning) == {("Bruno", THU, "preferred")}


NOV = "Mon 9 Nov 2037 – Sun 15 Nov 2037"
DEC = "Mon 21 Dec 2037 – Sun 3 Jan 2038"
NOTE = "Always group my registrations in pairs."


def absences_shown(as_client: Any, slug: str) -> list[str]:
    return availability_lines(as_client, slug, "Absences")


def note_shown(as_client: Any, slug: str) -> str:
    """The text of the Note for the managers section, its title included."""
    return availability_section(as_client, slug, "Note for the managers")


def iso_of(shown_date: str) -> str:
    """The ISO date of a date as My availability shows it, e.g. "Mon 9 Nov 2037"."""
    _, day, month, year = shown_date.split()
    return date(int(year), MONTHS.index(month) + 1, int(day)).isoformat()


def absences_stored(planning: Planning) -> set[tuple[str, str, str]]:
    """The absences of Alice, Bruno and Chloé, each as their own My availability lists it: the
    user's id, then its first and last dates. The tests' absences end after today, so all
    show."""
    stored = set()
    for user, as_client in (
        (planning.alice, planning.alice_client),
        (planning.bruno, planning.bruno_client),
        (planning.chloe, planning.chloe_client),
    ):
        for line in absences_shown(as_client, planning.slug):
            first, _, last = line.partition(" – ")
            stored.add((user["id"], iso_of(first), iso_of(last or first)))
    return stored


def notes_stored(planning: Planning) -> dict[str, str]:
    """The note of each member, as a manager's Schedule menu shows them."""
    return notes_offered(planning)


def paris_today() -> date:
    return clock.today("Europe/Paris")


def dialog_titled(page: str, title: str) -> str:
    """The HTML of the dialog of the page named `title`, with only what it shows."""
    return dialog_named(page, title).html


def section_icons(as_client: Any, slug: str, heading: str, name: str) -> list[Element]:
    """The icons `name` that the `heading` section of My availability shows."""
    return buttons_named(section_of(availability_page(as_client, slug), heading), name)


def other_associations_absence(alice_client: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """Another association of Alice's, with her absence of NOV in it."""
    other = create_association(alice_client, "Repair Café Belleville", unique_slug())
    return other, add_absence_of(alice_client, other, "2037-11-09", "2037-11-15")


class TestAbsences:
    # /planning/ui/page-my-availability/absences
    # /planning/ui/page-my-availability/absence
    # /planning/ui/page-my-availability/show/shown
    def test_lists_them_by_first_date_with_their_dates(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-12-21", "2038-01-03")
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        assert absences_shown(planning.bruno_client, planning.slug) == [NOV, DEC]

    # /planning/ui/page-my-availability/absence
    def test_an_absence_of_one_day_shows_one_date(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-09")

        assert absences_shown(planning.bruno_client, planning.slug) == ["Mon 9 Nov 2037"]

    # /planning/ui/page-my-availability/absences
    def test_without_an_absence_shows_none(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        assert absences_shown(planning.bruno_client, planning.slug) == []
        assert "None" in availability_section(planning.bruno_client, planning.slug, "Absences")

    # /planning/ui/page-my-availability/absences
    # /planning/operations/show-availability/shown
    def test_lists_only_the_members_own(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        add_absence(planning.chloe_client, planning, "2037-12-21", "2038-01-03")

        assert absences_shown(planning.bruno_client, planning.slug) == [NOV]
        assert absences_shown(planning.chloe_client, planning.slug) == [DEC]
        assert absences_shown(client, planning.slug) == []

    # /planning/ui/page-my-availability/absences
    # /planning/operations/show-availability/shown
    def test_a_manager_sees_their_own(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        add_absence(client, planning, "2037-11-09", "2037-11-15")

        assert absences_shown(client, planning.slug) == [NOV]

    # /planning/ui/page-my-availability/absences
    # /planning/operations/show-availability/shown
    def test_shows_only_the_absences_of_its_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(client, planning, "2037-12-21", "2038-01-03")
        other, _ = other_associations_absence(client)

        assert absences_shown(client, planning.slug) == [DEC]
        assert absences_shown(client, other["slug"]) == [NOV]

    # /planning/ui/page-my-availability/absences
    # /planning/operations/show-availability/shown
    def test_lists_them_from_those_ending_today_on(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        first = paris_today()
        add_absence(client, planning, first.isoformat(), (first + timedelta(days=4)).isoformat())
        # 29 days pass: that absence ended long ago; the next one ends today.
        clock.shift(timedelta(days=29))
        last = paris_today()
        add_absence(client, planning, (last - timedelta(days=6)).isoformat(), last.isoformat())
        # A day passes: that absence now ended yesterday.
        clock.shift(timedelta(days=1))
        today = paris_today()
        week_ago = today - timedelta(days=7)
        add_absence(client, planning, week_ago.isoformat(), today.isoformat())
        add_absence(client, planning, "2037-11-09", "2037-11-15")

        shown_lines = absences_shown(client, planning.slug)

        assert len(shown_lines) == 2
        assert shown_lines[1] == NOV
        assert shown_lines[0].startswith(f"{week_ago:%a} {week_ago.day} {week_ago:%b %Y} – ")

    # /core/ui/component-header/language-change
    # /planning/ui/page-my-availability/absence
    # /planning/ui/page-my-availability/add-absence
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        add_absence(client, planning, "2037-11-09", "2037-11-15")
        client.cookies.set("language", "fr")

        assert absences_shown(client, planning.slug) == ["lun. 9 nov. 2037 – dim. 15 nov. 2037"]
        main = text_of(part(availability_page(client, planning.slug), "main"))
        assert "Ajouter une absence" in main

    # /core/ui/component-header/language-change
    # /planning/ui/page-my-availability/absences
    def test_without_an_absence_shows_none_in_french(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        client.cookies.set("language", "fr")

        assert "Aucune" in availability_section(client, planning.slug, "Absences")


class TestAbsencesDialogs:
    # /planning/ui/page-my-availability/add-absence
    @pytest.mark.parametrize("who", ["manager", "volunteer"])
    def test_shows_add_an_absence(
        self, client: Any, new_client: Callable[[], Any], who: str
    ) -> None:
        planning = Planning(client, new_client)
        as_client = client if who == "manager" else planning.bruno_client

        section = section_of(availability_page(as_client, planning.slug), "Absences")

        assert buttons_named(section, "+ Add an absence")

    # /planning/ui/page-my-availability/add-absence-dialog
    # /planning/ui/dialog-add-an-absence/title
    # /planning/ui/dialog-add-an-absence/first
    # /planning/ui/dialog-add-an-absence/last
    # /planning/ui/dialog-add-an-absence/add
    # /common/ui/general/form
    def test_the_add_an_absence_dialog_has_its_title_fields_and_buttons(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        page = availability_page(planning.bruno_client, planning.slug)
        form = dialog_titled(page, "Add an absence")

        assert [b.get("aria-label") for b in buttons_named(form, "Close")] == ["Close"]
        assert fields_labelled(form, "From")
        assert fields_labelled(form, "To")
        assert buttons_named(form, "Add absence")
        assert buttons_named(form, "Cancel")

    # /planning/ui/page-my-availability/edit-absence
    # /planning/ui/page-my-availability/delete-absence
    @pytest.mark.parametrize("who", ["manager", "volunteer"])
    def test_each_absence_has_its_edit_and_delete_icons(
        self, client: Any, new_client: Callable[[], Any], who: str
    ) -> None:
        planning = Planning(client, new_client)
        as_client = client if who == "manager" else planning.bruno_client
        add_absence(as_client, planning, "2037-11-09", "2037-11-15")
        add_absence(as_client, planning, "2037-12-21", "2038-01-03")

        assert len(section_icons(as_client, planning.slug, "Absences", "Edit the absence")) == 2
        assert len(section_icons(as_client, planning.slug, "Absences", "Delete the absence")) == 2

    # /planning/ui/page-my-availability/edit-absence-dialog
    # /planning/ui/dialog-edit-the-absence/title
    # /planning/ui/dialog-edit-the-absence/first
    # /planning/ui/dialog-edit-the-absence/last
    # /planning/ui/dialog-edit-the-absence/save
    def test_the_edit_dialog_is_edit_the_absence_with_save(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        page = availability_page(planning.bruno_client, planning.slug)
        form = dialog_titled(page, "Edit the absence")

        assert fields_labelled(form, "From")
        assert fields_labelled(form, "To")
        assert buttons_named(form, "Save")

    # /planning/ui/page-my-availability/delete-absence-dialog
    # /planning/ui/page-my-availability/delete-absence-click
    # /planning/ui/dialog-delete-the-absence/question
    # /planning/ui/dialog-delete-the-absence/confirm
    # /common/ui/general/confirmation
    @pytest.mark.parametrize(
        ("first", "last", "question"),
        [
            ("2037-11-09", "2037-11-15", f"Delete the absence of {NOV}?"),
            ("2037-11-09", "2037-11-09", "Delete the absence of Mon 9 Nov 2037?"),
        ],
    )
    def test_the_delete_icon_asks_with_its_dates(
        self, client: Any, new_client: Callable[[], Any], first: str, last: str, question: str
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, first, last)

        page = availability_page(planning.bruno_client, planning.slug)

        [icon] = buttons_named(part(page, "main"), "Delete the absence")
        assert icon.get("data-question") == question
        dialog = dialog_opened_by(page, icon)
        assert buttons_named(dialog.html, "Delete")

    # /core/ui/component-header/language-change
    # /planning/ui/dialog-add-an-absence/title
    # /planning/ui/dialog-add-an-absence/add
    # /planning/ui/dialog-delete-the-absence/question
    # /planning/ui/page-my-availability/edit-absence
    # /planning/ui/page-my-availability/delete-absence
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        add_absence(client, planning, "2037-11-09", "2037-11-15")
        client.cookies.set("language", "fr")

        page = availability_page(client, planning.slug)

        assert buttons_named(dialog_named(page, "Ajouter une absence").html, "Ajouter l'absence")
        assert buttons_named(part(page, "main"), "Modifier l'absence")
        [icon] = buttons_named(part(page, "main"), "Supprimer l'absence")
        question = "Supprimer l'absence du lun. 9 nov. 2037 – dim. 15 nov. 2037 ?"
        assert icon.get("data-question") == question


class TestAddingAnAbsence:
    # /planning/ui/dialog-add-an-absence/submit
    # /planning/operations/add-absence/added
    # /planning/ui/page-my-availability/refresh
    # /planning/ui/page-my-availability/refresh/shown
    # /planning/ui/page-my-availability/absences
    def test_adds_it_and_the_list_shows_it_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-12-21", "2038-01-03")

        bruno = planning.bruno_client
        response = add_absence_on_screen(bruno, planning.slug, "2037-11-09", "2037-11-15")
        text = shown_text(response)

        assert GENERIC not in text
        assert NOV in lines_of(patched(response))
        assert absences_shown(planning.bruno_client, planning.slug) == [NOV, DEC]
        assert (planning.bruno["id"], "2037-11-09", "2037-11-15") in absences_stored(planning)

    # /planning/operations/add-absence/added
    def test_accepts_a_single_day(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        text = shown_text(add_absence_on_screen(client, planning.slug, "2037-11-09", "2037-11-09"))

        assert GENERIC not in text
        assert absences_stored(planning) == {(planning.alice["id"], "2037-11-09", "2037-11-09")}

    # /planning/operations/add-absence/added
    # /planning/operations/show-availability/shown
    def test_adds_only_the_members_own(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        chloe = planning.chloe_client
        shown_text(add_absence_on_screen(chloe, planning.slug, "2037-11-09", "2037-11-15"))

        assert absences_stored(planning) == {(planning.chloe["id"], "2037-11-09", "2037-11-15")}
        assert absences_shown(planning.bruno_client, planning.slug) == []

    # /planning/ui/dialog-add-an-absence/submit/dates
    @pytest.mark.parametrize(
        "body",
        [
            {"last": "2037-11-15"},
            {"first": "2037-11-09"},
            {"first": "", "last": "2037-11-15"},
            {"first": "09/11/2037", "last": "2037-11-15"},
        ],
    )
    def test_a_missing_or_invalid_field_shows_the_generic_error_and_adds_nothing(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, str]
    ) -> None:
        planning = Planning(client, new_client)

        path = f"/association/{planning.slug}/availability/absences"
        text = shown_text(planning.bruno_client.post(path, json=body))

        assert GENERIC in text
        assert absences_stored(planning) == set()

    # /planning/operations/add-absence/member
    # /planning/model/planning/absence-member
    def test_a_non_member_adds_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        add_absence_on_screen(other_user(new_client), planning.slug, "2037-11-09", "2037-11-15")

        assert absences_stored(planning) == set()

    # /planning/ui/dialog-add-an-absence/submit/dates
    # /planning/model/date-range/order
    def test_last_before_first_says_so_and_adds_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(
            add_absence_on_screen(planning.bruno_client, planning.slug, "2037-11-16", "2037-11-15")
        )

        assert ORDER in text
        assert GENERIC not in text
        assert absences_stored(planning) == set()

    # /planning/ui/dialog-add-an-absence/submit/dates
    # /planning/model/date-range/order
    def test_last_before_first_and_before_today_says_the_order_not_the_past(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        today = paris_today()
        first = (today - timedelta(days=2)).isoformat()
        last = (today - timedelta(days=5)).isoformat()

        text = shown_text(add_absence_on_screen(planning.bruno_client, planning.slug, first, last))

        assert ORDER in text
        assert PAST not in text
        assert absences_stored(planning) == set()

    # /planning/ui/dialog-add-an-absence/submit/dates
    # /planning/model/date-range/order
    def test_one_day_is_not_a_reversed_range(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(
            add_absence_on_screen(planning.bruno_client, planning.slug, "2037-11-15", "2037-11-15")
        )

        assert ORDER not in text
        assert absences_stored(planning) == {(planning.bruno["id"], "2037-11-15", "2037-11-15")}

    # /planning/ui/dialog-add-an-absence/submit/past
    # /planning/operations/add-absence/past
    def test_last_before_today_says_so_and_adds_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        today = paris_today()
        first = (today - timedelta(days=7)).isoformat()
        yesterday = (today - timedelta(days=1)).isoformat()

        text = shown_text(
            add_absence_on_screen(planning.bruno_client, planning.slug, first, yesterday)
        )

        assert PAST in text
        assert GENERIC not in text
        assert absences_stored(planning) == set()

    # /planning/operations/add-absence/past
    # /planning/operations/add-absence/added
    @pytest.mark.parametrize("days_before_first", [0, 3])
    def test_last_today_is_added(
        self, client: Any, new_client: Callable[[], Any], days_before_first: int
    ) -> None:
        planning = Planning(client, new_client)
        today = paris_today()
        first = (today - timedelta(days=days_before_first)).isoformat()

        text = shown_text(
            add_absence_on_screen(planning.bruno_client, planning.slug, first, today.isoformat())
        )

        assert PAST not in text
        assert len(absences_shown(planning.bruno_client, planning.slug)) == 1

    # /planning/ui/dialog-add-an-absence/submit/overlap
    # /planning/operations/add-absence/overlap
    @pytest.mark.parametrize(
        ("first", "last"),
        [
            ("2037-11-09", "2037-11-15"),
            ("2037-11-11", "2037-11-12"),
            ("2037-11-01", "2037-11-30"),
            ("2037-11-01", "2037-11-09"),
            ("2037-11-15", "2037-11-20"),
        ],
    )
    def test_dates_another_absence_of_the_user_covers_say_so_and_add_nothing(
        self, client: Any, new_client: Callable[[], Any], first: str, last: str
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        text = shown_text(add_absence_on_screen(planning.bruno_client, planning.slug, first, last))

        assert OVERLAP in text
        assert GENERIC not in text
        assert absences_stored(planning) == {(planning.bruno["id"], "2037-11-09", "2037-11-15")}

    # /planning/ui/dialog-add-an-absence/submit/overlap
    # /planning/operations/add-absence/overlap
    def test_it_overlaps_one_of_several_absences(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-11-02", "2037-11-03")
        add_absence(planning.bruno_client, planning, "2037-12-21", "2038-01-03")

        text = shown_text(
            add_absence_on_screen(planning.bruno_client, planning.slug, "2037-12-01", "2037-12-21")
        )

        assert OVERLAP in text
        assert len(absences_shown(planning.bruno_client, planning.slug)) == 2

    # /planning/operations/add-absence/overlap
    # /planning/operations/add-absence/added
    @pytest.mark.parametrize(
        ("first", "last"), [("2037-11-16", "2037-11-20"), ("2037-11-02", "2037-11-08")]
    )
    def test_dates_next_to_another_absence_are_added(
        self, client: Any, new_client: Callable[[], Any], first: str, last: str
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        text = shown_text(add_absence_on_screen(planning.bruno_client, planning.slug, first, last))

        assert OVERLAP not in text
        assert absences_stored(planning) == {
            (planning.bruno["id"], "2037-11-09", "2037-11-15"),
            (planning.bruno["id"], first, last),
        }

    # /planning/operations/add-absence/overlap
    # /planning/operations/add-absence/added
    def test_the_same_dates_as_another_members_or_another_associations_absence_are_added(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.chloe_client, planning, "2037-11-09", "2037-11-15")
        other, _ = other_associations_absence(planning.bruno_client)

        text = shown_text(
            add_absence_on_screen(planning.bruno_client, planning.slug, "2037-11-09", "2037-11-15")
        )

        assert OVERLAP not in text
        assert absences_shown(planning.bruno_client, planning.slug) == [NOV]
        assert absences_shown(planning.bruno_client, other["slug"]) == [NOV]

    # /planning/ui/dialog-add-an-absence/submit/dates
    # /planning/model/date-range/order
    def test_last_before_first_over_another_absence_says_the_order(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        text = shown_text(
            add_absence_on_screen(planning.bruno_client, planning.slug, "2037-11-14", "2037-11-10")
        )

        assert ORDER in text
        assert OVERLAP not in text

    # /planning/operations/add-absence/overlap
    def test_an_absence_added_again_after_its_deletion_is_added(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        nov = add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        shown_text(delete_absence(planning.bruno_client, planning.slug, nov["id"]))

        text = shown_text(
            add_absence_on_screen(planning.bruno_client, planning.slug, "2037-11-09", "2037-11-15")
        )

        assert OVERLAP not in text
        assert absences_shown(planning.bruno_client, planning.slug) == [NOV]

    # /planning/operations/add-absence/overlap
    def test_dates_an_absence_ending_today_covers_say_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        today = paris_today()
        add_absence(
            planning.bruno_client,
            planning,
            (today - timedelta(days=3)).isoformat(),
            today.isoformat(),
        )

        text = shown_text(
            add_absence_on_screen(
                planning.bruno_client,
                planning.slug,
                today.isoformat(),
                (today + timedelta(days=2)).isoformat(),
            )
        )

        assert OVERLAP in text
        assert len(absences_shown(planning.bruno_client, planning.slug)) == 1

    # /planning/operations/add-absence/overlap
    # /planning/operations/add-absence/added
    def test_dates_only_an_absence_that_has_ended_covers_are_added(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        last = paris_today()
        week_ago = last - timedelta(days=6)
        add_absence(planning.bruno_client, planning, week_ago.isoformat(), last.isoformat())
        # A day passes: the absence now ends before today.
        clock.shift(timedelta(days=1))
        today = paris_today()

        text = shown_text(
            add_absence_on_screen(
                planning.bruno_client, planning.slug, week_ago.isoformat(), today.isoformat()
            )
        )

        assert OVERLAP not in text
        assert len(absences_shown(planning.bruno_client, planning.slug)) == 1


class TestEditingAnAbsence:
    # /planning/ui/dialog-edit-the-absence/submit
    # /planning/operations/edit-absence/edited
    # /planning/ui/page-my-availability/refresh
    # /planning/ui/page-my-availability/refresh/shown
    def test_saves_it_and_the_list_shows_it_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        bruno = planning.bruno_client
        absence = add_absence(bruno, planning, "2037-11-09", "2037-11-15")

        response = edit_absence(bruno, planning.slug, absence["id"], "2037-11-10", "2037-11-20")
        text = shown_text(response)

        edited = "Tue 10 Nov 2037 – Fri 20 Nov 2037"
        assert GENERIC not in text
        assert edited in lines_of(patched(response))
        assert absences_shown(bruno, planning.slug) == [edited]
        assert absences_stored(planning) == {(planning.bruno["id"], "2037-11-10", "2037-11-20")}

    # /planning/operations/edit-absence/edited
    # /planning/ui/page-my-availability/absences
    def test_the_list_stays_by_first_date(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        bruno = planning.bruno_client
        add_absence(bruno, planning, "2037-11-09", "2037-11-15")
        later = add_absence(bruno, planning, "2037-12-21", "2038-01-03")

        shown_text(edit_absence(bruno, planning.slug, later["id"], "2037-11-02", "2037-11-03"))

        assert absences_shown(bruno, planning.slug) == ["Mon 2 Nov 2037 – Tue 3 Nov 2037", NOV]

    # /planning/ui/dialog-edit-the-absence/submit/dates
    @pytest.mark.parametrize(
        "body",
        [
            {"last": "2037-11-15"},
            {"first": "09/11/2037", "last": "2037-11-15"},
        ],
    )
    def test_a_missing_or_invalid_field_shows_the_generic_error_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, str]
    ) -> None:
        planning = Planning(client, new_client)
        absence = add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        path = f"/association/{planning.slug}/availability/absences/{absence['id']}/edit"
        text = shown_text(planning.bruno_client.post(path, json=body))

        assert GENERIC in text
        assert absences_shown(planning.bruno_client, planning.slug) == [NOV]

    # /planning/ui/general/unknown
    # /planning/operations/edit-absence/unknown
    @pytest.mark.parametrize("absence_id", [UNKNOWN_ID, "not-an-id"])
    def test_an_unknown_absence_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], absence_id: str
    ) -> None:
        planning = Planning(client, new_client)

        response = edit_absence(client, planning.slug, absence_id, "2037-11-09", "2037-11-15")

        assert GENERIC in shown_text(response)
        assert absences_stored(planning) == set()

    # /planning/ui/general/unknown
    # /planning/operations/edit-absence/unknown
    @pytest.mark.parametrize("who", ["manager", "volunteer"])
    def test_another_members_absence_shows_the_generic_error_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], who: str
    ) -> None:
        planning = Planning(client, new_client)
        absence = add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        other = client if who == "manager" else planning.chloe_client

        response = edit_absence(other, planning.slug, absence["id"], "2037-12-21", "2038-01-03")

        assert GENERIC in shown_text(response)
        assert absences_stored(planning) == {(planning.bruno["id"], "2037-11-09", "2037-11-15")}

    # /planning/ui/general/unknown
    # /planning/operations/edit-absence/unknown
    def test_an_absence_of_another_association_shows_the_generic_error_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other, theirs = other_associations_absence(client)

        response = edit_absence(client, planning.slug, theirs["id"], "2037-12-21", "2038-01-03")

        assert GENERIC in shown_text(response)
        assert absences_shown(client, planning.slug) == []
        assert absences_shown(client, other["slug"]) == [NOV]

    # /planning/operations/edit-absence/member
    def test_a_non_member_changes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        absence = add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        zoe = other_user(new_client)
        edit_absence(zoe, planning.slug, absence["id"], "2037-12-21", "2038-01-03")

        assert absences_shown(planning.bruno_client, planning.slug) == [NOV]

    # /planning/ui/dialog-edit-the-absence/submit/dates
    # /planning/model/date-range/order
    def test_last_before_first_says_so_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        absence = add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        text = shown_text(
            edit_absence(
                planning.bruno_client, planning.slug, absence["id"], "2037-11-16", "2037-11-15"
            )
        )

        assert ORDER in text
        assert GENERIC not in text
        assert absences_shown(planning.bruno_client, planning.slug) == [NOV]

    # /planning/ui/dialog-edit-the-absence/submit/dates
    # /planning/model/date-range/order
    def test_last_before_first_and_before_today_says_the_order_not_the_past(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        absence = add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        today = paris_today()
        first = (today - timedelta(days=2)).isoformat()
        last = (today - timedelta(days=5)).isoformat()

        text = shown_text(
            edit_absence(planning.bruno_client, planning.slug, absence["id"], first, last)
        )

        assert ORDER in text
        assert PAST not in text
        assert absences_shown(planning.bruno_client, planning.slug) == [NOV]

    # /planning/ui/dialog-edit-the-absence/submit/past
    # /planning/operations/edit-absence/past
    def test_last_before_today_says_so_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        absence = add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        today = paris_today()
        first = (today - timedelta(days=7)).isoformat()
        yesterday = (today - timedelta(days=1)).isoformat()

        text = shown_text(
            edit_absence(planning.bruno_client, planning.slug, absence["id"], first, yesterday)
        )

        assert PAST in text
        assert GENERIC not in text
        assert absences_shown(planning.bruno_client, planning.slug) == [NOV]

    # /planning/operations/edit-absence/past
    # /planning/operations/edit-absence/edited
    def test_last_today_is_saved(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        absence = add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        today = paris_today()

        text = shown_text(
            edit_absence(
                planning.bruno_client,
                planning.slug,
                absence["id"],
                today.isoformat(),
                today.isoformat(),
            )
        )

        assert PAST not in text
        assert absences_stored(planning) == {
            (planning.bruno["id"], today.isoformat(), today.isoformat())
        }

    # /planning/ui/dialog-edit-the-absence/submit/overlap
    # /planning/operations/edit-absence/overlap
    @pytest.mark.parametrize(
        ("first", "last"),
        [
            ("2037-11-12", "2037-11-13"),
            ("2037-11-01", "2037-11-09"),
            ("2037-11-01", "2038-02-01"),
            ("2037-11-14", "2037-11-15"),
            ("2037-11-15", "2037-11-20"),
        ],
    )
    def test_dates_another_absence_of_the_user_covers_say_so_and_change_nothing(
        self, client: Any, new_client: Callable[[], Any], first: str, last: str
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        later = add_absence(planning.bruno_client, planning, "2037-12-21", "2038-01-03")

        text = shown_text(
            edit_absence(planning.bruno_client, planning.slug, later["id"], first, last)
        )

        assert OVERLAP in text
        assert GENERIC not in text
        assert absences_stored(planning) == {
            (planning.bruno["id"], "2037-11-09", "2037-11-15"),
            (planning.bruno["id"], "2037-12-21", "2038-01-03"),
        }

    # /planning/operations/edit-absence/overlap
    # /planning/operations/edit-absence/edited
    @pytest.mark.parametrize(
        ("first", "last"),
        [
            ("2037-12-21", "2038-01-03"),
            ("2037-12-23", "2038-01-01"),
            ("2037-12-01", "2038-01-31"),
            ("2037-11-16", "2037-11-16"),
        ],
    )
    def test_dates_next_to_another_absence_or_its_own_are_saved(
        self, client: Any, new_client: Callable[[], Any], first: str, last: str
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        later = add_absence(planning.bruno_client, planning, "2037-12-21", "2038-01-03")

        text = shown_text(
            edit_absence(planning.bruno_client, planning.slug, later["id"], first, last)
        )

        assert OVERLAP not in text
        assert GENERIC not in text
        assert absences_stored(planning) == {
            (planning.bruno["id"], "2037-11-09", "2037-11-15"),
            (planning.bruno["id"], first, last),
        }

    # /planning/operations/edit-absence/overlap
    # /planning/operations/edit-absence/edited
    def test_the_same_dates_as_another_members_or_another_associations_absence_are_saved(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.chloe_client, planning, "2037-11-09", "2037-11-15")
        bruno = planning.bruno_client
        other, _ = other_associations_absence(bruno)
        later = add_absence(bruno, planning, "2037-12-21", "2038-01-03")

        text = shown_text(
            edit_absence(bruno, planning.slug, later["id"], "2037-11-09", "2037-11-15")
        )

        assert OVERLAP not in text
        assert absences_shown(bruno, planning.slug) == [NOV]
        assert absences_shown(bruno, other["slug"]) == [NOV]

    # /planning/ui/dialog-edit-the-absence/submit/dates
    # /planning/model/date-range/order
    def test_last_before_first_over_another_absence_says_the_order(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        later = add_absence(planning.bruno_client, planning, "2037-12-21", "2038-01-03")

        text = shown_text(
            edit_absence(
                planning.bruno_client, planning.slug, later["id"], "2037-11-14", "2037-11-10"
            )
        )

        assert ORDER in text
        assert OVERLAP not in text

    # /planning/operations/edit-absence/overlap
    def test_dates_an_absence_ending_today_covers_say_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        today = paris_today()
        add_absence(
            planning.bruno_client,
            planning,
            (today - timedelta(days=3)).isoformat(),
            today.isoformat(),
        )
        later = add_absence(planning.bruno_client, planning, "2037-12-21", "2038-01-03")

        text = shown_text(
            edit_absence(
                planning.bruno_client,
                planning.slug,
                later["id"],
                today.isoformat(),
                (today + timedelta(days=2)).isoformat(),
            )
        )

        assert OVERLAP in text
        assert (planning.bruno["id"], "2037-12-21", "2038-01-03") in absences_stored(planning)

    # /planning/operations/edit-absence/overlap
    # /planning/operations/edit-absence/edited
    def test_dates_only_an_absence_that_has_ended_covers_are_saved(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        last = paris_today()
        week_ago = last - timedelta(days=6)
        add_absence(planning.bruno_client, planning, week_ago.isoformat(), last.isoformat())
        # A day passes: the first absence now ends before today.
        clock.shift(timedelta(days=1))
        today = paris_today()
        later = add_absence(planning.bruno_client, planning, "2037-12-21", "2038-01-03")

        text = shown_text(
            edit_absence(
                planning.bruno_client,
                planning.slug,
                later["id"],
                week_ago.isoformat(),
                today.isoformat(),
            )
        )

        assert OVERLAP not in text
        assert len(absences_shown(planning.bruno_client, planning.slug)) == 1


class TestDeletingAnAbsence:
    # /planning/ui/dialog-delete-the-absence/confirm-click
    # /planning/operations/delete-absence/deleted
    # /planning/ui/page-my-availability/refresh
    # /planning/ui/page-my-availability/refresh/shown
    def test_deletes_it_and_the_list_leaves_it_out_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        bruno = planning.bruno_client
        nov = add_absence(bruno, planning, "2037-11-09", "2037-11-15")
        add_absence(bruno, planning, "2037-12-21", "2038-01-03")

        response = delete_absence(bruno, planning.slug, nov["id"])
        text = shown_text(response)

        assert GENERIC not in text
        assert DEC in lines_of(patched(response))
        assert NOV not in lines_of(patched(response))
        assert absences_shown(bruno, planning.slug) == [DEC]
        assert absences_stored(planning) == {(planning.bruno["id"], "2037-12-21", "2038-01-03")}

    # /planning/operations/delete-absence/deleted
    # /planning/ui/page-my-availability/absences
    # /planning/ui/page-my-availability/refresh/shown
    def test_deleting_the_last_one_shows_none(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        absence = add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        text = shown_text(delete_absence(planning.bruno_client, planning.slug, absence["id"]))

        assert "None" in text
        assert "None" in availability_section(planning.bruno_client, planning.slug, "Absences")

    # /planning/ui/general/unknown
    # /planning/operations/delete-absence/unknown
    @pytest.mark.parametrize("absence_id", [UNKNOWN_ID, "not-an-id"])
    def test_an_unknown_absence_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], absence_id: str
    ) -> None:
        planning = Planning(client, new_client)
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        text = shown_text(delete_absence(planning.bruno_client, planning.slug, absence_id))

        assert GENERIC in text
        assert absences_shown(planning.bruno_client, planning.slug) == [NOV]

    # /planning/ui/general/unknown
    # /planning/operations/delete-absence/unknown
    @pytest.mark.parametrize("who", ["manager", "volunteer"])
    def test_another_members_absence_shows_the_generic_error_and_is_kept(
        self, client: Any, new_client: Callable[[], Any], who: str
    ) -> None:
        planning = Planning(client, new_client)
        absence = add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        other = client if who == "manager" else planning.chloe_client

        text = shown_text(delete_absence(other, planning.slug, absence["id"]))

        assert GENERIC in text
        assert absences_shown(planning.bruno_client, planning.slug) == [NOV]

    # /planning/ui/general/unknown
    # /planning/operations/delete-absence/unknown
    def test_an_absence_of_another_association_is_kept(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other, theirs = other_associations_absence(client)

        text = shown_text(delete_absence(client, planning.slug, theirs["id"]))

        assert GENERIC in text
        assert absences_shown(client, other["slug"]) == [NOV]

    # /planning/operations/delete-absence/member
    def test_a_non_member_deletes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        absence = add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        delete_absence(other_user(new_client), planning.slug, absence["id"])

        assert absences_shown(planning.bruno_client, planning.slug) == [NOV]


NOTE_BLANK = "The note can't be empty."
NOTE_LINE = "The note must be on one line."
NOTE_LONG = "The note can't be longer than 200 characters."
LINE_BREAKS = ["\n", "\r", "\r\n", "\x0b", "\x0c", "\x85", "\u2028", "\u2029"]


class TestNoteForTheManagers:
    # /planning/ui/page-my-availability/note
    def test_shows_the_note(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        assert note_shown(planning.bruno_client, planning.slug) == f"Note for the managers {NOTE}"

    # /planning/ui/page-my-availability/note
    def test_without_a_note_shows_none(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        assert note_shown(planning.bruno_client, planning.slug) == "Note for the managers None"

    # /planning/ui/page-my-availability/note
    # /planning/operations/show-availability/shown
    def test_shows_only_the_members_own(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)
        write_note(client, planning, "Mornings only.")

        assert note_shown(planning.chloe_client, planning.slug) == "Note for the managers None"
        assert note_shown(client, planning.slug) == "Note for the managers Mornings only."

    # /planning/ui/page-my-availability/note
    def test_shows_only_the_note_of_its_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville", unique_slug())
        write_note(client, planning, NOTE)

        assert note_shown(client, other["slug"]) == "Note for the managers None"

    # /planning/ui/page-my-availability/note
    def test_escapes_the_note(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        write_note(client, planning, "<b>Pairs</b>")

        page = availability_page(client, planning.slug)

        # Raw: the escaping shows only in the markup.
        assert "<b>Pairs</b>" not in page
        assert note_shown(client, planning.slug) == "Note for the managers <b>Pairs</b>"

    # /core/ui/component-header/language-change
    # /planning/ui/page-my-availability/note
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        client.cookies.set("language", "fr")

        text = availability_section(client, planning.slug, "Note pour les responsables")

        assert text == "Note pour les responsables Aucune"


class TestNoteDialog:
    # /planning/ui/page-my-availability/edit-note
    @pytest.mark.parametrize("who", ["manager", "volunteer"])
    def test_has_its_edit_icon(self, client: Any, new_client: Callable[[], Any], who: str) -> None:
        planning = Planning(client, new_client)
        as_client = client if who == "manager" else planning.bruno_client

        icons = section_icons(as_client, planning.slug, "Note for the managers", "Edit the note")

        assert len(icons) == 1

    # /planning/ui/page-my-availability/note-dialog
    # /planning/ui/dialog-note-for-the-managers/title
    # /planning/ui/dialog-note-for-the-managers/text
    # /planning/ui/dialog-note-for-the-managers/save
    # /common/ui/general/form
    def test_the_dialog_is_note_for_the_managers_with_a_one_line_text_and_save(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        page = availability_page(planning.bruno_client, planning.slug)
        form = dialog_titled(page, "Note for the managers")

        assert [b.get("aria-label") for b in buttons_named(form, "Close")] == ["Close"]
        [text] = fields_labelled(form, "Text")
        assert text.tag == "input"
        assert text.get("type") == "text"
        assert not list(parse(form).elements("textarea"))
        assert buttons_named(form, "Save")
        assert buttons_named(form, "Cancel")

    # /core/ui/component-header/language-change
    # /planning/ui/dialog-note-for-the-managers/title
    # /planning/ui/dialog-note-for-the-managers/text
    # /planning/ui/page-my-availability/edit-note
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        client.cookies.set("language", "fr")

        page = availability_page(client, planning.slug)
        form = dialog_titled(page, "Note pour les responsables")

        assert buttons_named(part(page, "main"), "Modifier la note")
        assert fields_labelled(form, "Texte")

    # /planning/ui/page-my-availability/delete-note
    # /planning/ui/page-my-availability/delete-note-dialog
    # /planning/ui/page-my-availability/delete-note-click
    # /planning/ui/dialog-delete-the-note/question
    # /planning/ui/dialog-delete-the-note/confirm
    # /common/ui/general/confirmation
    def test_the_delete_icon_asks_to_delete_the_note(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        page = availability_page(planning.bruno_client, planning.slug)

        [icon] = buttons_named(part(page, "main"), "Delete the note")
        assert icon.get("data-question") == "Delete the note?"
        dialog = dialog_opened_by(page, icon)
        assert buttons_named(dialog.html, "Delete")

    # /planning/ui/page-my-availability/delete-note
    # /planning/ui/page-my-availability/edit-note
    def test_without_a_note_there_is_no_delete_icon_but_the_edit_icon(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        page = availability_page(planning.bruno_client, planning.slug)
        section = section_of(page, "Note for the managers")

        assert len(buttons_named(section, "Edit the note")) == 1
        assert buttons_named(section, "Delete the note") == []


class TestSavingTheNote:
    # /planning/ui/dialog-note-for-the-managers/submit
    # /planning/operations/set-note/set
    # /planning/ui/page-my-availability/refresh
    # /planning/ui/page-my-availability/refresh/shown
    def test_saves_it_and_the_screen_shows_it_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(save_note(planning.bruno_client, planning.slug, NOTE))

        assert GENERIC not in text
        assert NOTE in text
        assert note_shown(planning.bruno_client, planning.slug) == f"Note for the managers {NOTE}"
        assert notes_stored(planning)[planning.bruno["id"]] == NOTE

    # /planning/operations/set-note/set
    # /planning/model/note-text/trimmed
    # /planning/api-server/general/trimmed
    @pytest.mark.parametrize(
        "padded",
        [
            " \t\n Pairs, please.\n\t ",
            "\u00a0\u200bPairs, please.\ufeff\u3000",
            "\u2028Pairs, please.\r\n",
        ],
    )
    def test_trims_its_blank_characters_at_both_ends(
        self, client: Any, new_client: Callable[[], Any], padded: str
    ) -> None:
        planning = Planning(client, new_client)

        shown_text(save_note(planning.bruno_client, planning.slug, padded))

        assert notes_stored(planning)[planning.bruno["id"]] == "Pairs, please."
        assert note_shown(planning.bruno_client, planning.slug) == (
            "Note for the managers Pairs, please."
        )

    # /planning/operations/set-note/set
    def test_keeps_the_spaces_inside(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        shown_text(save_note(planning.bruno_client, planning.slug, " Mornings  only. "))

        stored_text = notes_stored(planning)[planning.bruno["id"]]
        assert stored_text == "Mornings  only."

    # /planning/operations/set-note/set
    # /planning/model/planning/note-single
    def test_replaces_the_previous_one(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        shown_text(save_note(planning.bruno_client, planning.slug, "Mornings only."))

        assert note_shown(planning.bruno_client, planning.slug) == (
            "Note for the managers Mornings only."
        )
        assert notes_stored(planning)[planning.bruno["id"]] == "Mornings only."

    # /planning/operations/set-note/set
    # /planning/operations/show-availability/shown
    def test_saves_only_the_members_own(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        shown_text(save_note(client, planning.slug, NOTE))

        assert notes_stored(planning) == {
            planning.alice["id"]: NOTE,
            planning.bruno["id"]: "",
            planning.chloe["id"]: "",
        }

    # /planning/model/note-text/trimmed
    # /planning/ui/dialog-note-for-the-managers/submit/text
    @pytest.mark.parametrize(
        "blank", ["", "   ", " \t\n  \n", "\u00a0\u200b\u2003\ufeff", "\u200c\u200d\u2060"]
    )
    def test_a_blank_text_says_so_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], blank: str
    ) -> None:
        planning = Planning(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        text = shown_text(save_note(planning.bruno_client, planning.slug, blank))

        assert NOTE_BLANK in text
        assert GENERIC not in text
        assert notes_stored(planning)[planning.bruno["id"]] == NOTE

    # /planning/model/note-text/trimmed
    # /planning/ui/dialog-note-for-the-managers/submit/text
    def test_a_blank_text_without_a_note_stores_none(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(save_note(planning.bruno_client, planning.slug, "  "))

        assert NOTE_BLANK in text
        assert notes_stored(planning)[planning.bruno["id"]] == ""
        assert note_shown(planning.bruno_client, planning.slug) == "Note for the managers None"

    # /planning/model/note-text/line
    # /planning/ui/dialog-note-for-the-managers/submit/text
    @pytest.mark.parametrize("line_break", LINE_BREAKS)
    def test_a_line_break_inside_says_so_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], line_break: str
    ) -> None:
        planning = Planning(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        text = shown_text(
            save_note(planning.bruno_client, planning.slug, f"Mornings only.{line_break}Never.")
        )

        assert NOTE_LINE in text
        assert GENERIC not in text
        assert notes_stored(planning)[planning.bruno["id"]] == NOTE

    # /planning/model/note-text/line
    # /planning/model/note-text/long
    def test_a_line_break_inside_of_a_text_too_long_says_the_line_not_the_length(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(
            save_note(planning.bruno_client, planning.slug, "x" * 150 + "\n" + "y" * 100)
        )

        assert NOTE_LINE in text
        assert NOTE_LONG not in text
        assert notes_stored(planning)[planning.bruno["id"]] == ""

    # /planning/model/note-text/long
    # /planning/ui/dialog-note-for-the-managers/submit/text
    def test_a_text_of_201_characters_says_so_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        text = shown_text(save_note(planning.bruno_client, planning.slug, "x" * 201))

        assert NOTE_LONG in text
        assert GENERIC not in text
        assert notes_stored(planning)[planning.bruno["id"]] == NOTE

    # /planning/model/note-text/long
    # /planning/operations/set-note/set
    def test_a_text_of_200_characters_is_saved(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(save_note(planning.bruno_client, planning.slug, "x" * 200))

        assert NOTE_LONG not in text
        assert notes_stored(planning)[planning.bruno["id"]] == "x" * 200

    # /planning/model/note-text/long
    # /planning/operations/set-note/set
    def test_the_length_is_counted_after_trimming_and_in_code_points(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        emojis = "\U0001f600" * 200

        text = shown_text(save_note(planning.bruno_client, planning.slug, f"  \n{emojis}\t "))

        assert NOTE_LONG not in text
        assert notes_stored(planning)[planning.bruno["id"]] == emojis

    # /common/api-server/general/malformed
    @pytest.mark.parametrize("body", [{}, {"text": None}, {"text": 3}])
    def test_a_missing_or_invalid_text_shows_the_generic_error_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, Any]
    ) -> None:
        planning = Planning(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        path = f"/association/{planning.slug}/availability/note"
        text = shown_text(planning.bruno_client.post(path, json=body))

        assert GENERIC in text
        assert notes_stored(planning)[planning.bruno["id"]] == NOTE

    # /planning/operations/set-note/member
    # /planning/model/planning/note-member
    def test_a_non_member_saves_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        save_note(other_user(new_client), planning.slug, NOTE)

        assert set(notes_stored(planning).values()) == {""}


class TestDeletingTheNote:
    # /planning/ui/dialog-delete-the-note/confirm-click
    # /planning/operations/delete-note/deleted
    # /planning/ui/page-my-availability/note
    # /planning/ui/page-my-availability/refresh
    # /planning/ui/page-my-availability/refresh/shown
    def test_deletes_it_and_the_screen_shows_none_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        text = shown_text(delete_note(planning.bruno_client, planning.slug))

        assert GENERIC not in text
        assert "None" in text
        assert NOTE not in text
        assert note_shown(planning.bruno_client, planning.slug) == "Note for the managers None"
        assert notes_stored(planning)[planning.bruno["id"]] == ""

    # /planning/operations/delete-note/deleted
    # /planning/operations/show-availability/shown
    def test_deletes_only_the_members_own(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)
        write_note(client, planning, "Mornings only.")

        shown_text(delete_note(planning.bruno_client, planning.slug))

        assert notes_stored(planning) == {
            planning.alice["id"]: "Mornings only.",
            planning.bruno["id"]: "",
            planning.chloe["id"]: "",
        }

    # /planning/operations/delete-note/deleted
    def test_deletes_only_the_note_of_its_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville", unique_slug())
        write_note(client, planning, NOTE)
        shown_text(save_note(client, other["slug"], "Elsewhere."))

        shown_text(delete_note(client, other["slug"]))

        assert note_shown(client, other["slug"]) == "Note for the managers None"
        assert note_shown(client, planning.slug) == f"Note for the managers {NOTE}"

    # /planning/operations/delete-note/deleted
    def test_without_a_note_it_deletes_nothing_and_shows_no_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        write_note(client, planning, NOTE)

        text = shown_text(delete_note(planning.bruno_client, planning.slug))

        assert GENERIC not in text
        assert note_shown(planning.bruno_client, planning.slug) == "Note for the managers None"
        assert note_shown(client, planning.slug) == f"Note for the managers {NOTE}"

    # /planning/operations/delete-note/member
    def test_a_non_member_deletes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        delete_note(other_user(new_client), planning.slug)

        assert notes_stored(planning)[planning.bruno["id"]] == NOTE
