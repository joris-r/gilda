# ruff: noqa: RUF001  (times and dates are written with an en dash, as the screen shows them)
from collections.abc import Callable
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from tests.conftest import clock
from tests.core.conftest import SIGN_IN_TITLE, delete_association, patched, unique_slug
from tests.page import (
    Element,
    buttons_named,
    collapsed,
    current_tabs,
    dialog_named,
    dialog_opened_by,
    field_limits,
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
    Planning,
    add_closure,
    add_closure_on_screen,
    add_member,
    add_slot,
    add_slot_on_screen,
    availability_page,
    availability_section,
    clear_period,
    create_association,
    day_of_week,
    day_shown,
    delete_closure,
    delete_slot,
    edit_closure,
    edit_slot,
    lines_of,
    names_offered,
    part,
    preferences_grid,
    preferences_stored,
    section_of,
    selected_option,
    set_member_preference,
    set_my_preference,
    set_period,
    shown_text,
    sign_up,
    slots_lines,
    slots_page,
    slots_section,
    text_of,
    unique_email,
)

NAME = "Jardin partagé des Lilas"
UNKNOWN = "This association does not exist or you are not a member."
EXISTS = "This slot already exists."
UNKNOWN_ID = "00000000-0000-4000-8000-000000000000"
PERIOD = {"first": "2026-11-02", "last": "2026-11-25"}
PERIOD_SHOWN = "Mon 2 Nov 2026 – Wed 25 Nov 2026"
FETE = "Sat 14 Nov 2037 Fête du quartier"
FETES = "Thu 24 Dec 2037 – Fri 1 Jan 2038 Fêtes de fin d'année"
PERIOD_ORDER = "The end date can't be before the start date."
CLOSURE_ORDER = "The end date can't be before the start date."
CLOSURE_PAST = "The end date can't be before today."
SLOT_ORDER = "The end time must be after the start time."
ADD_CLOSURE_WARNING = "Registrations on its dates, from today on, become obsolete."
EDIT_CLOSURE_WARNING = (
    "Registrations on its new dates, from today on, become obsolete; "
    "those on the dates it no longer covers may stop being obsolete."
)
DELETE_CLOSURE_WARNING = "Registrations on its dates, from today on, may stop being obsolete."
EDIT_SLOT_WARNING = "Changing the day or times makes its registrations from today on obsolete."
DELETE_SLOT_WARNING = (
    "Its registrations from today on become obsolete, "
    "and the members' preferences on it are deleted."
)


def paris_today() -> date:
    return clock.today("Europe/Paris")


def days_from_today(days: int) -> str:
    return (paris_today() + timedelta(days=days)).isoformat()


def slots_shown(client: Any, slug: str) -> list[str]:
    """The lines that the Weekly slots section of Slots shows."""
    return lines_of(section_of(slots_page(client, slug), "Weekly slots"))


def other_user(new_client: Callable[[], Any]) -> Any:
    """Zoé, signed in on her own client, who is not a member."""
    other = new_client()
    sign_up(other, "Zoé", unique_email("Zoe"))
    return other


class TestInitialState:
    # /planning/operations/general/empty
    def test_a_new_association_has_no_planning_data(self, client: Any) -> None:
        sign_up(client, "Alice")
        association = create_association(client)
        slug = association["slug"]

        for heading in ("Planning period", "Closures", "Weekly slots", "Share link"):
            assert slots_section(client, slug, heading).endswith(" None"), heading
        assert "None" in slots_section(client, slug, "Members' preferences")
        for heading in ("Absences", "Note for the managers"):
            assert availability_section(client, slug, heading).endswith(" None"), heading
        assert "No openings in these weeks." in text_of(
            part(client.get(f"/association/{slug}").text, "main")
        )


class TestSlotsScreen:
    # /planning/ui/page-slots/slots
    # /planning/ui/page-slots/slot
    def test_lists_the_slots_with_their_day_and_times(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("friday", "18:30", "20:15")

        assert slots_shown(client, planning.slug) == [
            "Thursday 10:00–13:00",
            "Friday 18:30–20:15",
        ]

    # /planning/ui/page-slots/slots
    def test_slots_are_listed_by_weekday_then_start(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("saturday", "10:00", "13:00")
        planning.add_slot("thursday", "13:00", "16:00")
        planning.add_slot("monday", "18:00", "20:00")
        planning.add_slot("thursday", "10:00", "13:00")

        assert slots_shown(client, planning.slug) == [
            "Monday 18:00–20:00",
            "Thursday 10:00–13:00",
            "Thursday 13:00–16:00",
            "Saturday 10:00–13:00",
        ]

    # /planning/ui/page-slots/slots
    def test_shows_only_the_slots_of_its_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        other = create_association(client, "Repair Café Belleville")
        add_slot(client, other, "saturday", "14:00", "18:00")

        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]

    # /core/ui/component-header/language-change
    # /planning/ui/page-slots/slots
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        client.cookies.set("language", "fr")

        page = slots_page(client, planning.slug)

        assert "Créneaux hebdomadaires" in text_of(part(page, "main"))
        assert lines_of(section_of(page, "Créneaux hebdomadaires")) == ["Jeudi 10:00–13:00"]

    # /core/ui/page-sign-in
    # /planning/operations/show-slots/signed-out
    # /planning/operations/show-members-preferences/signed-out
    def test_signed_out_shows_sign_in(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        response = new_client().get(f"/association/{planning.slug}/slots")

        assert response.status_code == 200
        assert heading_of(response.text) == SIGN_IN_TITLE
        # Raw: the association's name leaks nowhere, in an attribute either.
        assert NAME not in response.text


class TestSlotsScreenHeader:
    # /core/ui/component-header/path
    # /core/ui/component-header/home
    # /core/ui/component-header/name
    # /planning/ui/page-slots/header
    # /core/ui/component-header/home-click
    # /core/ui/component-header/name-click
    # /core/ui/component-header/menu
    def test_shows_the_path_from_my_associations_to_the_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        page = slots_page(client, planning.slug)

        assert header_path(page) == ["My associations", NAME]
        assert header_path_links(page) == {
            "My associations": "/",
            NAME: f"/association/{planning.slug}",
        }
        assert "Alice" in text_of(part(page, "header"))

    # /core/ui/component-header/tabs
    def test_shows_the_tabs_with_slots_current(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        here = f"/association/{planning.slug}"

        page = slots_page(planning.bruno_client, planning.slug)

        assert header_tabs(page) == [
            ("Schedule", here),
            ("My availability", f"{here}/availability"),
            ("Slots", f"{here}/slots"),
            ("Association", f"{here}/association"),
        ]
        assert current_tabs(page) == ["Slots"]

    # /planning/ui/page-slots/period
    def test_the_path_and_tabs_stand_for_the_title(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        main = text_of(part(slots_page(client, planning.slug), "main"))

        assert "Planning period" in main
        assert NAME not in main

    # /core/ui/component-header/tabs
    # /core/ui/component-header/language-change
    def test_in_french_the_tab_is_creneaux(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        client.cookies.set("language", "fr")

        page = slots_page(client, planning.slug)

        assert current_tabs(page) == ["Créneaux"]


class TestAsAManager:
    # /planning/ui/page-slots/add-slot
    def test_shows_add_a_slot(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        main = part(slots_page(client, planning.slug), "main")

        assert buttons_named(main, "+ Add a slot")

    # /planning/ui/page-slots/add-slot-dialog
    # /planning/ui/dialog-add-a-slot/title
    # /planning/ui/dialog-add-a-slot/day
    # /planning/ui/dialog-add-a-slot/start
    # /planning/ui/dialog-add-a-slot/end
    # /planning/ui/dialog-add-a-slot/add
    # /common/ui/general/form
    def test_the_add_a_slot_dialog_has_its_title_fields_and_buttons(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        form = dialog_titled(slots_page(client, planning.slug), "Add a slot")

        assert [b.get("aria-label") for b in buttons_named(form, "Close")] == ["Close"]
        [day] = fields_labelled(form, "Day")
        assert fields_labelled(form, "From")
        assert fields_labelled(form, "To")
        options = [(option.get("value"), option.text) for option in day.elements("option")]
        for value, label in [("monday", "Monday"), ("thursday", "Thursday"), ("sunday", "Sunday")]:
            assert (value, label) in options
        assert buttons_named(form, "Add slot")
        assert buttons_named(form, "Cancel")

    # /planning/ui/page-slots/edit-slot
    # /planning/ui/page-slots/delete-slot
    def test_each_slot_has_its_edit_and_delete_icons(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")

        main = part(slots_page(client, planning.slug), "main")

        assert len(buttons_named(main, "Edit the slot")) == 2
        assert len(buttons_named(main, "Delete the slot")) == 2

    # /planning/ui/dialog-edit-the-slot/warning
    def test_the_edit_dialog_warns_that_changing_the_day_or_times_makes_registrations_obsolete(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        form = dialog_titled(slots_page(client, planning.slug), "Edit the slot")

        assert EDIT_SLOT_WARNING in text_of(form)

    # /planning/ui/dialog-edit-the-slot/title
    # /planning/ui/dialog-edit-the-slot/save
    def test_the_edit_dialog_is_edit_the_slot_with_save(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        form = dialog_titled(slots_page(client, planning.slug), "Edit the slot")

        assert buttons_named(form, "Save")

    # /planning/ui/page-slots/delete-slot
    # /planning/ui/page-slots/delete-slot-click
    # /planning/ui/page-slots/delete-slot-dialog
    # /planning/ui/dialog-delete-the-slot/question
    # /planning/ui/dialog-delete-the-slot/confirm
    # /common/ui/general/confirmation
    def test_the_delete_icon_asks_with_the_slot(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        page = slots_page(client, planning.slug)

        [icon] = buttons_named(part(page, "main"), "Delete the slot")
        assert (icon.get("data-question") or "").startswith("Delete the slot Thursday 10:00–13:00?")
        dialog = dialog_opened_by(page, icon)
        assert buttons_named(dialog.html, "Delete")

    # /planning/ui/dialog-delete-the-slot/warning
    def test_the_delete_question_goes_on_with_the_registrations_and_preferences_lost(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        questions = questions_of(slots_page(client, planning.slug), "Delete the slot")

        assert f"Delete the slot Thursday 10:00–13:00? {DELETE_SLOT_WARNING}" in questions

    # /core/ui/component-header/language-change
    # /planning/ui/page-slots/add-slot
    # /planning/ui/dialog-delete-the-slot/question
    # /planning/ui/page-slots/edit-slot
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        client.cookies.set("language", "fr")

        page = slots_page(client, planning.slug)
        main = part(page, "main")

        assert "Ajouter un créneau" in text_of(main)
        assert buttons_named(main, "Modifier le créneau")
        assert any(
            "Supprimer le créneau Jeudi 10:00–13:00 ?" in question
            for question in questions_of(page, "Supprimer le créneau")
        )


class TestAsAVolunteer:
    # /planning/ui/page-slots/current
    # /planning/ui/page-slots/add-slot
    # /planning/ui/page-slots/edit-slot
    # /planning/ui/page-slots/delete-slot
    def test_shows_the_slots_without_add_a_slot_and_icons(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        page = slots_page(planning.bruno_client, planning.slug)

        assert lines_of(section_of(page, "Weekly slots")) == ["Thursday 10:00–13:00"]
        assert "Add a slot" not in text_of(page, hidden=True)
        assert "Add slot" not in text_of(page, hidden=True)
        assert "Edit the slot" not in text_of(page, hidden=True)
        assert buttons_named(page, "Edit the slot", hidden=True) == []
        assert "Delete the slot" not in text_of(page, hidden=True)
        assert buttons_named(page, "Delete the slot", hidden=True) == []


class TestUnknownAssociation:
    # /core/ui/page-unknown-association/message
    # /core/ui/page-unknown-association/back
    # /core/ui/page-unknown-association/back-click
    # /planning/ui/page-slots/show/member
    # /planning/operations/show-slots/member
    def test_an_unknown_slug_says_so_with_a_way_back_to_my_associations(self, client: Any) -> None:
        sign_up(client, "Alice")

        response = client.get(f"/association/{unique_slug()}/slots")

        main = part(response.text, "main")
        assert UNKNOWN in text_of(main)
        assert "/" in [link.get("href") for link in links_named(main, "Back to My associations")]
        assert "Page not found" not in text_of(response.text)

    # /core/ui/page-unknown-association/message
    # /planning/ui/page-slots/show/member
    # /planning/operations/show-slots/member
    def test_an_association_of_others_says_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        response = other_user(new_client).get(f"/association/{planning.slug}/slots")

        assert UNKNOWN in text_of(response.text)
        # Raw: neither the association's name nor its slots leak, in an attribute either.
        assert NAME not in response.text
        assert "Thursday" not in response.text

    # /core/ui/page-unknown-association/message
    # /planning/ui/page-slots/show/member
    # /planning/operations/show-slots/member
    def test_a_deleted_association_says_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        shown_text(delete_association(client, planning.slug))

        response = planning.bruno_client.get(f"/association/{planning.slug}/slots")

        assert UNKNOWN in text_of(response.text)

    # /core/ui/component-header/language-change
    # /core/ui/page-unknown-association/message
    def test_follows_the_language(self, client: Any) -> None:
        sign_up(client, "Alice")
        client.cookies.set("language", "fr")

        page = client.get(f"/association/{unique_slug()}/slots").text

        assert "Cette association n'existe pas ou vous n'en êtes pas membre." in text_of(page)


class TestAddingASlot:
    # /planning/ui/dialog-add-a-slot/submit
    # /planning/ui/dialog-add-a-slot/submit/added
    # /planning/ui/page-slots/show
    # /planning/ui/page-slots/show/shown
    # /planning/operations/add-slot/added
    def test_adds_it_and_the_list_shows_it_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        response = add_slot_on_screen(client, planning.slug, "friday", "16:00", "19:00")
        text = shown_text(response)

        assert GENERIC not in text
        assert "Friday 16:00–19:00" in lines_of(patched(response))
        assert slots_shown(client, planning.slug) == [
            "Thursday 10:00–13:00",
            "Friday 16:00–19:00",
        ]

    # /planning/operations/add-slot/added
    def test_keeps_the_times_to_the_minute(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        shown_text(add_slot_on_screen(client, planning.slug, "friday", "18:30", "20:15"))

        assert slots_shown(client, planning.slug) == ["Friday 18:30–20:15"]

    # /planning/operations/add-slot/added
    # /planning/operations/register/self
    def test_the_slot_added_can_be_registered_for(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        shown_text(add_slot_on_screen(client, planning.slug, "thursday", "10:00", "13:00"))

        registration = planning.registered(
            planning.bruno_client, planning.bruno, day_of_week("thursday"), "10:00", "13:00"
        )

        assert registration["id"]

    # /planning/ui/dialog-add-a-slot/submit/exists
    # /planning/operations/add-slot/exists
    # /planning/model/planning/slot-single
    def test_a_slot_the_association_already_has_says_so_and_adds_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        text = shown_text(add_slot_on_screen(client, planning.slug, "thursday", "10:00", "13:00"))

        assert EXISTS in text
        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]

    # /planning/operations/add-slot/added
    # /planning/model/planning/slot-single
    def test_the_same_slot_as_another_associations_is_added(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville")
        add_slot(client, other, "thursday", "10:00", "13:00")

        text = shown_text(add_slot_on_screen(client, planning.slug, "thursday", "10:00", "13:00"))

        assert EXISTS not in text
        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]

    # /core/ui/component-header/language-change
    # /planning/ui/dialog-add-a-slot/submit/exists
    def test_the_message_follows_the_language(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        client.cookies.set("language", "fr")

        text = shown_text(add_slot_on_screen(client, planning.slug, "thursday", "10:00", "13:00"))

        assert "Ce créneau existe déjà." in text

    # /common/api-server/general/malformed
    # /planning/ui/dialog-add-a-slot/submit/hours
    @pytest.mark.parametrize(
        "body",
        [
            {"start": "10:00", "end": "13:00"},
            {"weekday": "someday", "start": "10:00", "end": "13:00"},
            {"weekday": "thursday", "start": "10h", "end": "13:00"},
            {"weekday": "thursday", "start": "10:00"},
            {"weekday": "thursday", "start": "", "end": "13:00"},
        ],
    )
    def test_a_missing_or_invalid_field_shows_the_generic_error_and_adds_nothing(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, str]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(client.post(f"/association/{planning.slug}/slots/slots", json=body))

        assert GENERIC in text
        assert slots_shown(client, planning.slug) == []

    # /planning/ui/dialog-add-a-slot/submit/hours
    # /planning/model/hours/order
    @pytest.mark.parametrize(("start", "end"), [("13:00", "10:00"), ("10:00", "10:00")])
    def test_a_slot_ending_at_or_before_its_start_says_so_and_adds_nothing(
        self, client: Any, new_client: Callable[[], Any], start: str, end: str
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(add_slot_on_screen(client, planning.slug, "thursday", start, end))

        assert SLOT_ORDER in text
        assert GENERIC not in text
        assert slots_shown(client, planning.slug) == []

    # /planning/model/hours/order
    def test_a_slot_ending_a_minute_after_its_start_is_added(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(add_slot_on_screen(client, planning.slug, "thursday", "10:00", "10:01"))

        assert SLOT_ORDER not in text
        assert slots_shown(client, planning.slug) == ["Thursday 10:00–10:01"]

    # /planning/ui/dialog-add-a-slot/submit/hours
    # /planning/model/hours/order
    def test_a_volunteer_with_times_out_of_order_adds_nothing_and_is_told_the_order(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(
            add_slot_on_screen(planning.bruno_client, planning.slug, "thursday", "13:00", "10:00")
        )

        assert SLOT_ORDER in text
        assert GENERIC not in text
        assert slots_shown(client, planning.slug) == []

    # /planning/operations/add-slot/manager
    def test_a_volunteer_adds_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        add_slot_on_screen(planning.bruno_client, planning.slug, "thursday", "10:00", "13:00")

        assert slots_shown(client, planning.slug) == []

    # /planning/operations/add-slot/manager
    def test_a_non_member_adds_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        add_slot_on_screen(other_user(new_client), planning.slug, "thursday", "10:00", "13:00")

        assert slots_shown(client, planning.slug) == []


class TestEditingASlot:
    # /planning/ui/dialog-edit-the-slot/submit
    # /planning/ui/dialog-edit-the-slot/submit/edited
    # /planning/ui/page-slots/show
    # /planning/ui/page-slots/show/shown
    # /planning/operations/edit-slot/edited
    def test_saves_it_and_the_list_shows_it_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")

        response = edit_slot(client, planning.slug, slot["id"], "friday", "14:00", "17:30")
        text = shown_text(response)

        assert GENERIC not in text
        assert "Friday 14:00–17:30" in lines_of(patched(response))
        assert slots_shown(client, planning.slug) == ["Friday 14:00–17:30"]

    # /planning/operations/edit-slot/edited
    # /planning/operations/edit-slot/exists
    def test_saving_its_own_values_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")

        text = shown_text(
            edit_slot(client, planning.slug, slot["id"], "thursday", "10:00", "13:00")
        )

        assert EXISTS not in text
        assert GENERIC not in text
        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]

    # /planning/ui/dialog-edit-the-slot/submit/exists
    # /planning/operations/edit-slot/exists
    def test_as_another_slot_of_the_association_says_so_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        saturday = planning.add_slot("saturday", "10:00", "13:00")

        text = shown_text(
            edit_slot(client, planning.slug, saturday["id"], "thursday", "10:00", "13:00")
        )

        assert EXISTS in text
        assert slots_shown(client, planning.slug) == [
            "Thursday 10:00–13:00",
            "Saturday 10:00–13:00",
        ]

    # /core/ui/component-header/language-change
    # /planning/ui/dialog-edit-the-slot/submit/exists
    def test_the_message_follows_the_language(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        saturday = planning.add_slot("saturday", "10:00", "13:00")
        client.cookies.set("language", "fr")

        text = shown_text(
            edit_slot(client, planning.slug, saturday["id"], "thursday", "10:00", "13:00")
        )

        assert "Ce créneau existe déjà." in text

    # /common/api-server/general/malformed
    # /planning/ui/dialog-edit-the-slot/submit/hours
    @pytest.mark.parametrize(
        "body",
        [
            {"start": "10:00", "end": "13:00"},
            {"weekday": "someday", "start": "10:00", "end": "13:00"},
            {"weekday": "thursday", "start": "10h", "end": "13:00"},
        ],
    )
    def test_a_missing_or_invalid_field_shows_the_generic_error_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, str]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")

        path = f"/association/{planning.slug}/slots/slots/{slot['id']}/edit"
        text = shown_text(client.post(path, json=body))

        assert GENERIC in text
        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]

    # /planning/ui/dialog-edit-the-slot/submit/hours
    # /planning/model/hours/order
    @pytest.mark.parametrize(("start", "end"), [("13:00", "10:00"), ("10:00", "10:00")])
    def test_a_slot_ending_at_or_before_its_start_says_so_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], start: str, end: str
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")

        text = shown_text(edit_slot(client, planning.slug, slot["id"], "friday", start, end))

        assert SLOT_ORDER in text
        assert GENERIC not in text
        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]

    # /planning/ui/dialog-edit-the-slot/submit/hours
    # /planning/model/hours/order
    def test_an_unknown_slot_with_times_out_of_order_says_the_order(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(edit_slot(client, planning.slug, UNKNOWN_ID, "friday", "13:00", "10:00"))

        assert SLOT_ORDER in text
        assert GENERIC not in text

    # /planning/ui/general/unknown
    # /planning/operations/edit-slot/unknown
    @pytest.mark.parametrize("slot_id", [UNKNOWN_ID, "not-an-id"])
    def test_an_unknown_slot_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], slot_id: str
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(edit_slot(client, planning.slug, slot_id, "thursday", "10:00", "13:00"))

        assert GENERIC in text
        assert slots_shown(client, planning.slug) == []

    # /planning/ui/general/unknown
    # /planning/operations/edit-slot/unknown
    def test_a_slot_of_another_association_shows_the_generic_error_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville", unique_slug())
        theirs = add_slot(client, other, "saturday", "14:00", "18:00")

        text = shown_text(
            edit_slot(client, planning.slug, theirs["id"], "friday", "10:00", "13:00")
        )

        assert GENERIC in text
        assert slots_shown(client, planning.slug) == []
        assert slots_shown(client, other["slug"]) == ["Saturday 14:00–18:00"]

    # /planning/operations/edit-slot/manager
    def test_a_volunteer_changes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")

        edit_slot(planning.bruno_client, planning.slug, slot["id"], "friday", "10:00", "13:00")

        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]

    # /planning/operations/edit-slot/manager
    def test_a_non_member_changes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")

        edit_slot(other_user(new_client), planning.slug, slot["id"], "friday", "10:00", "13:00")

        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]


class TestDeletingASlot:
    # /planning/ui/dialog-delete-the-slot/confirm-click
    # /planning/ui/dialog-delete-the-slot/confirm-click/deleted
    # /planning/ui/page-slots/show
    # /planning/ui/page-slots/show/shown
    # /planning/operations/delete-slot/deleted
    def test_deletes_it_and_the_list_leaves_it_out_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")

        response = delete_slot(client, planning.slug, thursday["id"])
        text = shown_text(response)

        assert GENERIC not in text
        lines = lines_of(patched(response))
        assert "Saturday 10:00–13:00" in lines
        assert "Thursday 10:00–13:00" not in lines
        assert slots_shown(client, planning.slug) == ["Saturday 10:00–13:00"]

    # /planning/operations/delete-slot/deleted
    # /planning/operations/add-slot/added
    def test_the_slot_can_be_added_again(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")
        shown_text(delete_slot(client, planning.slug, slot["id"]))

        text = shown_text(add_slot_on_screen(client, planning.slug, "thursday", "10:00", "13:00"))

        assert EXISTS not in text
        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]

    # /planning/ui/general/unknown
    # /planning/operations/delete-slot/unknown
    @pytest.mark.parametrize("slot_id", [UNKNOWN_ID, "not-an-id"])
    def test_an_unknown_slot_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], slot_id: str
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        text = shown_text(delete_slot(client, planning.slug, slot_id))

        assert GENERIC in text
        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]

    # /planning/operations/delete-slot/unknown
    def test_a_slot_of_another_association_is_left_as_it_is(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville", unique_slug())
        theirs = add_slot(client, other, "saturday", "14:00", "18:00")

        delete_slot(client, planning.slug, theirs["id"])

        assert slots_shown(client, other["slug"]) == ["Saturday 14:00–18:00"]

    # /planning/operations/delete-slot/manager
    def test_a_volunteer_deletes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")

        delete_slot(planning.bruno_client, planning.slug, slot["id"])

        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]

    # /planning/operations/delete-slot/manager
    def test_a_non_member_deletes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")

        delete_slot(other_user(new_client), planning.slug, slot["id"])

        assert slots_shown(client, planning.slug) == ["Thursday 10:00–13:00"]


def period_shown(client: Any, slug: str) -> str:
    """The text of the Planning period section, its title included."""
    return slots_section(client, slug, "Planning period")


def closures_shown(client: Any, slug: str) -> list[str]:
    return slots_lines(client, slug, "Closures")


def with_period(planning: Planning, first: str = "2026-11-02", last: str = "2026-11-25") -> None:
    planning.set_period(first, last)


def period_icons(client: Any, slug: str, name: str) -> list[Element]:
    """The icons `name` that the Planning period section of Slots shows."""
    return buttons_named(section_of(slots_page(client, slug), "Planning period"), name)


def questions_of(page: str, name: str) -> list[str]:
    """The questions that the `name` icons of main ask, by their `data-question`, their spaces
    collapsed."""
    return [
        collapsed(icon.get("data-question") or "")
        for icon in buttons_named(part(page, "main"), name)
    ]


def dialog_titled(page: str, title: str) -> str:
    """The HTML of the dialog of the page named `title`, with only what it shows."""
    return dialog_named(page, title).html


class TestPlanningPeriod:
    # /planning/ui/page-slots/period
    def test_shows_the_period_from_its_first_to_its_last_date(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        with_period(planning)

        assert PERIOD_SHOWN in period_shown(client, planning.slug)

    # /planning/ui/page-slots/period
    def test_without_a_period_shows_none(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        shown_here = period_shown(client, planning.slug)

        assert "None" in shown_here
        assert "2026" not in shown_here

    # /planning/ui/page-slots/period
    def test_shows_the_period_of_its_association_only(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville", unique_slug())
        shown_text(set_period(client, other["slug"], PERIOD["first"], PERIOD["last"]))

        assert "None" in period_shown(client, planning.slug)

    # /core/ui/component-header/language-change
    # /planning/ui/page-slots/period
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        with_period(planning)
        client.cookies.set("language", "fr")

        main = text_of(part(slots_page(client, planning.slug), "main"))

        assert "lun. 2 nov. 2026 – mer. 25 nov. 2026" in main


class TestPlanningPeriodAsAManager:
    # /planning/ui/page-slots/edit-period
    def test_has_its_edit_icon_with_or_without_a_period(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        assert period_icons(client, planning.slug, "Edit the period")

        with_period(planning)

        assert period_icons(client, planning.slug, "Edit the period")

    # /planning/ui/page-slots/clear-period
    def test_its_delete_icon_shows_only_when_a_period_is_set(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        assert period_icons(client, planning.slug, "Clear the period") == []

        with_period(planning)

        assert period_icons(client, planning.slug, "Clear the period")

    # /planning/ui/page-slots/period-dialog
    # /planning/ui/dialog-planning-period/title
    # /planning/ui/dialog-planning-period/first
    # /planning/ui/dialog-planning-period/last
    # /planning/ui/dialog-planning-period/save
    # /common/ui/general/form
    def test_the_edit_icon_opens_the_dialog_planning_period(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        form = dialog_titled(slots_page(client, planning.slug), "Planning period")

        assert [b.get("aria-label") for b in buttons_named(form, "Close")] == ["Close"]
        assert fields_labelled(form, "From")
        assert fields_labelled(form, "To")
        assert buttons_named(form, "Save")
        assert buttons_named(form, "Cancel")

    # /planning/ui/page-slots/clear-period-click
    # /planning/ui/page-slots/clear-dialog
    # /planning/ui/dialog-clear-the-period/question
    # /planning/ui/dialog-clear-the-period/confirm
    # /common/ui/general/confirmation
    def test_the_delete_icon_asks_to_clear_the_planning_period(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        with_period(planning)

        page = slots_page(client, planning.slug)

        [icon] = buttons_named(part(page, "main"), "Clear the period")
        dialog = dialog_opened_by(page, icon)
        assert dialog_named(page, "Clear the planning period?").get("id") == dialog.get("id")
        assert buttons_named(dialog.html, "Clear")


class TestPlanningPeriodAsAVolunteer:
    # /planning/ui/page-slots/current
    # /planning/ui/page-slots/edit-period
    # /planning/ui/page-slots/clear-period
    def test_shows_the_period_without_its_icons(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        with_period(planning)

        page = slots_page(planning.bruno_client, planning.slug)

        assert PERIOD_SHOWN in period_shown(planning.bruno_client, planning.slug)
        assert "Edit the period" not in text_of(page, hidden=True)
        assert buttons_named(page, "Edit the period", hidden=True) == []
        assert "Clear the period" not in text_of(page, hidden=True)
        assert buttons_named(page, "Clear the period", hidden=True) == []
        assert "Clear the planning period?" not in text_of(page, hidden=True)

    # /planning/ui/page-slots/period
    def test_without_a_period_shows_none(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        assert "None" in period_shown(planning.bruno_client, planning.slug)


class TestSettingThePlanningPeriod:
    # /planning/ui/dialog-planning-period/submit
    # /planning/ui/dialog-planning-period/submit/set
    # /planning/ui/page-slots/show
    # /planning/ui/page-slots/show/shown
    # /planning/ui/page-slots/clear-period
    # /planning/operations/set-planning-period/set
    def test_sets_it_and_the_screen_shows_it_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        response = set_period(client, planning.slug, "2026-11-02", "2026-11-25")

        assert GENERIC not in shown_text(response)
        assert PERIOD_SHOWN in shown_text(response)
        assert len(buttons_named(patched(response), "Clear the period")) == 1
        assert PERIOD_SHOWN in period_shown(planning.bruno_client, planning.slug)

    # /planning/operations/set-planning-period/set
    # /planning/model/planning/period-single
    def test_replaces_the_previous_one(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        with_period(planning)

        shown_text(set_period(client, planning.slug, "2026-11-30", "2026-12-20"))

        shown_here = period_shown(client, planning.slug)
        assert "Mon 30 Nov 2026 – Sun 20 Dec 2026" in shown_here
        assert PERIOD_SHOWN not in shown_here

    # /planning/operations/set-planning-period/set
    def test_accepts_a_single_day(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        text = shown_text(set_period(client, planning.slug, "2026-11-02", "2026-11-02"))

        assert GENERIC not in text
        assert "Mon 2 Nov 2026" in period_shown(client, planning.slug)

    # /planning/operations/set-planning-period/set
    # /planning/model/registration/registration-count
    # /planning/ui/dialog-occurrence-menu/name
    def test_the_period_set_counts_the_registrations(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        thursday = day_of_week("thursday")
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")

        shown_text(set_period(client, planning.slug, thursday, thursday))

        names = names_offered(client, planning.slug, day_of_week("thursday", 2))
        assert "Bruno (1)" in [text for text, _ in names]

    # /planning/ui/dialog-planning-period/submit/dates
    @pytest.mark.parametrize(
        "body",
        [
            {"first": "2026-11-02"},
            {"last": "2026-11-25"},
            {"first": "", "last": "2026-11-25"},
            {"first": "2 Nov", "last": "2026-11-25"},
        ],
    )
    def test_a_missing_or_invalid_field_shows_the_generic_error_and_sets_nothing(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, str]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(client.post(f"/association/{planning.slug}/slots/period", json=body))

        assert GENERIC in text
        assert "None" in period_shown(client, planning.slug)

    # /planning/ui/dialog-planning-period/submit/dates
    # /planning/model/date-range/order
    def test_last_before_first_says_so_and_sets_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        with_period(planning)

        text = shown_text(set_period(client, planning.slug, "2026-12-25", "2026-12-02"))

        assert PERIOD_ORDER in text
        assert GENERIC not in text
        assert PERIOD_SHOWN in period_shown(client, planning.slug)

    # /planning/ui/dialog-planning-period/submit/dates
    # /planning/model/date-range/order
    def test_a_volunteer_with_last_before_first_sets_nothing_and_is_told_the_order(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(
            set_period(planning.bruno_client, planning.slug, "2026-12-25", "2026-12-02")
        )

        assert PERIOD_ORDER in text
        assert GENERIC not in text
        assert "None" in period_shown(client, planning.slug)

    # /planning/operations/set-planning-period/manager
    def test_a_volunteer_sets_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        set_period(planning.bruno_client, planning.slug, "2026-11-02", "2026-11-25")

        assert "None" in period_shown(client, planning.slug)

    # /planning/operations/set-planning-period/manager
    def test_a_non_member_sets_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        set_period(other_user(new_client), planning.slug, "2026-11-02", "2026-11-25")

        assert "None" in period_shown(client, planning.slug)


class TestClearingThePlanningPeriod:
    # /planning/ui/dialog-clear-the-period/confirm-click
    # /planning/ui/dialog-clear-the-period/confirm-click/cleared
    # /planning/ui/page-slots/show
    # /planning/ui/page-slots/show/shown
    # /planning/operations/clear-planning-period/cleared
    def test_clears_it_and_the_screen_shows_none_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        with_period(planning)

        text = shown_text(clear_period(client, planning.slug))

        assert GENERIC not in text
        assert PERIOD_SHOWN not in text
        assert "None" in text
        assert "None" in period_shown(client, planning.slug)
        assert period_icons(client, planning.slug, "Clear the period") == []

    # /planning/operations/clear-planning-period/manager
    def test_a_volunteer_clears_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        with_period(planning)

        clear_period(planning.bruno_client, planning.slug)

        assert PERIOD_SHOWN in period_shown(client, planning.slug)

    # /planning/operations/clear-planning-period/manager
    def test_a_non_member_clears_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        with_period(planning)

        clear_period(other_user(new_client), planning.slug)

        assert PERIOD_SHOWN in period_shown(client, planning.slug)


class TestClosures:
    # /planning/ui/page-slots/closures
    # /planning/ui/page-slots/closure
    def test_lists_them_by_first_date_with_their_dates_and_label(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-12-24", "2038-01-01", "Fêtes de fin d'année")
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        assert closures_shown(client, planning.slug) == [FETE, FETES]

    # /planning/ui/page-slots/closures
    # /planning/ui/page-slots/closure
    def test_a_closure_without_a_label_shows_its_dates_only(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14")

        assert closures_shown(client, planning.slug) == ["Sat 14 Nov 2037"]

    # /planning/model/label/long
    @pytest.mark.parametrize("label", ["x" * 200, "\U0001f600" * 200])
    def test_a_label_of_200_characters_is_stored_by_add_and_edit(
        self, client: Any, new_client: Callable[[], Any], label: str
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", label)
        closure = planning.add_closure("2037-12-24", "2038-01-01", "Fêtes")
        planning.edit_closure(closure, "2037-12-24", "2038-01-01", label)

        lines = closures_shown(client, planning.slug)

        assert len(lines) == 2
        assert all(line.endswith(label) for line in lines)

    # /common/ui/general/limits
    def test_the_closure_dialogs_limit_the_label_to_200_characters(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")
        page = slots_page(client, planning.slug)

        for title in ("Add a closure", "Edit the closure"):
            assert field_limits(dialog_titled(page, title))["Label"] == 200, title

    # /planning/ui/page-slots/closures
    def test_without_a_closure_shows_none(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        assert closures_shown(client, planning.slug) == []
        assert "None" in slots_section(client, planning.slug, "Closures")

    # /planning/ui/page-slots/closures
    # /planning/operations/show-slots/shown
    def test_lists_the_closures_ending_today_or_later_and_not_the_earlier_ones(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        # Noon in Paris, so that 30 days of the clock are 30 days in Paris.
        clock.move_to(datetime.combine(paris_today(), time(12), ZoneInfo("Europe/Paris")))
        planning = Planning(client, new_client)
        planning.add_closure(days_from_today(0), days_from_today(4), "Ended long ago")
        planning.add_closure(days_from_today(23), days_from_today(29), "Ended yesterday")
        planning.add_closure(days_from_today(23), days_from_today(30), "Ends today")
        planning.add_closure(days_from_today(30), days_from_today(31), "Ends tomorrow")
        # 30 days pass: the first two now ended before today, the third ends today.
        clock.shift(timedelta(days=30))

        lines = closures_shown(client, planning.slug)

        assert len(lines) == 2
        assert lines[0].endswith("Ends today")
        assert lines[1].endswith("Ends tomorrow")

    # /planning/ui/page-slots/closures
    # /planning/operations/show-slots/shown
    def test_a_closure_covering_today_is_listed_from_its_first_date(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure(days_from_today(10), days_from_today(12), "Later")
        planning.add_closure(days_from_today(-3), days_from_today(3), "Current")

        lines = closures_shown(client, planning.slug)

        assert [line.split()[-1] for line in lines] == ["Current", "Later"]

    # /planning/ui/page-slots/closures
    # /planning/operations/show-slots/shown
    def test_with_only_ended_closures_shows_none(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure(days_from_today(-6), days_from_today(0), "Ended yesterday")
        # A day passes: the closure now ended before today.
        clock.shift(timedelta(days=1))

        assert closures_shown(client, planning.slug) == []
        assert "None" in slots_section(client, planning.slug, "Closures")
        assert "None" in slots_section(planning.bruno_client, planning.slug, "Closures")

    # /planning/ui/page-slots/closures
    def test_shows_only_the_closures_of_its_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")
        other = create_association(client, "Repair Café Belleville", unique_slug())
        add_closure(client, other, "2037-12-24", "2038-01-01", "Fêtes de fin d'année")

        assert closures_shown(client, planning.slug) == [FETE]

    # /planning/ui/page-slots/closures
    def test_escapes_the_label(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "<b>Fête</b>")

        page = slots_page(client, planning.slug)

        # Raw: the escaping shows only in the markup.
        assert "<b>Fête</b>" not in page
        assert closures_shown(client, planning.slug) == ["Sat 14 Nov 2037 <b>Fête</b>"]

    # /core/ui/component-header/language-change
    # /planning/ui/page-slots/closures
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")
        client.cookies.set("language", "fr")

        main = text_of(part(slots_page(client, planning.slug), "main"))

        assert "sam. 14 nov. 2037 Fête du quartier" in main


class TestClosuresAsAManager:
    # /planning/ui/page-slots/add-closure
    def test_shows_add_a_closure(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        main = part(slots_page(client, planning.slug), "main")

        assert buttons_named(main, "+ Add a closure")

    # /planning/ui/page-slots/add-closure-dialog
    # /planning/ui/dialog-add-a-closure/title
    # /planning/ui/dialog-add-a-closure/first
    # /planning/ui/dialog-add-a-closure/last
    # /planning/ui/dialog-add-a-closure/label
    # /planning/ui/dialog-add-a-closure/add
    # /common/ui/general/form
    def test_the_add_a_closure_dialog_has_its_title_fields_and_buttons(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        form = dialog_titled(slots_page(client, planning.slug), "Add a closure")

        assert [b.get("aria-label") for b in buttons_named(form, "Close")] == ["Close"]
        assert fields_labelled(form, "From")
        assert fields_labelled(form, "To")
        assert fields_labelled(form, "Label")
        assert buttons_named(form, "Add closure")
        assert buttons_named(form, "Cancel")

    # /planning/ui/page-slots/edit-closure
    # /planning/ui/page-slots/delete-closure
    def test_each_closure_has_its_edit_and_delete_icons(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")
        planning.add_closure("2037-12-24", "2038-01-01")

        section = section_of(slots_page(client, planning.slug), "Closures")

        assert len(buttons_named(section, "Edit the closure")) == 2
        assert len(buttons_named(section, "Delete the closure")) == 2

    # /planning/ui/dialog-add-a-closure/warning
    def test_the_add_dialog_warns_that_registrations_on_its_dates_become_obsolete(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        form = dialog_titled(slots_page(client, planning.slug), "Add a closure")

        assert ADD_CLOSURE_WARNING in text_of(form)

    # /planning/ui/dialog-edit-the-closure/warning
    def test_the_edit_dialog_warns_of_the_registrations_that_become_obsolete_or_stop_being(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        form = dialog_titled(slots_page(client, planning.slug), "Edit the closure")

        assert EDIT_CLOSURE_WARNING in text_of(form)

    # /planning/ui/dialog-delete-the-closure/warning
    def test_the_delete_question_goes_on_with_the_registrations_that_may_stop_being_obsolete(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")
        planning.add_closure("2037-12-24", "2038-01-01")

        questions = questions_of(slots_page(client, planning.slug), "Delete the closure")

        assert f'Delete the closure "Fête du quartier"? {DELETE_CLOSURE_WARNING}' in questions
        dates = "Thu 24 Dec 2037 – Fri 1 Jan 2038"
        assert f"Delete the closure of {dates}? {DELETE_CLOSURE_WARNING}" in questions

    # /planning/ui/dialog-edit-the-closure/title
    # /planning/ui/dialog-edit-the-closure/label
    # /planning/ui/dialog-edit-the-closure/save
    def test_the_edit_dialog_is_edit_the_closure_with_save(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        form = dialog_titled(slots_page(client, planning.slug), "Edit the closure")

        assert fields_labelled(form, "Label")
        assert buttons_named(form, "Save")

    # /planning/ui/page-slots/delete-closure-click
    # /planning/ui/page-slots/delete-closure-dialog
    # /planning/ui/dialog-delete-the-closure/question
    # /planning/ui/dialog-delete-the-closure/confirm
    # /common/ui/general/confirmation
    @pytest.mark.parametrize(
        ("first", "last", "label", "question"),
        [
            (
                "2037-11-14",
                "2037-11-14",
                "Fête du quartier",
                'Delete the closure "Fête du quartier"?',
            ),
            ("2037-11-14", "2037-11-14", None, "Delete the closure of Sat 14 Nov 2037?"),
            (
                "2037-12-24",
                "2038-01-01",
                None,
                "Delete the closure of Thu 24 Dec 2037 – Fri 1 Jan 2038?",
            ),
        ],
    )
    def test_the_delete_icon_asks_with_the_label_or_else_the_dates(
        self,
        client: Any,
        new_client: Callable[[], Any],
        first: str,
        last: str,
        label: str | None,
        question: str,
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure(first, last, label)

        page = slots_page(client, planning.slug)

        [icon] = buttons_named(part(page, "main"), "Delete the closure")
        assert (icon.get("data-question") or "").startswith(question)
        dialog = dialog_opened_by(page, icon)
        assert buttons_named(dialog.html, "Delete")


class TestClosuresAsAVolunteer:
    # /planning/ui/page-slots/current
    # /planning/ui/page-slots/add-closure
    # /planning/ui/page-slots/edit-closure
    # /planning/ui/page-slots/delete-closure
    def test_shows_the_closures_without_add_a_closure_and_icons(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        page = slots_page(planning.bruno_client, planning.slug)

        assert closures_shown(planning.bruno_client, planning.slug) == [FETE]
        assert "Add a closure" not in text_of(page, hidden=True)
        assert "Add closure" not in text_of(page, hidden=True)
        assert "Edit the closure" not in text_of(page, hidden=True)
        assert buttons_named(page, "Edit the closure", hidden=True) == []
        assert "Delete the closure" not in text_of(page, hidden=True)
        assert buttons_named(page, "Delete the closure", hidden=True) == []

    # /planning/ui/page-slots/closures
    def test_without_a_closure_shows_none(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        assert "None" in slots_section(planning.bruno_client, planning.slug, "Closures")


class TestAddingAClosure:
    # /planning/ui/dialog-add-a-closure/submit
    # /planning/ui/dialog-add-a-closure/submit/added
    # /planning/ui/page-slots/show
    # /planning/ui/page-slots/show/shown
    # /planning/operations/add-closure/added
    def test_adds_it_and_the_list_shows_it_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        response = add_closure_on_screen(
            client, planning.slug, "2037-12-24", "2038-01-01", "Fêtes de fin d'année"
        )
        text = shown_text(response)

        assert GENERIC not in text
        assert FETES in lines_of(patched(response))
        assert closures_shown(client, planning.slug) == [FETE, FETES]

    # /planning/operations/add-closure/added
    # /planning/ui/page-slots/closures
    # /planning/ui/dialog-delete-the-closure/question
    def test_an_empty_label_adds_it_without_a_label(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(
            add_closure_on_screen(client, planning.slug, "2037-11-14", "2037-11-14", "")
        )

        assert GENERIC not in text
        assert closures_shown(client, planning.slug) == ["Sat 14 Nov 2037"]
        assert any(
            question.startswith("Delete the closure of Sat 14 Nov 2037?")
            for question in questions_of(slots_page(client, planning.slug), "Delete the closure")
        )

    # /planning/operations/add-closure/added
    # /planning/ui/component-weeks/closed
    def test_the_closure_added_closes_the_schedule_on_its_dates(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("saturday", "10:00", "13:00")
        saturday = day_of_week("saturday")

        shown_text(
            add_closure_on_screen(client, planning.slug, saturday, saturday, "Fête du quartier")
        )

        shown_on = day_shown(planning.bruno_client, planning.slug, saturday)
        assert shown_on == "Closed Fête du quartier"

    # /planning/ui/dialog-add-a-closure/submit/dates
    @pytest.mark.parametrize(
        "body",
        [
            {"last": "2037-11-14", "label": ""},
            {"first": "2037-11-14", "label": ""},
            {"first": "", "last": "2037-11-14", "label": ""},
            {"first": "14/11/2026", "last": "2037-11-14", "label": ""},
        ],
    )
    def test_a_missing_or_invalid_field_shows_the_generic_error_and_adds_nothing(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, str]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(client.post(f"/association/{planning.slug}/slots/closures", json=body))

        assert GENERIC in text
        assert closures_shown(client, planning.slug) == []

    # /planning/ui/dialog-add-a-closure/submit/label
    @pytest.mark.parametrize("label", ["x" * 201, "Fête\ndu quartier"])
    def test_a_label_too_long_or_on_two_lines_shows_the_generic_error_and_adds_nothing(
        self, client: Any, new_client: Callable[[], Any], label: str
    ) -> None:
        planning = Planning(client, new_client)

        response = add_closure_on_screen(client, planning.slug, "2037-11-14", "2037-11-14", label)

        assert GENERIC in shown_text(response)
        assert closures_shown(client, planning.slug) == []

    # /planning/ui/dialog-add-a-closure/submit/dates
    # /planning/model/date-range/order
    def test_last_before_first_says_so_and_adds_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(add_closure_on_screen(client, planning.slug, "2037-11-15", "2037-11-14"))

        assert CLOSURE_ORDER in text
        assert CLOSURE_PAST not in text
        assert GENERIC not in text
        assert closures_shown(client, planning.slug) == []

    # /planning/ui/dialog-add-a-closure/submit/dates
    # /planning/model/date-range/order
    def test_last_before_first_and_before_today_says_the_order_not_the_past(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(
            add_closure_on_screen(
                client, planning.slug, days_from_today(-2), days_from_today(-5), "Travaux"
            )
        )

        assert CLOSURE_ORDER in text
        assert CLOSURE_PAST not in text
        assert closures_shown(client, planning.slug) == []

    # /planning/model/date-range/order
    # /planning/operations/add-closure/added
    def test_one_day_is_not_a_reversed_range(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(add_closure_on_screen(client, planning.slug, "2037-11-14", "2037-11-14"))

        assert CLOSURE_ORDER not in text
        assert closures_shown(client, planning.slug) == ["Sat 14 Nov 2037"]

    # /planning/ui/dialog-add-a-closure/submit/past
    # /planning/operations/add-closure/past
    @pytest.mark.parametrize("days_before_first", [0, 6])
    def test_last_before_today_says_so_and_adds_nothing(
        self, client: Any, new_client: Callable[[], Any], days_before_first: int
    ) -> None:
        planning = Planning(client, new_client)
        first = days_from_today(-1 - days_before_first)

        text = shown_text(add_closure_on_screen(client, planning.slug, first, days_from_today(-1)))

        assert CLOSURE_PAST in text
        assert CLOSURE_ORDER not in text
        assert GENERIC not in text
        assert closures_shown(client, planning.slug) == []

    # /planning/operations/add-closure/past
    # /planning/operations/add-closure/added
    @pytest.mark.parametrize("days_before_first", [0, 3])
    def test_last_today_is_added(
        self, client: Any, new_client: Callable[[], Any], days_before_first: int
    ) -> None:
        planning = Planning(client, new_client)
        first = days_from_today(-days_before_first)

        text = shown_text(
            add_closure_on_screen(client, planning.slug, first, days_from_today(0), "Now")
        )

        assert CLOSURE_PAST not in text
        assert len(closures_shown(client, planning.slug)) == 1

    # /planning/operations/add-closure/added
    def test_a_closure_overlapping_another_is_added(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-16", "Fête du quartier")

        text = shown_text(
            add_closure_on_screen(client, planning.slug, "2037-11-15", "2037-11-20", "Travaux")
        )

        assert GENERIC not in text
        assert len(closures_shown(client, planning.slug)) == 2

    # /planning/ui/dialog-add-a-closure/submit/dates
    # /planning/model/date-range/order
    def test_a_volunteer_with_last_before_first_adds_nothing_and_is_told_the_order(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(
            add_closure_on_screen(planning.bruno_client, planning.slug, "2037-11-15", "2037-11-14")
        )

        assert CLOSURE_ORDER in text
        assert GENERIC not in text
        assert closures_shown(client, planning.slug) == []

    # /planning/ui/general/manager
    # /planning/operations/add-closure/manager
    # /planning/operations/add-closure/past
    def test_a_volunteer_with_last_before_today_adds_nothing_and_sees_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(
            add_closure_on_screen(
                planning.bruno_client, planning.slug, days_from_today(-7), days_from_today(-1)
            )
        )

        assert GENERIC in text
        assert CLOSURE_PAST not in text

    # /planning/operations/add-closure/manager
    def test_a_volunteer_adds_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        add_closure_on_screen(planning.bruno_client, planning.slug, "2037-11-14", "2037-11-14")

        assert closures_shown(client, planning.slug) == []

    # /planning/operations/add-closure/manager
    def test_a_non_member_adds_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        add_closure_on_screen(other_user(new_client), planning.slug, "2037-11-14", "2037-11-14")

        assert closures_shown(client, planning.slug) == []


class TestEditingAClosure:
    # /planning/ui/dialog-edit-the-closure/submit
    # /planning/ui/dialog-edit-the-closure/submit/edited
    # /planning/ui/page-slots/show
    # /planning/ui/page-slots/show/shown
    # /planning/operations/edit-closure/edited
    def test_saves_it_and_the_list_shows_it_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        response = edit_closure(
            client, planning.slug, closure["id"], "2037-11-13", "2037-11-15", "Fête élargie"
        )
        text = shown_text(response)

        edited = "Fri 13 Nov 2037 – Sun 15 Nov 2037 Fête élargie"
        assert GENERIC not in text
        assert edited in lines_of(patched(response))
        assert closures_shown(client, planning.slug) == [edited]

    # /planning/operations/edit-closure/edited
    def test_an_empty_label_removes_it(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        shown_text(
            edit_closure(client, planning.slug, closure["id"], "2037-11-14", "2037-11-14", "")
        )

        assert closures_shown(client, planning.slug) == ["Sat 14 Nov 2037"]

    # /planning/operations/edit-closure/edited
    # /planning/ui/page-slots/closures
    def test_the_list_stays_by_first_date(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")
        fetes = planning.add_closure("2037-12-24", "2038-01-01", "Fêtes de fin d'année")

        shown_text(
            edit_closure(
                client,
                planning.slug,
                fetes["id"],
                "2037-11-02",
                "2037-11-03",
                "Fêtes de fin d'année",
            )
        )

        assert closures_shown(client, planning.slug) == [
            "Mon 2 Nov 2037 – Tue 3 Nov 2037 Fêtes de fin d'année",
            FETE,
        ]

    # /planning/ui/dialog-edit-the-closure/submit/dates
    @pytest.mark.parametrize(
        "body",
        [
            {"last": "2037-11-14", "label": ""},
            {"first": "14/11/2026", "last": "2037-11-14", "label": ""},
        ],
    )
    def test_a_missing_or_invalid_field_shows_the_generic_error_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, str]
    ) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        path = f"/association/{planning.slug}/slots/closures/{closure['id']}/edit"
        text = shown_text(client.post(path, json=body))

        assert GENERIC in text
        assert closures_shown(client, planning.slug) == [FETE]

    # /planning/ui/dialog-edit-the-closure/submit/label
    @pytest.mark.parametrize("label", ["x" * 201, "Fête\ndu quartier"])
    def test_a_label_too_long_or_on_two_lines_shows_the_generic_error_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], label: str
    ) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        response = edit_closure(
            client, planning.slug, closure["id"], "2037-11-14", "2037-11-14", label
        )

        assert GENERIC in shown_text(response)
        assert closures_shown(client, planning.slug) == [FETE]

    # /planning/ui/dialog-edit-the-closure/submit/dates
    # /planning/model/date-range/order
    def test_last_before_first_says_so_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        text = shown_text(
            edit_closure(client, planning.slug, closure["id"], "2037-11-15", "2037-11-14", "Autre")
        )

        assert CLOSURE_ORDER in text
        assert CLOSURE_PAST not in text
        assert GENERIC not in text
        assert closures_shown(client, planning.slug) == [FETE]

    # /planning/ui/dialog-edit-the-closure/submit/dates
    # /planning/model/date-range/order
    def test_last_before_first_and_before_today_says_the_order_not_the_past(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        text = shown_text(
            edit_closure(
                client, planning.slug, closure["id"], days_from_today(-2), days_from_today(-5)
            )
        )

        assert CLOSURE_ORDER in text
        assert CLOSURE_PAST not in text
        assert closures_shown(client, planning.slug) == [FETE]

    # /planning/ui/dialog-edit-the-closure/submit/past
    # /planning/operations/edit-closure/past
    def test_last_before_today_says_so_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        text = shown_text(
            edit_closure(
                client, planning.slug, closure["id"], days_from_today(-7), days_from_today(-1)
            )
        )

        assert CLOSURE_PAST in text
        assert CLOSURE_ORDER not in text
        assert GENERIC not in text
        assert closures_shown(client, planning.slug) == [FETE]

    # /planning/operations/edit-closure/past
    # /planning/operations/edit-closure/edited
    def test_last_today_is_saved(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        text = shown_text(
            edit_closure(
                client, planning.slug, closure["id"], days_from_today(-3), days_from_today(0), "Now"
            )
        )

        assert CLOSURE_PAST not in text
        lines = closures_shown(client, planning.slug)
        assert len(lines) == 1
        assert lines[0].endswith("Now")

    # /planning/operations/edit-closure/past
    # /planning/operations/edit-closure/edited
    def test_a_closure_that_ended_is_saved_with_dates_ending_today_or_later(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure(days_from_today(-6), days_from_today(0), "Fête du quartier")
        # A day passes: the closure now ended before today.
        clock.shift(timedelta(days=1))

        shown_text(
            edit_closure(client, planning.slug, closure["id"], "2037-11-14", "2037-11-16", "Now")
        )

        assert closures_shown(client, planning.slug) == ["Sat 14 Nov 2037 – Mon 16 Nov 2037 Now"]

    # /planning/operations/edit-closure/edited
    def test_dates_overlapping_another_closure_are_saved(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-16", "Fête du quartier")
        travaux = planning.add_closure("2037-12-01", "2037-12-02", "Travaux")

        text = shown_text(
            edit_closure(
                client, planning.slug, travaux["id"], "2037-11-15", "2037-11-20", "Travaux"
            )
        )

        assert GENERIC not in text
        assert len(closures_shown(client, planning.slug)) == 2

    # /planning/ui/dialog-edit-the-closure/submit/dates
    # /planning/model/date-range/order
    def test_an_unknown_closure_with_last_before_first_says_the_order(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(
            edit_closure(client, planning.slug, UNKNOWN_ID, "2037-11-15", "2037-11-14")
        )

        assert CLOSURE_ORDER in text
        assert GENERIC not in text

    # /planning/ui/general/unknown
    # /planning/operations/edit-closure/unknown
    @pytest.mark.parametrize("closure_id", [UNKNOWN_ID, "not-an-id"])
    def test_an_unknown_closure_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], closure_id: str
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(
            edit_closure(client, planning.slug, closure_id, "2037-11-14", "2037-11-14")
        )

        assert GENERIC in text
        assert closures_shown(client, planning.slug) == []

    # /planning/ui/general/unknown
    # /planning/operations/edit-closure/unknown
    def test_a_closure_of_another_association_shows_the_generic_error_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville", unique_slug())
        theirs = add_closure(client, other, "2037-11-14", "2037-11-14", "Fête du quartier")

        text = shown_text(
            edit_closure(client, planning.slug, theirs["id"], "2037-12-24", "2037-12-25")
        )

        assert GENERIC in text
        assert closures_shown(client, planning.slug) == []
        assert closures_shown(client, other["slug"]) == [FETE]

    # /planning/operations/edit-closure/manager
    def test_a_volunteer_changes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        bruno = planning.bruno_client
        edit_closure(bruno, planning.slug, closure["id"], "2037-12-24", "2037-12-25")

        assert closures_shown(client, planning.slug) == [FETE]

    # /planning/operations/edit-closure/manager
    def test_a_non_member_changes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        zoe = other_user(new_client)
        edit_closure(zoe, planning.slug, closure["id"], "2037-12-24", "2037-12-25")

        assert closures_shown(client, planning.slug) == [FETE]


class TestDeletingAClosure:
    # /planning/ui/dialog-delete-the-closure/confirm-click
    # /planning/ui/dialog-delete-the-closure/confirm-click/deleted
    # /planning/ui/page-slots/show
    # /planning/ui/page-slots/show/shown
    # /planning/operations/delete-closure/deleted
    def test_deletes_it_and_the_list_leaves_it_out_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        fete = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")
        planning.add_closure("2037-12-24", "2038-01-01", "Fêtes de fin d'année")

        response = delete_closure(client, planning.slug, fete["id"])
        text = shown_text(response)

        assert GENERIC not in text
        assert FETES in lines_of(patched(response))
        assert "Fête du quartier" not in text
        assert closures_shown(client, planning.slug) == [FETES]

    # /planning/operations/delete-closure/deleted
    # /planning/ui/page-slots/closures
    def test_deleting_the_last_one_shows_none(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        fete = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        text = shown_text(delete_closure(client, planning.slug, fete["id"]))

        assert "None" in text
        assert "None" in slots_section(client, planning.slug, "Closures")

    # /planning/ui/general/unknown
    # /planning/operations/delete-closure/unknown
    @pytest.mark.parametrize("closure_id", [UNKNOWN_ID, "not-an-id"])
    def test_an_unknown_closure_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], closure_id: str
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        text = shown_text(delete_closure(client, planning.slug, closure_id))

        assert GENERIC in text
        assert closures_shown(client, planning.slug) == [FETE]

    # /planning/operations/delete-closure/unknown
    def test_a_closure_of_another_association_is_left_as_it_is(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville", unique_slug())
        theirs = add_closure(client, other, "2037-11-14", "2037-11-14", "Fête du quartier")

        delete_closure(client, planning.slug, theirs["id"])

        assert closures_shown(client, other["slug"]) == [FETE]

    # /planning/operations/delete-closure/manager
    def test_a_volunteer_deletes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        delete_closure(planning.bruno_client, planning.slug, closure["id"])

        assert closures_shown(client, planning.slug) == [FETE]

    # /planning/operations/delete-closure/manager
    def test_a_non_member_deletes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        closure = planning.add_closure("2037-11-14", "2037-11-14", "Fête du quartier")

        delete_closure(other_user(new_client), planning.slug, closure["id"])

        assert closures_shown(client, planning.slug) == [FETE]


THU = "Thu 10:00–13:00"
SAT = "Sat 10:00–13:00"


def chosen_for(
    planning: Planning, member: dict[str, Any], slot: dict[str, Any], value: str
) -> None:
    """Alice chooses `value` for `member` and `slot` in Members' preferences."""
    alice = planning.alice_client
    text = shown_text(set_member_preference(alice, planning.slug, slot["id"], member["id"], value))
    assert GENERIC not in text, text


def own_preference(as_client: Any, slug: str) -> str:
    """The label that the first selector of the user's own My preferences shows."""
    return selected_option(section_of(availability_page(as_client, slug), "My preferences"))[1]


def stored(planning: Planning) -> set[tuple[str, str, str]]:
    return preferences_stored(planning.alice_client, planning.slug)


class TestMembersPreferences:
    # /planning/ui/component-members-preferences/grid
    # /planning/operations/show-members-preferences/shown
    # /planning/ui/component-members-preferences/name
    # /planning/ui/component-members-preferences/slot
    def test_one_row_per_member_and_one_column_per_slot(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")

        assert preferences_grid(client, planning.slug) == (
            [THU, SAT],
            [("Alice", ["—", "—"]), ("Bruno", ["—", "—"]), ("Chloé", ["—", "—"])],
        )

    # /planning/ui/component-members-preferences/grid
    # /planning/operations/show-members-preferences/shown
    # /planning/ui/component-members-preferences/preference
    def test_each_selector_shows_the_members_preference_on_the_slot(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        saturday = planning.add_slot("saturday", "10:00", "13:00")
        chosen_mine(planning, client, thursday, "preferred")
        chosen_mine(planning, planning.bruno_client, thursday, "possible")
        chosen_mine(planning, planning.bruno_client, saturday, "unavailable")
        chosen_mine(planning, planning.chloe_client, saturday, "preferred")

        assert preferences_grid(client, planning.slug)[1] == [
            ("Alice", ["Preferred", "—"]),
            ("Bruno", ["Possible", "Unavailable"]),
            ("Chloé", ["—", "Preferred"]),
        ]

    # /planning/ui/component-members-preferences/grid
    # /planning/ui/component-preference/choice
    def test_the_selector_offers_none_preferred_possible_and_unavailable(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        section = section_of(slots_page(client, planning.slug), "Members' preferences")
        select = parse(section).first("select")
        assert [option.text for option in select.elements("option")] == [
            "—",
            "Preferred",
            "Possible",
            "Unavailable",
        ]

    # /planning/ui/component-members-preferences/grid
    def test_its_rows_follow_the_order_of_members(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        add_member(client, planning.slug, "Zoé", unique_email("Zoe"), "manager")
        add_member(client, planning.slug, "anna", unique_email("Anna"))

        rows = preferences_grid(client, planning.slug)[1]

        assert [name for name, _ in rows] == ["Alice", "Zoé", "anna", "Bruno", "Chloé"]

    # /planning/ui/component-members-preferences/grid
    def test_its_columns_follow_the_order_of_slots(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("saturday", "10:00", "13:00")
        planning.add_slot("thursday", "13:00", "16:00")
        planning.add_slot("monday", "18:30", "20:15")
        planning.add_slot("thursday", "10:00", "13:00")

        assert preferences_grid(client, planning.slug)[0] == [
            "Mon 18:30–20:15",
            THU,
            "Thu 13:00–16:00",
            SAT,
        ]

    # /planning/ui/component-members-preferences/title
    # /planning/ui/component-members-preferences/none
    def test_without_a_slot_shows_none(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        section = slots_section(client, planning.slug, "Members' preferences")

        assert section == "Members' preferences None"

    # /planning/ui/component-members-preferences/grid
    # /planning/operations/show-members-preferences/shown
    def test_shows_only_the_members_and_slots_of_its_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        other = create_association(client, "Repair Café Belleville", unique_slug())
        add_slot(client, other, "saturday", "14:00", "18:00")
        add_member(client, other["slug"], "Zoé", unique_email("Zoe"))

        assert preferences_grid(client, planning.slug) == (
            [THU],
            [("Alice", ["—"]), ("Bruno", ["—"]), ("Chloé", ["—"])],
        )

    # /core/ui/component-header/language-change
    # /planning/ui/component-members-preferences/title
    # /planning/ui/component-members-preferences/grid
    # /planning/ui/component-preference/choice
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen_mine(planning, planning.bruno_client, thursday, "preferred")
        client.cookies.set("language", "fr")

        page = slots_page(client, planning.slug)

        section = section_of(page, "Préférences des membres")
        assert "jeu. 10:00–13:00" in text_of(section)
        assert "Préféré" in text_of(section)
        assert "Indisponible" in text_of(section)

    # /core/ui/component-header/language-change
    # /planning/ui/component-members-preferences/title
    # /planning/ui/component-members-preferences/none
    def test_without_a_slot_shows_none_in_french(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        client.cookies.set("language", "fr")

        section = slots_section(client, planning.slug, "Préférences des membres")

        assert section == "Préférences des membres Aucun"

    # /planning/operations/show-members-preferences/manager
    # /planning/ui/page-slots/preferences
    def test_a_volunteer_does_not_see_it(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen_mine(planning, planning.chloe_client, thursday, "unavailable")

        page = slots_page(planning.bruno_client, planning.slug)

        assert "Weekly slots" in text_of(part(page, "main"))
        assert "Members' preferences" not in text_of(page, hidden=True)
        assert list(parse(page).first("main").elements("select", hidden=True)) == []


def chosen_mine(planning: Planning, as_client: Any, slot: dict[str, Any], value: str) -> None:
    """The user chooses `value` for `slot` in their own My preferences."""
    text = shown_text(set_my_preference(as_client, planning.slug, slot["id"], value))
    assert GENERIC not in text, text


class TestChoosingAMembersPreference:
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

        chosen_for(planning, planning.bruno, thursday, value)

        assert stored(planning) == {("Bruno", THU, value)}
        assert own_preference(planning.bruno_client, planning.slug) == label

    # /planning/operations/set-preference/set
    # /planning/model/planning/preference-single
    def test_replaces_the_previous_one(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen_mine(planning, planning.bruno_client, thursday, "preferred")

        chosen_for(planning, planning.bruno, thursday, "unavailable")

        assert stored(planning) == {("Bruno", THU, "unavailable")}

    # /planning/ui/component-preference/choice-change
    # /planning/operations/set-preference/deleted
    def test_none_deletes_it(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen_mine(planning, planning.bruno_client, thursday, "preferred")

        chosen_for(planning, planning.bruno, thursday, "")

        assert stored(planning) == set()
        assert own_preference(planning.bruno_client, planning.slug) == "—"

    # /planning/operations/set-preference/deleted
    def test_none_without_a_preference_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")

        chosen_for(planning, planning.bruno, thursday, "")

        assert stored(planning) == set()

    # /planning/operations/set-preference/set
    def test_sets_only_that_members_preference_on_that_slot(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        chosen_mine(planning, planning.chloe_client, thursday, "possible")

        chosen_for(planning, planning.bruno, thursday, "preferred")

        assert stored(planning) == {("Bruno", THU, "preferred"), ("Chloé", THU, "possible")}

    # /planning/ui/component-preference/choice-change
    # /planning/operations/set-preference/set
    def test_a_manager_sets_their_own(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")

        chosen_for(planning, planning.alice, thursday, "possible")

        assert stored(planning) == {("Alice", THU, "possible")}

    # /common/api-server/general/malformed
    @pytest.mark.parametrize("body", [{"value": "maybe"}, {"value": None}, {}])
    def test_a_missing_or_invalid_value_shows_the_generic_error_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen_mine(planning, planning.bruno_client, thursday, "preferred")

        response = client.post(
            f"/association/{planning.slug}/slots/preferences/{thursday['id']}"
            f"/{planning.bruno['id']}",
            json=body,
        )

        assert GENERIC in shown_text(response)
        assert stored(planning) == {("Bruno", THU, "preferred")}

    # /planning/ui/component-preference/choice-change/unknown
    # /planning/ui/component-members-preferences/failed
    # /planning/operations/set-preference/unknown
    def test_an_unknown_slot_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")

        response = set_member_preference(
            client, planning.slug, UNKNOWN_ID, planning.bruno["id"], "preferred"
        )

        assert GENERIC in shown_text(response)
        assert stored(planning) == set()

    # /planning/ui/component-preference/choice-change/unknown
    # /planning/ui/component-members-preferences/failed
    # /planning/operations/set-preference/unknown
    def test_a_slot_of_another_association_shows_the_generic_error_and_sets_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville", unique_slug())
        slot = add_slot(client, other, "saturday", "14:00", "18:00")

        for member in (planning.alice, planning.bruno):
            response = set_member_preference(
                client, planning.slug, slot["id"], member["id"], "preferred"
            )
            assert GENERIC in shown_text(response)

        assert preferences_stored(client, other["slug"]) == set()

    # /planning/ui/component-preference/choice-change/not-member
    # /planning/ui/component-members-preferences/failed
    # /planning/operations/set-preference/not-member
    # /planning/model/planning/preference-member
    def test_a_user_who_is_not_a_member_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        outsider = sign_up(new_client(), "Zoé", unique_email("Zoe"))

        for user_id in (outsider["id"], UNKNOWN_ID, "not-an-id"):
            response = set_member_preference(
                client, planning.slug, thursday["id"], user_id, "preferred"
            )
            assert GENERIC in shown_text(response)

        assert stored(planning) == set()

    # /planning/ui/component-preference/choice-change/unknown
    # /planning/ui/component-members-preferences/failed
    # /planning/operations/set-preference/unknown
    def test_none_on_a_slot_of_another_association_shows_the_generic_error_and_deletes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville", unique_slug())
        slot = add_slot(client, other, "saturday", "14:00", "18:00")
        alice = planning.alice["id"]
        assert GENERIC not in shown_text(
            set_member_preference(client, other["slug"], slot["id"], alice, "preferred")
        )

        response = set_member_preference(client, planning.slug, slot["id"], alice, "")

        assert GENERIC in shown_text(response)
        assert preferences_stored(client, other["slug"]) == {
            ("Alice", "Sat 14:00–18:00", "preferred")
        }

    # /planning/ui/component-preference/choice-change/unknown
    # /planning/ui/component-members-preferences/failed
    # /planning/operations/set-preference/unknown
    def test_none_on_an_unknown_slot_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen_mine(planning, planning.bruno_client, thursday, "preferred")

        response = set_member_preference(
            client, planning.slug, UNKNOWN_ID, planning.bruno["id"], ""
        )

        assert GENERIC in shown_text(response)
        assert stored(planning) == {("Bruno", THU, "preferred")}

    # /planning/ui/component-preference/choice-change/not-member
    # /planning/ui/component-members-preferences/failed
    # /planning/operations/set-preference/not-member
    def test_none_for_a_user_who_is_not_a_member_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen_mine(planning, planning.bruno_client, thursday, "preferred")
        outsider = sign_up(new_client(), "Zoé", unique_email("Zoe"))

        for user_id in (outsider["id"], UNKNOWN_ID, "not-an-id"):
            response = set_member_preference(client, planning.slug, thursday["id"], user_id, "")
            assert GENERIC in shown_text(response)

        assert stored(planning) == {("Bruno", THU, "preferred")}

    # /planning/ui/component-preference/choice-change/other
    # /planning/ui/component-members-preferences/failed
    # /planning/operations/set-preference/other
    def test_a_volunteer_sets_nothing_and_sees_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        chosen_mine(planning, planning.chloe_client, thursday, "possible")

        for value in ("preferred", ""):
            response = set_member_preference(
                planning.bruno_client, planning.slug, thursday["id"], planning.chloe["id"], value
            )
            assert GENERIC in shown_text(response)

        assert stored(planning) == {("Chloé", THU, "possible")}

    # /planning/operations/set-preference/member
    def test_a_non_member_sets_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")

        set_member_preference(
            other_user(new_client), planning.slug, thursday["id"], planning.bruno["id"], "preferred"
        )

        assert stored(planning) == set()


class TestPreferenceAndSlot:
    # /planning/operations/delete-slot/deleted
    def test_deleting_a_slot_deletes_its_preferences(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursday = planning.add_slot("thursday", "10:00", "13:00")
        saturday = planning.add_slot("saturday", "10:00", "13:00")
        chosen_mine(planning, planning.bruno_client, thursday, "preferred")
        chosen_mine(planning, planning.bruno_client, saturday, "possible")

        planning.delete_slot(thursday)

        assert stored(planning) == {("Bruno", SAT, "possible")}

    # /planning/operations/edit-slot/edited
    def test_editing_a_slot_keeps_its_preferences(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")
        chosen_mine(planning, planning.bruno_client, slot, "preferred")

        planning.edit_slot(slot, "friday", "14:00", "17:00")

        assert stored(planning) == {("Bruno", "Fri 14:00–17:00", "preferred")}

    # /planning/operations/delete-slot/deleted
    def test_a_slot_added_again_has_no_preferences(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        slot = planning.add_slot("thursday", "10:00", "13:00")
        chosen_mine(planning, planning.bruno_client, slot, "preferred")
        planning.delete_slot(slot)

        planning.add_slot("thursday", "10:00", "13:00")

        assert stored(planning) == set()
