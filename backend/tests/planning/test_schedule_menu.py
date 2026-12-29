# ruff: noqa: RUF001  (menu titles are written with a middle dot and times with an en dash)
from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from litestar.exceptions import NotFoundException

from gilda.planning.services import PlanningService, TakenException
from tests.conftest import clock
from tests.page import dialog_named, dialogs_named
from tests.planning.conftest import (
    GENERIC,
    WEEKDAYS,
    Planning,
    add_absence,
    add_absence_of,
    add_member,
    add_slot,
    cancel_registration,
    confirm_registration,
    create_association,
    day_in,
    day_label,
    day_of_week,
    day_shown,
    delete_note,
    headings_of,
    icon_names_of,
    leaves,
    names_offered,
    open_menu,
    opened_weeks,
    opens_menu,
    patched,
    patches,
    propose,
    run_sql_rows,
    save_note,
    schedule_entries,
    schedule_shown,
    scripts_of,
    set_member_preference,
    set_period,
    shown_text,
    sign_up,
    sign_up_for,
    text_of,
    unique_email,
    write_note,
)

UNKNOWN_ID = "00000000-0000-4000-8000-000000000000"
TAKEN = "Someone took this slot in the meantime."
PAST = "This day is past."
ASK_BRUNO = "Take this slot from Bruno?"


def after(day: str, hour: int, minute: int = 0) -> datetime:
    """`hour`:`minute` in Paris on the day after `day`."""
    next_day = date.fromordinal(date.fromisoformat(day).toordinal() + 1)
    return datetime.fromisoformat(f"{next_day}T{hour:02}:{minute:02}").replace(
        tzinfo=ZoneInfo("Europe/Paris")
    )


def assert_in_element(response: Any, element_id: str, message: str) -> None:
    """The message shows in the element, which keeps its place in the page."""
    found = [
        element.text
        for patch in patches(response)
        for element in patch.root.elements()
        if element.get("id") == element_id
    ]
    assert found == [message], response.text


def assert_only_past_in_menu(response: Any, day: str) -> None:
    """The menu loads again with only its title and "This day is past.", no confirmation opens
    again, the menu stays open, and the weeks show again, `day` among them."""
    menus = [
        element
        for patch in patches(response)
        for element in patch.root.elements()
        if element.get("id") == "occurrence-menu-body"
    ]
    assert [menu.text for menu in menus] == [f"{day_label(day)} · 10–13 {PAST}"], response.text
    assert response.text.count(PAST) == 1, response.text
    assert not any("showModal" in script for script in scripts_of(response))
    assert not any("hidePopover" in script for script in scripts_of(response))
    assert headings_of(schedule_entries(patched(response))), response.text
    assert day_label(day) in str(schedule_entries(patched(response))), response.text


def assert_taken_in_menu(response: Any, day: str, entry: str) -> None:
    """The menu loads again with "Someone took this slot in the meantime.", which shows nowhere
    else; no confirmation opens again, the menu stays open, and the weeks show `entry` on
    `day`."""
    ids = [e.get("id") for patch in patches(response) for e in patch.root.elements(hidden=True)]
    assert "occurrence-menu-body" in ids, response.text
    assert_in_element(response, "menu-error", TAKEN)
    assert response.text.count(TAKEN) == 1, response.text
    assert not any("showModal" in script for script in scripts_of(response))
    assert not any("hidePopover" in script for script in scripts_of(response))
    assert day_in(schedule_entries(patched(response)), day) == entry


def assert_done_in_menu(response: Any, day: str, entry: str) -> None:
    """The menu closes without a message, and the weeks show again, with `entry` on `day`."""
    text = shown_text(response)
    for message in (GENERIC, TAKEN, PAST):
        assert message not in text
    assert any("hidePopover" in script for script in scripts_of(response)), response.text
    assert day_in(schedule_entries(patched(response)), day) == entry


def assert_done_from_a_confirmation(response: Any, day: str, entry: str) -> None:
    """The confirmation closes, and the menu with it, as `assert_done_in_menu` says."""
    assert_done_in_menu(response, day, entry)
    closes = [s for s in scripts_of(response) if "dialog" in s and ".close()" in s]
    assert closes, response.text


def registrations_stored(planning: Planning) -> list[tuple[str, str]]:
    """The registrations of the association, each as its id, which no screen shows, and its
    status."""
    rows = run_sql_rows(
        "SELECT id, status FROM registration WHERE association_id = :id ORDER BY id",
        id=planning.id,
    )
    return [(str(row[0]), str(row[1])) for row in rows]


def thursday_planning(client: Any, new_client: Callable[[], Any]) -> tuple[Planning, str]:
    """A planning with a slot on Thursday 10:00-13:00, and next week's Thursday."""
    planning = Planning(client, new_client)
    planning.add_slot("thursday", "10:00", "13:00")
    return planning, day_of_week("thursday")


def proposed_to_bruno(client: Any, new_client: Callable[[], Any]) -> tuple[Planning, str, Any]:
    """Alice has proposed next week's Thursday to Bruno."""
    planning, thursday = thursday_planning(client, new_client)
    registration = planning.registered(client, planning.bruno, thursday, "10:00", "13:00")
    return planning, thursday, registration


def other_user(new_client: Callable[[], Any]) -> Any:
    """Zoé, signed in on her own client, who is not a member."""
    other = new_client()
    sign_up(other, "Zoé", unique_email("Zoe"))
    return other


def menu_patch(as_client: Any, slug: str, day: str) -> str:
    """The HTML that opening the menu of the occurrence of `day` from 10:00 to 13:00 patches
    in."""
    return patched(open_menu(as_client, slug, day, "10:00", "13:00"))


def menu_text(as_client: Any, slug: str, day: str) -> str:
    """What the menu of the occurrence of `day` from 10:00 to 13:00 shows, its spaces
    collapsed."""
    return text_of(menu_patch(as_client, slug, day))


def today_in_paris() -> date:
    return clock.today("Europe/Paris")


class TestMenu:
    # /planning/ui/dialog-occurrence-menu/title
    def test_is_titled_with_its_day_and_times(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        text = menu_text(planning.bruno_client, planning.slug, thursday)

        assert f"{day_label(thursday)} · 10–13" in text

    # /planning/ui/dialog-occurrence-menu/title
    # /planning/ui/dialog-occurrence-menu/sign-up
    # /core/ui/component-header/language-change
    def test_the_title_follows_the_language(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.bruno_client.cookies.set("language", "fr")

        clock.move_to(datetime(2026, 11, 9, 9, 0, tzinfo=UTC))
        text = menu_text(planning.bruno_client, planning.slug, "2026-11-12")

        assert "jeu. 12 nov. · 10–13" in text
        assert "S'inscrire" in text

    # /planning/ui/dialog-occurrence-menu/sign-up
    # /planning/ui/dialog-occurrence-menu/confirm
    # /planning/ui/dialog-occurrence-menu/cancel
    def test_a_free_occurrence_offers_sign_up(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        for as_client in (planning.bruno_client, planning.alice_client):
            text = menu_text(as_client, planning.slug, thursday)
            assert "Sign up" in text
            assert "Confirm" not in text
            assert "Cancel registration" not in text

    # /planning/ui/dialog-occurrence-menu/sign-up
    # /planning/ui/dialog-occurrence-menu/cancel
    def test_a_cancelled_registration_offers_sign_up(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)

        for as_client in (planning.bruno_client, planning.chloe_client):
            text = menu_text(as_client, planning.slug, thursday)
            assert "Sign up" in text
            assert "Cancel registration" not in text

    # /planning/ui/dialog-occurrence-menu/cancel
    # /planning/ui/dialog-occurrence-menu/sign-up
    # /planning/ui/dialog-occurrence-menu/confirm
    def test_the_users_own_confirmed_registration_offers_cancel_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")

        text = menu_text(planning.bruno_client, planning.slug, thursday)

        assert "Cancel registration…" in text
        assert "Sign up" not in text
        assert "Confirm" not in text

    # /planning/ui/dialog-occurrence-menu/cancel
    # /planning/ui/dialog-occurrence-menu/sign-up
    def test_a_managers_own_registration_offers_cancel_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(client, planning.alice, thursday, "10:00", "13:00")

        text = menu_text(client, planning.slug, thursday)

        assert "Cancel registration…" in text
        assert "Sign up" not in text

    # /planning/ui/dialog-occurrence-menu/confirm
    # /planning/ui/dialog-occurrence-menu/cancel
    # /planning/ui/dialog-occurrence-menu/sign-up
    def test_the_users_own_proposed_registration_offers_confirm_and_cancel_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, _ = proposed_to_bruno(client, new_client)

        text = menu_text(planning.bruno_client, planning.slug, thursday)

        assert "Confirm" in text
        assert "Cancel registration…" in text
        assert "Sign up" not in text

    # /planning/ui/dialog-occurrence-menu/title
    # /planning/ui/dialog-occurrence-menu/sign-up
    # /planning/ui/dialog-occurrence-menu/confirm
    # /planning/ui/dialog-occurrence-menu/cancel
    # /planning/ui/dialog-occurrence-menu/take-over
    # /planning/ui/dialog-occurrence-menu/replace-dialog
    # /planning/ui/dialog-replace-the-registration/question
    def test_another_members_registration_offers_a_volunteer_only_to_take_it_over(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, _ = proposed_to_bruno(client, new_client)

        text = menu_text(planning.chloe_client, planning.slug, thursday)

        assert f"{day_label(thursday)} · 10–13" in text
        assert TAKE_OVER in text
        assert dialogs_named(menu_patch(planning.chloe_client, planning.slug, thursday), ASK_BRUNO)
        for absent in ["Sign up", "Confirm", "Cancel registration"]:
            assert absent not in text

    # /planning/operations/show-occurrence/volunteer
    # /planning/ui/dialog-occurrence-menu/confirm
    # /planning/ui/dialog-occurrence-menu/cancel
    # /planning/ui/dialog-occurrence-menu/sign-up
    def test_an_obsolete_proposed_registration_offers_cancel_registration_but_not_confirm(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, _ = proposed_to_bruno(client, new_client)
        planning.delete_slot(planning.slots[0])

        text = menu_text(planning.bruno_client, planning.slug, thursday)

        assert f"{day_label(thursday)} · 10–13" in text
        assert "Cancel registration…" in text
        assert "Confirm" not in text
        assert "Sign up" not in text

    # /planning/operations/show-occurrence/volunteer
    # /planning/ui/dialog-occurrence-menu/cancel
    def test_an_obsolete_confirmed_registration_offers_cancel_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")
        planning.delete_slot(planning.slots[0])

        text = menu_text(planning.bruno_client, planning.slug, thursday)

        assert "Cancel registration…" in text

    # /planning/ui/dialog-occurrence-menu/cancel-dialog
    # /planning/ui/dialog-cancel-the-registration/question
    # /planning/ui/dialog-cancel-the-registration/confirm
    # /planning/ui/dialog-cancel-the-registration/keep
    def test_cancel_registration_asks_before_cancelling(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")

        text = menu_text(planning.bruno_client, planning.slug, thursday)

        assert "Cancel this registration?" in text
        assert "Yes, cancel" in text
        assert "Keep it" in text

    # /planning/ui/dialog-occurrence-menu/confirm
    # /planning/ui/dialog-cancel-the-registration/question
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday, _ = proposed_to_bruno(client, new_client)
        planning.bruno_client.cookies.set("language", "fr")

        text = menu_text(planning.bruno_client, planning.slug, thursday)

        for present in ["Confirmer", "Annuler l'inscription…", "Annuler cette inscription ?"]:
            assert present in text

    # /common/api-server/general/malformed
    @pytest.mark.parametrize(
        "body",
        [
            {"start": "10:00", "end": "13:00"},
            {"date": "12/11/2026", "start": "10:00", "end": "13:00"},
            {"date": "2026-11-12", "start": "", "end": "13:00"},
        ],
    )
    def test_a_missing_or_invalid_field_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, Any]
    ) -> None:
        planning, _ = thursday_planning(client, new_client)

        text = shown_text(client.post(f"/association/{planning.slug}/menu", json=body))

        assert GENERIC in text
        assert "Sign up" not in text

    # /planning/operations/show-occurrence/member
    # /planning/ui/dialog-occurrence-menu/show/member
    def test_a_non_member_is_offered_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = open_menu(other_user(new_client), planning.slug, thursday, "10:00", "13:00")

        text = shown_text(response)
        assert GENERIC in text
        assert "Sign up" not in text

    # /planning/operations/show-occurrence/signed-out
    # /common/ui/general/signed-out
    def test_signed_out_leads_to_sign_in(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = open_menu(new_client(), planning.slug, thursday, "10:00", "13:00")
        text = shown_text(response)

        assert leaves(response)
        assert "Sign up" not in text


class TestLoadOfTheMenu:
    @staticmethod
    def title(day: str) -> str:
        return f"{day_label(day)} · 10–13"

    # /planning/ui/dialog-occurrence-menu/show/volunteer
    # /planning/operations/show-occurrence/volunteer
    # /planning/ui/dialog-occurrence-menu/title
    def test_a_day_from_today_on_shows_the_rest(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = open_menu(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")
        text = shown_text(response)

        assert self.title(thursday) in text
        assert "Sign up" in text
        assert GENERIC not in text
        assert PAST not in text

    # /planning/ui/dialog-occurrence-menu/show/past
    # /planning/operations/show-occurrence/past
    # /core/model/association/today
    @pytest.mark.parametrize("by_manager", [False, True])
    def test_a_day_past_when_the_load_ends_shows_only_its_title_and_the_message(
        self, client: Any, new_client: Callable[[], Any], by_manager: bool
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        as_client = client if by_manager else planning.bruno_client
        weeks = opened_weeks()

        # 00:30 in Paris on the day after, still the Thursday in UTC.
        clock.move_to(after(thursday, 0, 30))
        response = open_menu(as_client, planning.slug, thursday, "10:00", "13:00", weeks)
        text = shown_text(response)

        assert self.title(thursday) in text
        assert PAST in text
        assert GENERIC not in text
        assert "Sign up" not in text
        assert "Bruno" not in text
        assert "Chloé" not in text

    # /planning/ui/page-schedule/new-day
    # /planning/ui/page-schedule/new-day/schedule
    def test_the_weeks_then_show_again_at_once_with_no_menu_on_the_past_day(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        weeks = opened_weeks()

        clock.move_to(after(thursday, 0, 30))
        response = open_menu(
            planning.bruno_client, planning.slug, thursday, "10:00", "13:00", weeks
        )

        entries = schedule_entries(patched(response))
        assert day_in(entries, thursday) == "[]"
        assert len(headings_of(entries)) == 6
        assert not opens_menu(patched(response), thursday)

    # /planning/ui/dialog-occurrence-menu/show/past
    # /core/ui/component-header/language-change
    def test_the_past_message_follows_the_language(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.bruno_client.cookies.set("language", "fr")

        clock.move_to(after(thursday, 0, 30))
        text = shown_text(
            open_menu(
                planning.bruno_client, planning.slug, thursday, "10:00", "13:00", opened_weeks()
            )
        )

        assert "Ce jour est passé." in text

    # /planning/ui/dialog-occurrence-menu/show
    # /planning/ui/dialog-occurrence-menu/show/past
    # /planning/operations/show-occurrence/past
    def test_a_past_day_wins_over_a_failed_load(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        weeks = opened_weeks()

        clock.move_to(after(thursday, 0, 30))
        response = open_menu(
            planning.bruno_client, planning.slug, thursday, "14:00", "15:00", weeks
        )
        text = shown_text(response)

        assert PAST in text
        assert GENERIC not in text

    # /planning/ui/dialog-occurrence-menu/show
    # /planning/operations/show-occurrence/past
    def test_today_is_not_past(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        today = today_in_paris()
        planning.add_slot(WEEKDAYS[today.weekday()], "23:00", "23:30")

        text = shown_text(
            open_menu(planning.bruno_client, planning.slug, today.isoformat(), "23:00", "23:30")
        )

        assert "Sign up" in text
        assert PAST not in text

    # /planning/ui/dialog-occurrence-menu/show/no-occurrence
    # /planning/operations/show-occurrence/no-occurrence
    def test_an_occurrence_that_does_not_exist_shows_only_its_title_and_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = open_menu(planning.bruno_client, planning.slug, thursday, "14:00", "15:00")
        text = shown_text(response)

        assert f"{day_label(thursday)} · 14–15" in text
        assert GENERIC in text
        assert "Sign up" not in text

    # /planning/ui/dialog-occurrence-menu/show/member
    # /planning/operations/show-occurrence/member
    def test_a_user_who_is_not_a_member_gets_only_its_title_and_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = open_menu(other_user(new_client), planning.slug, thursday, "10:00", "13:00")
        text = shown_text(response)

        assert self.title(thursday) in text
        assert GENERIC in text
        assert "Sign up" not in text


def free_thursday(client: Any, new_client: Callable[[], Any]) -> tuple[Planning, str]:
    """A planning with a slot on Thursday 10:00-13:00, and the Thursday two weeks ahead, which
    holds no registration."""
    planning = Planning(client, new_client)
    planning.add_slot("thursday", "10:00", "13:00")
    return planning, day_of_week("thursday", 2)


def texts_offered(as_client: Any, slug: str, day: str) -> list[str]:
    """The text of each name the menu of the occurrence of `day` offers, in order."""
    return [text for text, _ in names_offered(as_client, slug, day)]


def icons_of(as_client: Any, slug: str, day: str, name: str) -> list[str]:
    """The text of each icon of the name `name` in the menu of the occurrence of `day`."""
    found = [icons for text, icons in names_offered(as_client, slug, day) if text == name]
    assert len(found) == 1, (name, names_offered(as_client, slug, day))
    return found[0]


def prefer(planning: Planning, user: dict[str, Any], value: str) -> None:
    """Alice sets the preference of `user` for the first slot in Members' preferences."""
    response = set_member_preference(
        planning.alice_client, planning.slug, planning.slots[0]["id"], user["id"], value
    )
    assert GENERIC not in shown_text(response)


def with_period(planning: Planning) -> None:
    """Sets the planning period from next week's Monday to the Sunday three weeks ahead."""
    response = set_period(
        planning.alice_client, planning.slug, day_of_week("monday", 1), day_of_week("sunday", 3)
    )
    assert GENERIC not in shown_text(response)


class TestManagersMenu:
    # /planning/ui/dialog-occurrence-menu/sign-up
    # /planning/ui/dialog-occurrence-menu/names
    # /planning/operations/show-occurrence/manager
    def test_a_free_occurrence_offers_the_members_display_names(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)

        text = menu_text(client, planning.slug, thursday)

        assert "Sign up" in text
        assert texts_offered(client, planning.slug, thursday) == ["Alice", "Bruno", "Chloé"]

    # /planning/ui/dialog-occurrence-menu/names
    def test_the_members_display_names_show_under_propose_to(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)

        text = menu_text(client, planning.slug, thursday)
        volunteers_text = menu_text(planning.bruno_client, planning.slug, thursday)

        assert "Propose to:" in text
        assert text.index("Propose to:") < min(text.index(n) for n in ["Alice", "Bruno", "Chloé"])
        assert "Sign up" in volunteers_text
        assert "Propose to:" not in volunteers_text

    # /planning/ui/dialog-occurrence-menu/names
    def test_a_cancelled_registration_offers_the_members_display_names(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)

        assert texts_offered(client, planning.slug, thursday) == ["Alice", "Bruno", "Chloé"]

    # /planning/ui/dialog-occurrence-menu/names
    def test_a_volunteer_is_offered_no_names(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)

        assert names_offered(planning.bruno_client, planning.slug, thursday) == []
        text = menu_text(planning.bruno_client, planning.slug, thursday)
        assert "Sign up" in text
        assert "Alice" not in text
        assert "Chloé" not in text

    # /planning/ui/dialog-occurrence-menu/names
    def test_a_taken_occurrence_offers_the_names_but_the_registered_members(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, _ = proposed_to_bruno(client, new_client)

        assert texts_offered(client, planning.slug, thursday) == ["Alice", "Chloé"]

    # /planning/ui/dialog-occurrence-menu/names
    def test_the_names_of_a_taken_occurrence_show_under_propose_to(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, _ = proposed_to_bruno(client, new_client)

        text = menu_text(client, planning.slug, thursday)

        assert "Propose to:" in text
        assert text.index("Propose to:") < min(text.index(n) for n in ["Alice", "Chloé"])

    # /planning/ui/dialog-occurrence-menu/names
    def test_a_confirmed_occurrence_offers_the_names_but_the_registered_members(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        assert texts_offered(client, planning.slug, thursday) == ["Alice", "Bruno"]

    # /planning/ui/dialog-occurrence-menu/names
    # /planning/ui/dialog-occurrence-menu/name
    # /planning/ui/dialog-occurrence-menu/absent
    # /planning/ui/dialog-occurrence-menu/order
    def test_the_names_of_a_taken_occurrence_show_as_those_of_a_free_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        with_period(planning)
        planning.registered(client, planning.alice, day_of_week("thursday", 1), "10:00", "13:00")
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")
        add_absence(planning.bruno_client, planning, thursday, thursday)

        names = names_offered(client, planning.slug, thursday)

        assert [text for text, _ in names] == ["Alice (1)", "Bruno (0)"]
        assert names[0][1] == []
        assert names[1][1] == [f"Absent {day_label(thursday)} {thursday[:4]}"]

    # /planning/ui/dialog-occurrence-menu/names
    def test_a_volunteer_is_offered_no_names_on_a_taken_occurrence(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        assert names_offered(planning.bruno_client, planning.slug, thursday) == []

    # /planning/ui/dialog-occurrence-menu/confirm
    # /planning/ui/dialog-occurrence-menu/cancel
    # /planning/ui/dialog-occurrence-menu/sign-up
    def test_another_members_proposed_registration_offers_confirm_and_cancel_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, _ = proposed_to_bruno(client, new_client)

        text = menu_text(client, planning.slug, thursday)

        assert "Confirm" in text
        assert "Cancel registration…" in text
        assert "Sign up" not in text

    # /planning/ui/dialog-occurrence-menu/cancel
    # /planning/ui/dialog-occurrence-menu/confirm
    # /planning/ui/dialog-occurrence-menu/sign-up
    def test_another_members_confirmed_registration_offers_cancel_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")

        text = menu_text(client, planning.slug, thursday)

        assert "Cancel registration…" in text
        assert "Confirm" not in text
        assert "Sign up" not in text

    # /planning/operations/show-occurrence/manager
    # /planning/ui/dialog-occurrence-menu/cancel
    # /planning/ui/dialog-occurrence-menu/confirm
    # /planning/ui/dialog-occurrence-menu/names
    def test_another_members_obsolete_registration_offers_cancel_registration_but_not_confirm(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, _ = proposed_to_bruno(client, new_client)
        planning.delete_slot(planning.slots[0])

        text = menu_text(client, planning.slug, thursday)

        assert "Cancel registration…" in text
        assert "Confirm" not in text
        assert names_offered(client, planning.slug, thursday) == []

    # /planning/ui/dialog-occurrence-menu/names
    # /planning/operations/show-occurrence/manager
    def test_a_member_of_another_association_is_not_offered(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        other = create_association(client, "Repair Café Belleville")
        zoe_email = unique_email("Zoe")
        sign_up(new_client(), "Zoé", zoe_email)
        add_member(client, other["slug"], "Zoé", zoe_email)

        assert texts_offered(client, planning.slug, thursday) == ["Alice", "Bruno", "Chloé"]


class TestRegistrationCount:
    # /planning/ui/dialog-occurrence-menu/name
    # /planning/operations/show-occurrence/count
    def test_without_a_planning_period_no_count_is_shown(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        planning.registered(
            planning.bruno_client, planning.bruno, day_of_week("thursday", 1), "10:00", "13:00"
        )

        assert texts_offered(client, planning.slug, thursday) == ["Alice", "Bruno", "Chloé"]

    # /planning/ui/dialog-occurrence-menu/name
    # /planning/operations/show-occurrence/count
    def test_each_name_is_followed_by_its_count(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        with_period(planning)

        assert set(texts_offered(client, planning.slug, thursday)) == {
            "Alice (0)",
            "Bruno (0)",
            "Chloé (0)",
        }

    # /planning/ui/dialog-occurrence-menu/name
    # /planning/model/registration/registration-count
    def test_counts_proposed_and_confirmed_registrations(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        planning.add_slot("saturday", "10:00", "13:00")
        with_period(planning)
        planning.registered(
            planning.bruno_client, planning.bruno, day_of_week("thursday", 1), "10:00", "13:00"
        )
        planning.registered(client, planning.bruno, day_of_week("saturday", 1), "10:00", "13:00")
        planning.registered(client, planning.chloe, day_of_week("saturday", 2), "10:00", "13:00")

        assert set(texts_offered(client, planning.slug, thursday)) == {
            "Alice (0)",
            "Bruno (2)",
            "Chloé (1)",
        }

    # /planning/ui/dialog-occurrence-menu/name
    # /planning/model/registration/registration-count
    def test_does_not_count_cancelled_registrations(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        with_period(planning)
        registration = planning.registered(
            planning.bruno_client, planning.bruno, day_of_week("thursday", 1), "10:00", "13:00"
        )
        planning.cancel(planning.bruno_client, registration)

        assert "Bruno (0)" in texts_offered(client, planning.slug, thursday)

    # /planning/ui/dialog-occurrence-menu/name
    # /planning/model/registration/registration-count
    def test_does_not_count_registrations_outside_the_planning_period(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        for weeks_ahead in (1, 2, 3):
            day = day_of_week("thursday", weeks_ahead)
            planning.registered(planning.bruno_client, planning.bruno, day, "10:00", "13:00")
        thursday = day_of_week("thursday", 2)
        assert GENERIC not in shown_text(set_period(client, planning.slug, thursday, thursday))

        offered = texts_offered(client, planning.slug, day_of_week("saturday", 2))

        assert "Bruno (1)" in offered

    # /planning/ui/dialog-occurrence-menu/name
    # /planning/model/registration/registration-count
    def test_does_not_count_obsolete_registrations(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        thursdays = planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        with_period(planning)
        planning.registered(
            planning.bruno_client, planning.bruno, day_of_week("thursday", 1), "10:00", "13:00"
        )
        planning.delete_slot(thursdays)

        offered = texts_offered(client, planning.slug, day_of_week("saturday", 2))

        assert "Bruno (0)" in offered

    # /planning/ui/dialog-occurrence-menu/name
    # /planning/model/registration/registration-count
    def test_counts_only_the_associations_registrations(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        with_period(planning)
        other = Planning(new_client(), new_client)
        other.add_slot("thursday", "10:00", "13:00")
        add_member(other.alice_client, other.slug, "Bruno", planning.bruno["email"])
        other.registered(
            other.alice_client, planning.bruno, day_of_week("thursday", 1), "10:00", "13:00"
        )

        assert "Bruno (0)" in texts_offered(client, planning.slug, thursday)


class TestNameOrder:
    # /planning/ui/dialog-occurrence-menu/order
    # /planning/operations/show-occurrence/preference
    def test_names_are_sorted_by_preference(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        planning._volunteer(new_client, "David")
        prefer(planning, planning.alice, "unavailable")
        prefer(planning, planning.bruno, "possible")
        prefer(planning, planning.chloe, "preferred")

        assert texts_offered(client, planning.slug, thursday) == [
            "Chloé",
            "Bruno",
            "David",
            "Alice",
        ]

    # /planning/ui/dialog-occurrence-menu/order
    # /planning/model/occurrence/slot-of
    # /planning/operations/show-occurrence/preference
    def test_the_preference_is_for_the_occurrences_slot(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, _ = free_thursday(client, new_client)
        prefer(planning, planning.bruno, "unavailable")
        planning.add_slot("saturday", "10:00", "13:00")

        offered = texts_offered(client, planning.slug, day_of_week("saturday", 2))

        assert offered == ["Alice", "Bruno", "Chloé"]

    # /planning/ui/dialog-occurrence-menu/order
    # /planning/ui/dialog-occurrence-menu/absent
    def test_absent_members_come_last_whatever_their_preference(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        prefer(planning, planning.alice, "unavailable")
        prefer(planning, planning.bruno, "preferred")
        add_absence(planning.bruno_client, planning, thursday, thursday)

        assert texts_offered(client, planning.slug, thursday) == ["Chloé", "Alice", "Bruno"]

    # /planning/ui/dialog-occurrence-menu/order
    # /planning/ui/dialog-occurrence-menu/name
    def test_then_by_fewest_registrations(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday = free_thursday(client, new_client)
        planning.add_slot("saturday", "10:00", "13:00")
        with_period(planning)
        planning.registered(client, planning.alice, day_of_week("thursday", 1), "10:00", "13:00")
        planning.registered(client, planning.chloe, day_of_week("saturday", 1), "10:00", "13:00")
        planning.registered(client, planning.chloe, day_of_week("saturday", 2), "10:00", "13:00")

        assert texts_offered(client, planning.slug, thursday) == [
            "Bruno (0)",
            "Alice (1)",
            "Chloé (2)",
        ]

    # /planning/ui/dialog-occurrence-menu/order
    # /planning/ui/dialog-occurrence-menu/name
    def test_fewest_registrations_also_orders_absent_members(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        with_period(planning)
        planning.registered(client, planning.alice, day_of_week("thursday", 1), "10:00", "13:00")
        add_absence(client, planning, thursday, thursday)
        add_absence(planning.chloe_client, planning, thursday, thursday)
        prefer(planning, planning.alice, "preferred")

        assert texts_offered(client, planning.slug, thursday) == [
            "Bruno (0)",
            "Chloé (0)",
            "Alice (1)",
        ]

    # /planning/ui/dialog-occurrence-menu/order
    # /core/model/name/sort-key
    def test_then_by_display_name_ignoring_case_and_accents(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        planning._volunteer(new_client, "Zoé")
        planning._volunteer(new_client, "émile")

        assert texts_offered(client, planning.slug, thursday) == [
            "Alice",
            "Bruno",
            "Chloé",
            "émile",
            "Zoé",
        ]

    # /planning/ui/dialog-occurrence-menu/order
    def test_then_by_display_name(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday = free_thursday(client, new_client)
        prefer(planning, planning.chloe, "possible")
        prefer(planning, planning.alice, "possible")

        assert texts_offered(client, planning.slug, thursday) == ["Alice", "Chloé", "Bruno"]


class TestAbsenceIcon:
    # /planning/ui/dialog-occurrence-menu/absent
    # /planning/operations/show-occurrence/absence
    def test_an_absent_member_has_an_absence_icon(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")

        icons = icons_of(client, planning.slug, "2037-11-12", "Bruno")

        assert icons == ["Absent Mon 9 Nov 2037 – Sun 15 Nov 2037"]

    # /planning/ui/dialog-occurrence-menu/absent
    def test_a_one_day_absence_shows_one_date(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        add_absence(planning.bruno_client, planning, "2037-11-12", "2037-11-12")

        icons = icons_of(client, planning.slug, "2037-11-12", "Bruno")

        assert icons == ["Absent Thu 12 Nov 2037"]

    # /planning/ui/dialog-occurrence-menu/absent
    # /planning/operations/show-occurrence/absence
    def test_the_icon_shows_the_absence_covering_the_occurrences_date(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        add_absence(planning.bruno_client, planning, "2037-11-02", "2037-11-06")
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        add_absence(planning.bruno_client, planning, "2037-11-16", "2037-11-20")

        icons = icons_of(client, planning.slug, "2037-11-12", "Bruno")

        assert icons == ["Absent Mon 9 Nov 2037 – Sun 15 Nov 2037"]

    # /planning/ui/dialog-occurrence-menu/absent
    # /planning/operations/show-occurrence/absence
    # /planning/model/date-range/within
    def test_an_absence_not_covering_the_date_shows_no_icon(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        add_absence(planning.bruno_client, planning, "2037-11-13", "2037-11-15")
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-11")

        assert icons_of(client, planning.slug, "2037-11-12", "Bruno") == []

    # /planning/ui/dialog-occurrence-menu/absent
    # /planning/operations/show-occurrence/absence
    def test_an_absence_in_another_association_shows_no_icon(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        other = create_association(client, "Repair Café Belleville")
        add_absence_of(client, other, "2037-11-09", "2037-11-15")

        assert icons_of(client, planning.slug, "2037-11-12", "Alice") == []

    # /planning/ui/dialog-occurrence-menu/absent
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        client.cookies.set("language", "fr")

        icons = icons_of(client, planning.slug, "2037-11-12", "Bruno")

        assert icons == ["Absent du lun. 9 nov. 2037 au dim. 15 nov. 2037"]


NOTE = "Always group my registrations in pairs."


class TestNoteIcon:
    # /planning/ui/dialog-occurrence-menu/note
    # /planning/operations/show-occurrence/note
    def test_a_member_with_a_note_has_a_note_icon(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        assert icons_of(client, planning.slug, thursday, "Bruno") == [NOTE]
        assert icons_of(client, planning.slug, thursday, "Chloé") == []

    # /planning/ui/dialog-occurrence-menu/note
    def test_the_note_icon_is_named_note(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday = free_thursday(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        assert icon_names_of(client, planning.slug, thursday, "Bruno") == ["Note"]

    # /planning/ui/dialog-occurrence-menu/note
    def test_the_note_icon_is_named_note_in_french(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        add_absence(planning.bruno_client, planning, "2037-11-09", "2037-11-15")
        write_note(planning.bruno_client, planning, NOTE)
        client.cookies.set("language", "fr")

        names = icon_names_of(client, planning.slug, "2037-11-12", "Bruno")

        assert len(names) == 2
        assert "Note" in names
        assert any(name.startswith("Absent du ") for name in names)

    # /planning/ui/dialog-occurrence-menu/note
    # /planning/operations/show-occurrence/note
    def test_a_member_without_a_note_shows_no_icon_while_one_with_a_note_does(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        assert icons_of(client, planning.slug, thursday, "Bruno") == [NOTE]
        assert icons_of(client, planning.slug, thursday, "Chloé") == []

    # /planning/ui/dialog-occurrence-menu/note
    # /planning/operations/delete-note/deleted
    def test_a_deleted_note_shows_no_icon(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday = free_thursday(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)
        assert icons_of(client, planning.slug, thursday, "Bruno") == [NOTE]

        shown_text(delete_note(planning.bruno_client, planning.slug))

        assert icons_of(client, planning.slug, thursday, "Bruno") == []

    # /planning/ui/dialog-occurrence-menu/note
    # /planning/model/note-text/trimmed
    def test_a_refused_blank_text_leaves_the_note_and_its_icon(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        write_note(planning.bruno_client, planning, NOTE)

        shown_text(save_note(planning.bruno_client, planning.slug, "\t\n  \n"))

        assert icons_of(client, planning.slug, thursday, "Bruno") == [NOTE]

    # /planning/ui/dialog-occurrence-menu/note
    # /planning/operations/show-occurrence/note
    def test_a_note_in_another_association_shows_no_icon(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = free_thursday(client, new_client)
        other = create_association(client, "Repair Café Belleville")
        assert GENERIC not in shown_text(save_note(client, other["slug"], NOTE))

        assert icons_of(client, planning.slug, thursday, "Alice") == []

    # /planning/ui/dialog-occurrence-menu/absent
    # /planning/ui/dialog-occurrence-menu/note
    def test_an_absent_member_with_a_note_has_both_icons(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        add_absence(planning.bruno_client, planning, "2037-11-12", "2037-11-12")
        write_note(planning.bruno_client, planning, NOTE)

        icons = icons_of(client, planning.slug, "2037-11-12", "Bruno")

        assert sorted(icons) == sorted(["Absent Thu 12 Nov 2037", NOTE])


class TestSignUp:
    # /planning/ui/dialog-occurrence-menu/register-click
    # /planning/operations/register/self
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_a_volunteer_signing_up_is_confirmed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")
        text = shown_text(response)

        assert GENERIC not in text
        assert day_in(schedule_entries(patched(response)), thursday) == "[Bruno]"
        assert day_shown(client, planning.slug, thursday) == "[Bruno]"

    # /planning/ui/dialog-occurrence-menu/register-click
    # /planning/operations/register/self
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_a_manager_signing_up_is_confirmed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = sign_up_for(client, planning.slug, thursday, "10:00", "13:00")

        assert day_in(schedule_entries(patched(response)), thursday) == "[Alice]"
        assert day_shown(planning.bruno_client, planning.slug, thursday) == "[Alice]"

    # /planning/ui/dialog-occurrence-menu/register-click
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_shows_the_weeks_shown(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        late_thursday = day_of_week("thursday", 7)
        weeks = {"from": day_of_week("monday", -1), "to": day_of_week("sunday", 8)}

        response = sign_up_for(
            planning.bruno_client, planning.slug, late_thursday, "10:00", "13:00", weeks
        )

        entries = schedule_entries(patched(response))
        assert len(headings_of(entries)) == 10
        assert day_in(entries, late_thursday) == "[Bruno]"

    # /planning/ui/dialog-occurrence-menu/register-click/taken
    # /planning/ui/page-schedule/new-day
    # /planning/operations/register/taken
    # /planning/model/planning/registration-single
    def test_a_taken_occurrence_says_someone_took_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        response = sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")
        text = shown_text(response)

        assert TAKEN in text
        assert GENERIC not in text
        assert day_shown(client, planning.slug, thursday) == "[Chloé]"
        assert day_in(schedule_entries(patched(response)), thursday) == "[Chloé]"
        assert not any("hidePopover" in script for script in scripts_of(response))

    # /planning/ui/dialog-occurrence-menu/register-click/taken
    # /planning/ui/page-schedule/new-day
    # /planning/operations/register/taken
    # /planning/model/planning/registration-single
    def test_also_when_it_holds_a_proposed_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, _ = proposed_to_bruno(client, new_client)

        response = sign_up_for(planning.chloe_client, planning.slug, thursday, "10:00", "13:00")
        text = shown_text(response)

        assert TAKEN in text
        assert day_shown(client, planning.slug, thursday) == "[Bruno ?]"
        assert day_in(schedule_entries(patched(response)), thursday) == "[Bruno ?]"

    # /planning/ui/dialog-occurrence-menu/register-click/taken
    # /core/ui/component-header/language-change
    def test_the_taken_message_follows_the_language(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")
        planning.bruno_client.cookies.set("language", "fr")

        text = shown_text(
            sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")
        )

        assert "Quelqu'un a pris ce créneau entre-temps." in text

    # /planning/ui/dialog-occurrence-menu/show
    # /planning/ui/dialog-occurrence-menu/register-click/taken
    def test_the_menu_loads_again_and_keeps_the_message(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        response = sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")

        assert "Take over this slot…" in shown_text(response)
        assert "Sign up" not in shown_text(response)
        assert f"{day_label(thursday)} · 10–13" in shown_text(response)
        assert_in_element(response, "menu-error", TAKEN)

    # /planning/ui/dialog-occurrence-menu/show
    # /planning/ui/dialog-occurrence-menu/register-click/taken
    def test_a_manager_s_menu_loads_again_with_the_names_of_a_taken_occurrence(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        response = propose_bruno(client, planning, thursday)

        assert_in_element(response, "menu-error", TAKEN)
        assert "Propose to:" in shown_text(response)
        assert "Cancel registration…" in shown_text(response)
        assert "Sign up" not in shown_text(response)

    # /planning/ui/dialog-replace-the-registration/confirm-click/taken
    # /planning/ui/dialog-occurrence-menu/refused
    # /planning/ui/dialog-occurrence-menu/show
    def test_the_menu_loads_again_with_the_message_of_a_confirmation(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        response = propose(
            client,
            planning.slug,
            planning.bruno["id"],
            thursday,
            "10:00",
            "13:00",
            replacing=registration["id"],
        )

        assert_taken_in_menu(response, thursday, "[Chloé]")
        assert "Propose to:" in shown_text(response)
        assert "Cancel registration…" in shown_text(response)

    # /planning/operations/register/taken
    # /planning/operations/register/self
    def test_an_occurrence_whose_registration_was_cancelled_takes_a_new_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)

        response = sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")

        assert day_in(schedule_entries(patched(response)), thursday) == "[Bruno]"

    # /planning/operations/register/past
    # /planning/ui/dialog-occurrence-menu/register-click/past
    # /planning/ui/dialog-occurrence-menu/show/past
    # /planning/ui/page-schedule/new-day
    def test_an_occurrence_before_today_says_the_day_is_past(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, _ = thursday_planning(client, new_client)
        past = day_of_week("thursday", -1)

        response = sign_up_for(planning.bruno_client, planning.slug, past, "10:00", "13:00")
        text = shown_text(response)

        assert PAST in text
        assert GENERIC not in text
        assert day_shown(client, planning.slug, past) == "[]"
        assert_only_past_in_menu(response, past)
        assert not opens_menu(patched(response), past)

    # /planning/ui/dialog-occurrence-menu/register-click/past
    # /core/ui/component-header/language-change
    def test_the_past_message_follows_the_language(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, _ = thursday_planning(client, new_client)
        planning.bruno_client.cookies.set("language", "fr")

        text = shown_text(
            sign_up_for(
                planning.bruno_client,
                planning.slug,
                day_of_week("thursday", -1),
                "10:00",
                "13:00",
            )
        )

        assert "Ce jour est passé." in text

    # /planning/operations/register/past
    def test_today_is_not_before_today(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        today = today_in_paris()
        planning.add_slot(WEEKDAYS[today.weekday()], "23:00", "23:30")

        response = sign_up_for(
            planning.bruno_client, planning.slug, today.isoformat(), "23:00", "23:30"
        )
        text = shown_text(response)

        assert GENERIC not in text
        assert day_in(schedule_entries(patched(response)), today.isoformat()) == "[Bruno]"

    # /planning/operations/register/past
    # /core/model/association/today
    @pytest.mark.parametrize(
        ("now", "day", "taken"),
        [
            # Summer: 00:30 on 1 July in Paris (UTC+2), still 30 June in UTC.
            (datetime(2026, 6, 30, 22, 30, tzinfo=UTC), date(2026, 6, 30), False),
            (datetime(2026, 6, 30, 22, 30, tzinfo=UTC), date(2026, 7, 1), True),
            # Winter: 00:30 on 1 January in Paris (UTC+1), still 31 December in UTC.
            (datetime(2026, 12, 31, 23, 30, tzinfo=UTC), date(2026, 12, 31), False),
            (datetime(2026, 12, 31, 23, 30, tzinfo=UTC), date(2027, 1, 1), True),
            # 23:30 on 31 December in Paris: still today.
            (datetime(2026, 12, 31, 22, 30, tzinfo=UTC), date(2026, 12, 31), True),
        ],
    )
    def test_today_is_in_the_associations_timezone(
        self, client: Any, new_client: Callable[[], Any], now: datetime, day: date, taken: bool
    ) -> None:
        clock.move_to(now)
        planning = Planning(client, new_client)
        planning.add_slot(WEEKDAYS[day.weekday()], "10:00", "13:00")
        monday = day.toordinal() - day.weekday()
        weeks = {
            "from": date.fromordinal(monday - 7).isoformat(),
            "to": date.fromordinal(monday + 13).isoformat(),
        }

        text = shown_text(
            sign_up_for(
                planning.bruno_client, planning.slug, day.isoformat(), "10:00", "13:00", weeks
            )
        )

        assert GENERIC not in text, text
        assert (PAST in text) == (not taken), text
        assert day_shown(client, planning.slug, day.isoformat()) == ("[Bruno]" if taken else "[]")

    # /planning/operations/register/no-occurrence
    # /planning/ui/dialog-occurrence-menu/register-click/no-occurrence
    @pytest.mark.parametrize(
        ("weekday", "start", "end"),
        [
            ("friday", "10:00", "13:00"),
            ("thursday", "10:00", "12:00"),
            ("thursday", "09:00", "13:00"),
        ],
    )
    def test_no_occurrence_matching_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], weekday: str, start: str, end: str
    ) -> None:
        planning, _ = thursday_planning(client, new_client)

        text = shown_text(
            sign_up_for(planning.bruno_client, planning.slug, day_of_week(weekday), start, end)
        )

        assert GENERIC in text
        assert "Bruno" not in str(schedule_shown(client, planning.slug))

    # /planning/operations/register/no-occurrence
    # /planning/ui/dialog-occurrence-menu/register-click/no-occurrence
    def test_a_closure_date_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.add_closure(thursday, thursday)

        text = shown_text(
            sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")
        )

        assert GENERIC in text
        assert "Bruno" not in str(schedule_shown(client, planning.slug))

    # /planning/operations/register/no-occurrence
    # /planning/ui/dialog-occurrence-menu/register-click/no-occurrence
    def test_a_slot_of_another_association_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = create_association(client, "Repair Café Belleville")
        add_slot(client, other, "thursday", "10:00", "13:00")

        text = shown_text(
            sign_up_for(client, planning.slug, day_of_week("thursday"), "10:00", "13:00")
        )

        assert GENERIC in text

    # /common/api-server/general/malformed
    @pytest.mark.parametrize("missing", ["date", "start", "end"])
    def test_a_missing_field_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], missing: str
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        body = {
            "date": thursday,
            "start": "10:00",
            "end": "13:00",
            "from": day_of_week("monday", -1),
            "to": day_of_week("sunday", 4),
        }
        del body[missing]

        text = shown_text(client.post(f"/association/{planning.slug}/sign-up", json=body))

        assert GENERIC in text
        assert day_shown(client, planning.slug, thursday) == "[]"

    # /planning/operations/register/member
    def test_a_non_member_registers_no_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = sign_up_for(other_user(new_client), planning.slug, thursday, "10:00", "13:00")

        # Raw: no part of the schedule leaks, in an attribute either.
        assert "Week" not in response.text
        assert day_shown(client, planning.slug, thursday) == "[]"

    # /planning/operations/register/signed-out
    # /common/ui/general/signed-out
    def test_signed_out_leads_to_sign_in_and_registers_no_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = sign_up_for(new_client(), planning.slug, thursday, "10:00", "13:00")

        assert leaves(response)
        assert day_shown(client, planning.slug, thursday) == "[]"


class TestHeld:
    # /planning/operations/register/held
    # /planning/ui/dialog-occurrence-menu/register-click/held
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_signing_up_again_changes_nothing_and_answers_as_a_success(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")
        before = registrations_stored(planning)

        response = sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")

        assert_done_in_menu(response, thursday, "[Bruno]")
        assert registrations_stored(planning) == before

    # /planning/operations/register/held
    # /planning/ui/dialog-occurrence-menu/register-click/held
    def test_a_registration_still_to_confirm_stays_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, _ = proposed_to_bruno(client, new_client)
        before = registrations_stored(planning)

        response = sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")

        assert_done_in_menu(response, thursday, "[Bruno ?]")
        assert registrations_stored(planning) == before

    # /planning/operations/register/held
    # /planning/ui/dialog-occurrence-menu/register-click/held
    @pytest.mark.parametrize("confirmed", [False, True])
    def test_a_manager_proposing_it_to_the_member_who_has_it_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], confirmed: bool
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        by = planning.bruno_client if confirmed else client
        planning.registered(by, planning.bruno, thursday, "10:00", "13:00")
        before = registrations_stored(planning)

        response = propose_bruno(client, planning, thursday)

        assert_done_in_menu(response, thursday, "[Bruno]" if confirmed else "[Bruno ?]")
        assert registrations_stored(planning) == before

    # /planning/operations/register/held
    # /planning/operations/register/no-occurrence
    # /planning/ui/dialog-occurrence-menu/register-click/no-occurrence
    @pytest.mark.parametrize("gone", ["slot deleted", "closure"])
    def test_signing_up_again_once_it_is_obsolete_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], gone: str
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")
        if gone == "closure":
            planning.add_closure(thursday, thursday)
        else:
            planning.delete_slot(planning.slots[0])
        before = registrations_stored(planning)

        response = sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")

        assert GENERIC in shown_text(response)
        assert registrations_stored(planning) == before

    # /planning/operations/register/held
    # /planning/operations/register/past
    # /planning/ui/dialog-occurrence-menu/register-click/past
    def test_signing_up_again_once_the_day_is_past_says_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")
        clock.move_to(after(thursday, 10))

        response = sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")

        assert_only_past_in_menu(response, thursday)

    # /planning/operations/register/held
    # /planning/operations/register/self
    def test_a_member_whose_registration_was_cancelled_signs_up_again(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.bruno_client, planning.bruno, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.bruno_client, registration)

        response = sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")

        assert_done_in_menu(response, thursday, "[Bruno]")


def propose_bruno(as_client: Any, planning: Planning, day: str) -> Any:
    """Clicks Bruno's name in the menu of the occurrence of `day` from 10:00 to 13:00."""
    return propose(as_client, planning.slug, planning.bruno["id"], day, "10:00", "13:00")


class TestPropose:
    # /planning/ui/dialog-occurrence-menu/register-click
    # /planning/operations/register/proposed
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_a_member_proposed_the_occurrence_gets_proposed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = propose_bruno(client, planning, thursday)
        text = shown_text(response)

        assert GENERIC not in text
        assert day_in(schedule_entries(patched(response)), thursday) == "[Bruno ?]"
        assert day_shown(planning.bruno_client, planning.slug, thursday) == "[Bruno ?]"

    # /planning/ui/dialog-occurrence-menu/register-click
    # /planning/operations/register/self
    def test_a_manager_registering_themself_by_their_own_name_gets_confirmed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        alice = planning.alice["id"]
        response = propose(client, planning.slug, alice, thursday, "10:00", "13:00")

        assert day_in(schedule_entries(patched(response)), thursday) == "[Alice]"
        assert day_shown(planning.bruno_client, planning.slug, thursday) == "[Alice]"

    # /planning/operations/register/other
    # /planning/ui/general/other
    def test_only_a_manager_proposes(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = propose(
            planning.bruno_client, planning.slug, planning.chloe["id"], thursday, "10:00", "13:00"
        )

        assert GENERIC in shown_text(response)
        assert day_shown(client, planning.slug, thursday) == "[]"

    # /planning/ui/dialog-occurrence-menu/register-click
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_shows_the_weeks_shown(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, _ = thursday_planning(client, new_client)
        late_thursday = day_of_week("thursday", 7)
        weeks = {"from": day_of_week("monday", -1), "to": day_of_week("sunday", 8)}

        response = propose(
            client, planning.slug, planning.bruno["id"], late_thursday, "10:00", "13:00", weeks
        )

        entries = schedule_entries(patched(response))
        assert len(headings_of(entries)) == 10
        assert day_in(entries, late_thursday) == "[Bruno ?]"

    # /planning/ui/dialog-occurrence-menu/register-click/taken
    # /planning/ui/page-schedule/new-day
    # /planning/operations/register/taken
    def test_a_taken_occurrence_says_someone_took_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        response = propose_bruno(client, planning, thursday)
        text = shown_text(response)

        assert TAKEN in text
        assert GENERIC not in text
        assert day_shown(client, planning.slug, thursday) == "[Chloé]"
        assert day_in(schedule_entries(patched(response)), thursday) == "[Chloé]"
        assert not any("hidePopover" in script for script in scripts_of(response))

    # /planning/operations/register/taken
    # /planning/operations/register/proposed
    def test_an_occurrence_whose_registration_was_cancelled_takes_a_new_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)

        response = propose_bruno(client, planning, thursday)

        assert day_in(schedule_entries(patched(response)), thursday) == "[Bruno ?]"

    # /planning/operations/register/past
    # /planning/ui/dialog-occurrence-menu/register-click/past
    # /planning/ui/dialog-occurrence-menu/show/past
    # /planning/ui/page-schedule/new-day
    def test_an_occurrence_before_today_says_the_day_is_past(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, _ = thursday_planning(client, new_client)
        past = day_of_week("thursday", -1)

        response = propose_bruno(client, planning, past)
        text = shown_text(response)

        assert PAST in text
        assert GENERIC not in text
        assert day_shown(client, planning.slug, past) == "[]"
        assert_only_past_in_menu(response, past)
        assert not opens_menu(patched(response), past)

    # /planning/operations/register/no-occurrence
    # /planning/ui/dialog-occurrence-menu/register-click/no-occurrence
    def test_a_closure_date_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.add_closure(thursday, thursday, "Fête")

        text = shown_text(propose_bruno(client, planning, thursday))

        assert GENERIC in text
        assert "Bruno" not in str(schedule_shown(client, planning.slug))

    # /planning/operations/register/not-member
    # /planning/ui/general/not-member
    @pytest.mark.parametrize("who", ["non-member", "unknown", "invalid"])
    def test_a_user_who_is_not_a_member_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], who: str
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        zoe = sign_up(new_client(), "Zoé", unique_email("Zoe"))
        user_id = {"non-member": zoe["id"], "unknown": UNKNOWN_ID, "invalid": "not-an-id"}[who]

        text = shown_text(propose(client, planning.slug, user_id, thursday, "10:00", "13:00"))

        assert GENERIC in text
        assert day_shown(client, planning.slug, thursday) == "[]"

    # /common/api-server/general/malformed
    @pytest.mark.parametrize("missing", ["user_id", "date", "start", "end", "from"])
    def test_a_missing_field_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], missing: str
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        body = {
            "user_id": planning.bruno["id"],
            "date": thursday,
            "start": "10:00",
            "end": "13:00",
            **opened_weeks(),
        }
        del body[missing]

        text = shown_text(client.post(f"/association/{planning.slug}/propose", json=body))

        assert GENERIC in text
        assert day_shown(client, planning.slug, thursday) == "[]"

    # /planning/operations/register/member
    def test_a_non_member_registers_no_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = propose(
            other_user(new_client), planning.slug, planning.bruno["id"], thursday, "10:00", "13:00"
        )

        # Raw: no part of the schedule leaks, in an attribute either.
        assert "Week" not in response.text
        assert day_shown(client, planning.slug, thursday) == "[]"

    # /planning/operations/register/signed-out
    # /common/ui/general/signed-out
    def test_signed_out_leads_to_sign_in_and_registers_no_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        response = propose(
            new_client(), planning.slug, planning.bruno["id"], thursday, "10:00", "13:00"
        )

        assert leaves(response)
        assert day_shown(client, planning.slug, thursday) == "[]"


class TestConfirm:
    # /planning/ui/dialog-occurrence-menu/confirm-click
    # /planning/operations/change-registration/confirm
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_the_registered_user_confirms_a_proposed_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        response = confirm_registration(planning.bruno_client, planning.slug, registration["id"])
        text = shown_text(response)

        assert GENERIC not in text
        assert day_in(schedule_entries(patched(response)), thursday) == "[Bruno]"
        assert day_shown(client, planning.slug, thursday) == "[Bruno]"

    # /planning/ui/dialog-occurrence-menu/confirm-click
    # /planning/operations/change-registration/confirm
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_a_manager_confirms_another_members_proposed_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        response = confirm_registration(client, planning.slug, registration["id"])

        assert day_in(schedule_entries(patched(response)), thursday) == "[Bruno]"

    # /planning/operations/change-registration/forbidden
    # /planning/ui/dialog-occurrence-menu/confirm-click/forbidden
    def test_nobody_else_confirms(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        text = shown_text(
            confirm_registration(planning.chloe_client, planning.slug, registration["id"])
        )

        assert GENERIC in text
        assert day_shown(client, planning.slug, thursday) == "[Bruno ?]"

    # /planning/operations/change-registration/already
    # /planning/ui/dialog-occurrence-menu/confirm-click/already
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_a_registration_already_confirmed_answers_as_a_success(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)
        confirm_registration(planning.bruno_client, planning.slug, registration["id"])
        before = registrations_stored(planning)

        response = confirm_registration(planning.bruno_client, planning.slug, registration["id"])

        assert_done_in_menu(response, thursday, "[Bruno]")
        assert registrations_stored(planning) == before

    # /planning/operations/change-registration/already
    # /planning/ui/dialog-occurrence-menu/confirm-click/already
    def test_so_does_one_already_confirmed_that_has_become_obsolete(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)
        confirm_registration(planning.bruno_client, planning.slug, registration["id"])
        planning.delete_slot(planning.slots[0])
        before = registrations_stored(planning)

        response = confirm_registration(planning.bruno_client, planning.slug, registration["id"])

        assert_done_in_menu(response, thursday, "[Bruno obsolete]")
        assert registrations_stored(planning) == before

    # /planning/operations/change-registration/other
    # /planning/ui/general/other
    def test_a_cancelled_registration_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)
        planning.cancel(planning.bruno_client, registration)

        text = shown_text(
            confirm_registration(planning.bruno_client, planning.slug, registration["id"])
        )

        assert GENERIC in text
        assert day_shown(client, planning.slug, thursday) == "[~~Bruno~~]"

    # /planning/operations/change-registration/other
    # /planning/ui/general/other
    # /planning/ui/component-weeks/obsolete
    def test_an_obsolete_registration_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)
        planning.delete_slot(planning.slots[0])

        for as_client in (planning.bruno_client, client):
            text = shown_text(confirm_registration(as_client, planning.slug, registration["id"]))
            assert GENERIC in text
        assert day_shown(client, planning.slug, thursday) == "[Bruno ? obsolete]"

    # /planning/operations/change-registration/unknown
    # /planning/ui/general/unknown
    @pytest.mark.parametrize("registration_id", [UNKNOWN_ID, "not-an-id"])
    def test_an_unknown_registration_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], registration_id: str
    ) -> None:
        planning, _ = thursday_planning(client, new_client)

        text = shown_text(confirm_registration(client, planning.slug, registration_id))

        assert GENERIC in text

    # /planning/operations/change-registration/unknown
    # /planning/ui/general/unknown
    def test_a_registration_of_another_association_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)
        other = create_association(client, "Repair Café Belleville")

        text = shown_text(confirm_registration(client, other["slug"], registration["id"]))

        assert GENERIC in text
        assert day_shown(client, planning.slug, thursday) == "[Bruno ?]"

    # /planning/operations/change-registration/signed-out
    # /common/ui/general/signed-out
    def test_signed_out_leads_to_sign_in_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        response = confirm_registration(new_client(), planning.slug, registration["id"])

        assert leaves(response)
        assert day_shown(client, planning.slug, thursday) == "[Bruno ?]"

    # /planning/operations/change-registration/member
    def test_a_non_member_changes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        confirm_registration(other_user(new_client), planning.slug, registration["id"])

        assert day_shown(client, planning.slug, thursday) == "[Bruno ?]"


class TestChangeAPastRegistration:
    """Registrations of next week's Thursday, changed once that day is past or is today."""

    @staticmethod
    def on(day: str, hour: int, minute: int = 0) -> datetime:
        """`hour`:`minute` on `day`, in Paris."""
        return datetime.fromisoformat(f"{day}T{hour:02}:{minute:02}").replace(
            tzinfo=ZoneInfo("Europe/Paris")
        )

    @staticmethod
    def the_day_after(day: str) -> str:
        return date.fromordinal(date.fromisoformat(day).toordinal() + 1).isoformat()

    # /planning/operations/change-registration/past
    # /core/model/association/today
    # /planning/ui/dialog-occurrence-menu/confirm-click/past
    # /planning/ui/dialog-occurrence-menu/show/past
    # /planning/ui/page-schedule/new-day
    def test_a_past_proposed_registration_cannot_be_confirmed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        # 00:30 in Paris, still the Thursday in UTC.
        clock.move_to(self.on(self.the_day_after(thursday), 0, 30))
        response = confirm_registration(planning.bruno_client, planning.slug, registration["id"])
        text = shown_text(response)

        assert PAST in text
        assert GENERIC not in text
        assert day_shown(client, planning.slug, thursday) == "[Bruno ?]"
        assert_only_past_in_menu(response, thursday)

    # /planning/operations/change-registration/past
    # /planning/ui/dialog-cancel-the-registration/confirm-click/past
    # /planning/ui/dialog-occurrence-menu/refused
    # /planning/ui/dialog-occurrence-menu/show/past
    # /planning/ui/page-schedule/new-day
    @pytest.mark.parametrize("by_manager", [False, True])
    def test_a_past_registration_cannot_be_cancelled(
        self, client: Any, new_client: Callable[[], Any], by_manager: bool
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.bruno_client, planning.bruno, thursday, "10:00", "13:00"
        )
        as_client = client if by_manager else planning.bruno_client

        clock.move_to(self.on(self.the_day_after(thursday), 10))
        response = cancel_registration(as_client, planning.slug, registration["id"])
        text = shown_text(response)

        assert PAST in text
        assert GENERIC not in text
        assert day_shown(client, planning.slug, thursday) == "[Bruno]"
        assert_only_past_in_menu(response, thursday)

    # /planning/operations/change-registration/past
    # /planning/operations/change-registration/confirm
    # /planning/operations/change-registration/cancel
    def test_a_registration_of_today_can_still_be_changed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        clock.move_to(self.on(thursday, 22))
        confirmed = shown_text(
            confirm_registration(planning.bruno_client, planning.slug, registration["id"])
        )
        cancelled = shown_text(
            cancel_registration(planning.bruno_client, planning.slug, registration["id"])
        )

        assert GENERIC not in confirmed
        assert GENERIC not in cancelled
        assert day_shown(client, planning.slug, thursday) == "[~~Bruno~~]"


class TestCancelRegistration:
    # /planning/ui/dialog-cancel-the-registration/confirm-click
    # /planning/operations/change-registration/cancel
    # /planning/ui/component-weeks/occurrence
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_the_registered_user_cancels(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.bruno_client, planning.bruno, thursday, "10:00", "13:00"
        )

        response = cancel_registration(planning.bruno_client, planning.slug, registration["id"])
        text = shown_text(response)

        assert GENERIC not in text
        assert day_in(schedule_entries(patched(response)), thursday) == "[~~Bruno~~]"
        assert day_shown(client, planning.slug, thursday) == "[~~Bruno~~]"

    # /planning/operations/change-registration/cancel
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_the_registered_user_cancels_a_proposed_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        response = cancel_registration(planning.bruno_client, planning.slug, registration["id"])

        assert day_in(schedule_entries(patched(response)), thursday) == "[~~Bruno~~]"

    # /planning/operations/change-registration/cancel
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_a_manager_cancels_another_members_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.bruno_client, planning.bruno, thursday, "10:00", "13:00"
        )

        response = cancel_registration(client, planning.slug, registration["id"])

        assert day_in(schedule_entries(patched(response)), thursday) == "[~~Bruno~~]"

    # /planning/operations/change-registration/cancel
    # /planning/model/registration/obsolete
    def test_an_obsolete_registration_can_be_cancelled(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, _, registration = proposed_to_bruno(client, new_client)
        planning.delete_slot(planning.slots[0])

        response = cancel_registration(planning.bruno_client, planning.slug, registration["id"])
        text = shown_text(response)

        assert GENERIC not in text
        assert "Bruno" not in str(schedule_entries(patched(response)))
        assert "Bruno" not in str(schedule_shown(client, planning.slug))

    # /planning/operations/change-registration/forbidden
    # /planning/ui/dialog-cancel-the-registration/confirm-click/forbidden
    def test_another_volunteer_cannot_cancel(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.bruno_client, planning.bruno, thursday, "10:00", "13:00"
        )

        text = shown_text(
            cancel_registration(planning.chloe_client, planning.slug, registration["id"])
        )

        assert GENERIC in text
        assert day_shown(client, planning.slug, thursday) == "[Bruno]"

    # /planning/operations/change-registration/already
    # /planning/ui/dialog-cancel-the-registration/confirm-click/already
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_a_registration_already_cancelled_answers_as_a_success(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)
        planning.cancel(client, registration)
        before = registrations_stored(planning)

        response = cancel_registration(client, planning.slug, registration["id"])

        assert_done_from_a_confirmation(response, thursday, "[~~Bruno~~]")
        assert registrations_stored(planning) == before

    # /planning/operations/change-registration/forbidden
    # /planning/operations/change-registration/already
    # /planning/ui/dialog-cancel-the-registration/confirm-click/forbidden
    def test_another_volunteer_is_refused_one_already_cancelled_too(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, _, registration = proposed_to_bruno(client, new_client)
        planning.cancel(client, registration)
        before = registrations_stored(planning)

        response = cancel_registration(planning.chloe_client, planning.slug, registration["id"])

        assert GENERIC in shown_text(response)
        assert registrations_stored(planning) == before

    # /planning/operations/change-registration/past
    # /planning/operations/change-registration/already
    # /planning/ui/dialog-cancel-the-registration/confirm-click/past
    def test_one_already_cancelled_of_a_past_day_says_the_day_is_past(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)
        planning.cancel(client, registration)
        clock.move_to(after(thursday, 10))

        response = cancel_registration(client, planning.slug, registration["id"])

        assert_only_past_in_menu(response, thursday)

    # /planning/operations/change-registration/unknown
    # /planning/ui/general/unknown
    @pytest.mark.parametrize("registration_id", [UNKNOWN_ID, "not-an-id"])
    def test_an_unknown_registration_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], registration_id: str
    ) -> None:
        planning, _ = thursday_planning(client, new_client)

        text = shown_text(cancel_registration(client, planning.slug, registration_id))

        assert GENERIC in text

    # /planning/operations/change-registration/unknown
    # /planning/ui/general/unknown
    def test_a_registration_of_another_association_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)
        other = create_association(client, "Repair Café Belleville")

        text = shown_text(cancel_registration(client, other["slug"], registration["id"]))

        assert GENERIC in text
        assert day_shown(client, planning.slug, thursday) == "[Bruno ?]"

    # /planning/operations/change-registration/signed-out
    # /common/ui/general/signed-out
    def test_signed_out_leads_to_sign_in_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        response = cancel_registration(new_client(), planning.slug, registration["id"])

        assert leaves(response)
        assert day_shown(client, planning.slug, thursday) == "[Bruno ?]"

    # /planning/operations/change-registration/member
    def test_a_non_member_changes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        cancel_registration(other_user(new_client), planning.slug, registration["id"])

        assert day_shown(client, planning.slug, thursday) == "[Bruno ?]"


def give(
    as_client: Any,
    planning: Planning,
    registration: dict[str, Any],
    member: dict[str, Any],
    day: str,
    weeks: dict[str, str] | None = None,
) -> Any:
    """Confirms "Yes, give it" in the menu of the occurrence of `day` from 10:00 to 13:00, to
    `member` instead of the registration's member."""
    response = propose(
        as_client, planning.slug, member["id"], day, "10:00", "13:00", weeks, registration["id"]
    )
    assert response.status_code == 200, response.text
    return response


def take_over(
    as_client: Any,
    planning: Planning,
    registration: dict[str, Any],
    member: dict[str, Any],
    day: str,
    weeks: dict[str, str] | None = None,
) -> Any:
    """`member`, signed in on `as_client`, confirms "Yes, take it" in the menu of the occurrence
    of `day` from 10:00 to 13:00, replacing its registration."""
    response = propose(
        as_client,
        planning.slug,
        member["id"],
        day,
        "10:00",
        "13:00",
        weeks,
        registration["id"],
        take_over=True,
    )
    assert response.status_code == 200, response.text
    return response


TAKE_OVER = "Take over this slot…"
TAKE_OVER_ERROR = "take-over-error"


class TestTakeOver:
    # /planning/ui/dialog-occurrence-menu/take-over
    # /planning/ui/dialog-occurrence-menu/replace-dialog
    # /planning/ui/dialog-replace-the-registration/question
    # /planning/ui/dialog-replace-the-registration/confirm
    # /planning/ui/dialog-replace-the-registration/keep
    def test_a_volunteer_is_offered_to_take_over_another_members_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        text = menu_text(planning.bruno_client, planning.slug, thursday)

        assert TAKE_OVER in text
        patch = menu_patch(planning.bruno_client, planning.slug, thursday)
        asking = dialog_named(patch, "Take this slot from Chloé?").text
        assert "Yes, take it" in asking
        assert "Keep it" in asking
        assert "Sign up" not in text
        assert "Cancel registration…" not in text

    # /planning/ui/dialog-occurrence-menu/take-over
    def test_not_on_another_members_obsolete_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, _ = proposed_to_bruno(client, new_client)
        planning.delete_slot(planning.slots[0])

        text = menu_text(planning.chloe_client, planning.slug, thursday)

        assert f"{day_label(thursday)} · 10–13" in text
        assert TAKE_OVER not in text

    # /planning/ui/dialog-occurrence-menu/take-over
    def test_not_on_the_volunteers_own_registration(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")

        text = menu_text(planning.bruno_client, planning.slug, thursday)

        assert "Cancel registration…" in text
        assert TAKE_OVER not in text

    # /planning/ui/dialog-occurrence-menu/take-over
    def test_not_on_a_free_or_cancelled_occurrence(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        later = day_of_week("thursday", 2)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, later, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)

        free = menu_text(planning.bruno_client, planning.slug, thursday)
        cancelled = menu_text(planning.bruno_client, planning.slug, later)

        assert "Sign up" in free
        assert TAKE_OVER not in free
        assert "Sign up" in cancelled
        assert TAKE_OVER not in cancelled

    # /planning/ui/dialog-occurrence-menu/take-over
    def test_not_to_a_manager(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        text = menu_text(client, planning.slug, thursday)

        assert "Cancel registration…" in text
        assert TAKE_OVER not in text

    # /planning/ui/dialog-replace-the-registration/confirm-click
    # /planning/operations/register/other
    # /planning/operations/register/self
    def test_yes_take_it_registers_the_volunteer_confirmed_in_place_of_the_holder(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )

        response = take_over(
            planning.bruno_client, planning, registration, planning.bruno, thursday
        )
        text = shown_text(response)

        assert GENERIC not in text
        assert TAKEN not in text
        assert day_in(schedule_entries(patched(response)), thursday) == "[Bruno]"
        assert day_shown(planning.chloe_client, planning.slug, thursday) == "[Bruno]"
        assert day_shown(client, planning.slug, thursday) == "[Bruno]"

    # /planning/operations/register/self
    def test_a_proposed_registration_is_taken_over_too(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        response = take_over(
            planning.chloe_client, planning, registration, planning.chloe, thursday
        )

        assert day_in(schedule_entries(patched(response)), thursday) == "[Chloé]"
        assert day_shown(planning.bruno_client, planning.slug, thursday) == "[Chloé]"

    # /planning/operations/register/self
    def test_only_the_registration_taken_over_is_cancelled(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        with_period(planning)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        later = day_of_week("thursday", 2)
        planning.registered(planning.chloe_client, planning.chloe, later, "10:00", "13:00")

        take_over(planning.bruno_client, planning, registration, planning.bruno, thursday)

        assert day_shown(client, planning.slug, later) == "[Chloé]"
        assert texts_offered(client, planning.slug, day_of_week("thursday", 3)) == [
            "Alice (0)",
            "Bruno (1)",
            "Chloé (1)",
        ]

    # /planning/operations/register/other
    # /planning/ui/general/other
    def test_a_volunteer_still_cannot_give_a_slot_to_another_member(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )

        response = give(planning.bruno_client, planning, registration, planning.alice, thursday)

        assert GENERIC in shown_text(response)
        assert day_shown(client, planning.slug, thursday) == "[Chloé]"

    # /planning/operations/register/held
    # /planning/ui/dialog-replace-the-registration/confirm-click/held
    def test_a_volunteer_taking_over_their_own_registration_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.bruno_client, planning.bruno, thursday, "10:00", "13:00"
        )
        before = registrations_stored(planning)

        response = take_over(
            planning.bruno_client, planning, registration, planning.bruno, thursday
        )

        assert_done_from_a_confirmation(response, thursday, "[Bruno]")
        assert registrations_stored(planning) == before

    # /planning/operations/register/taken
    # /planning/ui/dialog-replace-the-registration/confirm-click/taken
    # /planning/ui/dialog-occurrence-menu/refused
    # /planning/ui/page-schedule/new-day
    def test_a_slot_taken_meanwhile_says_so_in_the_menu(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        response = take_over(
            planning.bruno_client, planning, registration, planning.bruno, thursday
        )

        assert GENERIC not in shown_text(response)
        assert_taken_in_menu(response, thursday, "[Chloé]")
        assert day_shown(client, planning.slug, thursday) == "[Chloé]"

    # /planning/operations/register/no-occurrence
    # /planning/ui/dialog-replace-the-registration/confirm-click/no-occurrence
    def test_a_slot_deleted_meanwhile_shows_the_generic_error_in_the_confirmation(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.delete_slot(planning.slots[0])

        response = take_over(
            planning.bruno_client, planning, registration, planning.bruno, thursday
        )

        assert_in_element(response, TAKE_OVER_ERROR, GENERIC)
        assert not any("hidePopover" in script for script in scripts_of(response))

    # /planning/operations/register/past
    # /planning/ui/dialog-replace-the-registration/confirm-click/past
    # /planning/ui/dialog-occurrence-menu/refused
    # /planning/ui/dialog-occurrence-menu/show/past
    # /planning/ui/page-schedule/new-day
    def test_a_registration_of_a_past_day_is_not_taken_over(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )

        day_after = TestChangeAPastRegistration.the_day_after(thursday)
        clock.move_to(TestChangeAPastRegistration.on(day_after, 10))
        response = take_over(
            planning.bruno_client, planning, registration, planning.bruno, thursday
        )

        assert GENERIC not in shown_text(response)
        assert_only_past_in_menu(response, thursday)
        assert day_shown(client, planning.slug, thursday) == "[Chloé]"


class TestHeldSinceAConfirmationOpened:
    # /planning/operations/register/held
    # /planning/ui/dialog-replace-the-registration/confirm-click/held
    # /planning/ui/page-schedule/again
    # /planning/ui/page-schedule/again/schedule
    def test_a_manager_giving_the_slot_to_the_member_now_holding_it_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)
        planning.registered(planning.bruno_client, planning.bruno, thursday, "10:00", "13:00")
        before = registrations_stored(planning)

        response = give(client, planning, registration, planning.bruno, thursday)

        assert_done_from_a_confirmation(response, thursday, "[Bruno]")
        assert registrations_stored(planning) == before

    # /planning/operations/register/held
    # /planning/ui/dialog-replace-the-registration/confirm-click/held
    def test_a_volunteer_taking_over_the_slot_they_now_hold_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)
        planning.registered(client, planning.bruno, thursday, "10:00", "13:00")
        before = registrations_stored(planning)

        response = take_over(
            planning.bruno_client, planning, registration, planning.bruno, thursday
        )

        assert_done_from_a_confirmation(response, thursday, "[Bruno ?]")
        assert registrations_stored(planning) == before


class TestTakenByAnotherMember:
    # /planning/operations/register/taken
    # /planning/ui/dialog-replace-the-registration/confirm-click/taken
    # /planning/ui/dialog-occurrence-menu/refused
    # /planning/ui/page-schedule/new-day
    def test_a_manager_giving_a_slot_another_member_took_since_is_told_in_the_menu(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        """Alice asked "Give this slot to Bruno instead of Chloé?"; Chloé cancelled and Alice
        signed up since."""
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)
        planning.registered(client, planning.alice, thursday, "10:00", "13:00")

        response = give(client, planning, registration, planning.bruno, thursday)

        assert_taken_in_menu(response, thursday, "[Alice]")
        assert day_shown(client, planning.slug, thursday) == "[Alice]"

    # /planning/operations/register/taken
    # /planning/ui/dialog-replace-the-registration/confirm-click/taken
    # /planning/ui/dialog-occurrence-menu/refused
    # /planning/ui/page-schedule/new-day
    def test_a_volunteer_taking_over_a_slot_another_member_took_since_is_told_in_the_menu(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        """Bruno asked "Take this slot from Chloé?"; Chloé cancelled and Alice signed up
        since."""
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)
        planning.registered(client, planning.alice, thursday, "10:00", "13:00")

        response = take_over(
            planning.bruno_client, planning, registration, planning.bruno, thursday
        )

        assert_taken_in_menu(response, thursday, "[Alice]")
        assert day_shown(client, planning.slug, thursday) == "[Alice]"


class TestMove:
    # /planning/ui/dialog-replace-the-registration/confirm-click
    # /planning/operations/register/proposed
    def test_a_manager_gives_a_confirmed_registration_to_another_member(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )

        response = give(client, planning, registration, planning.bruno, thursday)
        text = shown_text(response)

        assert GENERIC not in text
        assert TAKEN not in text
        assert day_in(schedule_entries(patched(response)), thursday) == "[Bruno ?]"
        assert day_shown(planning.chloe_client, planning.slug, thursday) == "[Bruno ?]"

    # /planning/operations/register/proposed
    def test_a_proposed_registration_is_given_too(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        response = give(client, planning, registration, planning.chloe, thursday)

        assert day_in(schedule_entries(patched(response)), thursday) == "[Chloé ?]"

    # /planning/operations/register/self
    def test_a_manager_gives_it_to_themself_confirmed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)

        response = give(client, planning, registration, planning.alice, thursday)

        assert day_in(schedule_entries(patched(response)), thursday) == "[Alice]"

    # /planning/operations/register/proposed
    # /planning/ui/dialog-occurrence-menu/name
    def test_the_given_registration_is_cancelled_and_the_others_stay(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        with_period(planning)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        later = day_of_week("thursday", 2)
        planning.registered(planning.chloe_client, planning.chloe, later, "10:00", "13:00")

        give(client, planning, registration, planning.bruno, thursday)

        assert day_shown(client, planning.slug, later) == "[Chloé]"
        assert texts_offered(client, planning.slug, day_of_week("thursday", 3)) == [
            "Alice (0)",
            "Bruno (1)",
            "Chloé (1)",
        ]

    # /planning/operations/register/past
    # /planning/ui/dialog-replace-the-registration/confirm-click/past
    # /planning/ui/dialog-occurrence-menu/refused
    # /planning/ui/dialog-occurrence-menu/show/past
    # /planning/ui/page-schedule/new-day
    def test_a_registration_of_a_past_day_is_not_replaced(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )

        day_after = TestChangeAPastRegistration.the_day_after(thursday)
        clock.move_to(TestChangeAPastRegistration.on(day_after, 10))
        response = give(client, planning, registration, planning.bruno, thursday)
        text = shown_text(response)

        assert PAST in text
        assert GENERIC not in text
        assert_only_past_in_menu(response, thursday)
        assert day_shown(client, planning.slug, thursday) == "[Chloé]"

    # /planning/operations/register/taken
    # /planning/ui/page-schedule/new-day
    def test_a_registration_taken_since_is_not_replaced(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)
        planning.cancel(client, registration)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        response = give(client, planning, registration, planning.alice, thursday)
        text = shown_text(response)

        assert TAKEN in text
        assert GENERIC not in text
        assert day_shown(client, planning.slug, thursday) == "[Chloé]"
        assert day_in(schedule_entries(patched(response)), thursday) == "[Chloé]"
        assert not any("hidePopover" in script for script in scripts_of(response))

    # /planning/operations/register/held
    # /planning/ui/dialog-replace-the-registration/confirm-click/held
    def test_a_registration_given_to_its_own_member_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )

        before = registrations_stored(planning)

        response = give(client, planning, registration, planning.chloe, thursday)

        assert_done_from_a_confirmation(response, thursday, "[Chloé]")
        assert registrations_stored(planning) == before

    # /planning/operations/register/taken
    def test_replacing_another_occurrences_registration_does_not_free_this_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        later = day_of_week("thursday", 2)
        elsewhere = planning.registered(
            planning.bruno_client, planning.bruno, later, "10:00", "13:00"
        )
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")

        response = give(client, planning, elsewhere, planning.alice, thursday)
        text = shown_text(response)

        assert TAKEN in text
        assert day_shown(client, planning.slug, thursday) == "[Chloé]"
        assert day_shown(client, planning.slug, later) == "[Bruno]"

    # /planning/operations/register/proposed
    def test_a_free_occurrence_with_a_replacing_of_another_keeps_that_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        later = day_of_week("thursday", 2)
        elsewhere = planning.registered(
            planning.bruno_client, planning.bruno, later, "10:00", "13:00"
        )

        response = give(client, planning, elsewhere, planning.chloe, thursday)
        text = shown_text(response)

        assert GENERIC not in text
        assert day_in(schedule_entries(patched(response)), thursday) == "[Chloé ?]"
        assert day_shown(client, planning.slug, later) == "[Bruno]"

    # /planning/operations/register/proposed
    def test_a_free_occurrence_with_an_unknown_replacing_is_registered(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)

        unknown = {"id": "6f1c2a3e-9b84-4d57-8a0e-3c5d7e9f1a2b"}
        response = give(client, planning, unknown, planning.chloe, thursday)
        text = shown_text(response)

        assert GENERIC not in text
        assert day_in(schedule_entries(patched(response)), thursday) == "[Chloé ?]"

    # /planning/operations/register/proposed
    def test_a_free_occurrence_with_a_cancelled_replacing_is_registered(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning, thursday, registration = proposed_to_bruno(client, new_client)
        planning.cancel(client, registration)

        response = give(client, planning, registration, planning.chloe, thursday)
        text = shown_text(response)

        assert GENERIC not in text
        assert day_in(schedule_entries(patched(response)), thursday) == "[Chloé ?]"
        assert day_shown(client, planning.slug, thursday) == "[Chloé ?]"


def then_on_taken(monkeypatch: pytest.MonkeyPatch, happens: Callable[[], None]) -> None:
    """Once Register is refused as taken, `happens` runs, before the menu loads again."""
    original = PlanningService.register

    async def register(self: Any, *args: Any, **kwargs: Any) -> Any:
        try:
            return await original(self, *args, **kwargs)
        except TakenException:
            happens()
            raise

    monkeypatch.setattr(PlanningService, "register", register)


def day_passes(day: str) -> Callable[[], None]:
    """The clock moves to 00:30 in Paris on the day after `day`."""
    return lambda: clock.move_to(after(day, 0, 30))


def load_fails(monkeypatch: pytest.MonkeyPatch) -> Callable[[], None]:
    """From then on, reading the schedule of a single day is refused, as the load of the menu
    does."""

    def happens() -> None:
        original = PlanningService.schedule

        async def schedule(self: Any, user: Any, association_id: Any, dates: Any) -> Any:
            if dates is not None and dates[0] == dates[1]:
                raise NotFoundException()
            return await original(self, user, association_id, dates)

        monkeypatch.setattr(PlanningService, "schedule", schedule)

    return happens


def assert_only_the_load_message(response: Any, day: str, message: str, gone: str) -> None:
    """The menu shows its title and `message`, not "Someone took this slot in the meantime.";
    the element `gone` is not patched again, no confirmation opens again, and the menu stays
    open."""
    text = shown_text(response)
    assert f"{day_label(day)} · 10–13" in text
    assert message in text
    assert (GENERIC if message == PAST else PAST) not in text
    assert TAKEN not in response.text, response.text
    assert "Propose to:" not in text
    assert "Take over this slot…" not in text
    ids = [e.get("id") for patch in patches(response) for e in patch.root.elements(hidden=True)]
    assert "occurrence-menu-body" in ids, response.text
    assert gone not in ids, response.text
    assert not any("showModal" in script for script in scripts_of(response))
    assert not any("hidePopover" in script for script in scripts_of(response))


class TestTakenThenPastOrFailed:
    @staticmethod
    def happening(monkeypatch: pytest.MonkeyPatch, day: str, outcome: str) -> Callable[[], None]:
        return day_passes(day) if outcome == "past" else load_fails(monkeypatch)

    @staticmethod
    def message(outcome: str) -> str:
        return PAST if outcome == "past" else GENERIC

    # /planning/ui/dialog-occurrence-menu/show/past
    # /planning/ui/dialog-occurrence-menu/show/no-occurrence
    @pytest.mark.parametrize("outcome", ["past", "failed"])
    def test_a_sign_up_shows_only_the_message_of_the_load(
        self,
        client: Any,
        new_client: Callable[[], Any],
        monkeypatch: pytest.MonkeyPatch,
        outcome: str,
    ) -> None:
        planning, thursday = thursday_planning(client, new_client)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")
        then_on_taken(monkeypatch, self.happening(monkeypatch, thursday, outcome))

        response = sign_up_for(planning.bruno_client, planning.slug, thursday, "10:00", "13:00")

        assert response.status_code == 200, response.text
        assert_only_the_load_message(response, thursday, self.message(outcome), "take-over")

    # /planning/ui/dialog-occurrence-menu/show/past
    # /planning/ui/dialog-occurrence-menu/show/no-occurrence
    @pytest.mark.parametrize("outcome", ["past", "failed"])
    def test_yes_give_it_closes_its_confirmation_on_the_message_of_the_load(
        self,
        client: Any,
        new_client: Callable[[], Any],
        monkeypatch: pytest.MonkeyPatch,
        outcome: str,
    ) -> None:
        """Alice asked "Give this slot to Bruno instead of Chloé?"; Chloé cancelled and signed
        up again since, so the slot is still Chloé's."""
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")
        then_on_taken(monkeypatch, self.happening(monkeypatch, thursday, outcome))

        response = give(client, planning, registration, planning.bruno, thursday)

        assert_only_the_load_message(
            response, thursday, self.message(outcome), f"move-{planning.bruno['id']}"
        )

    # /planning/ui/dialog-occurrence-menu/show/past
    # /planning/ui/dialog-occurrence-menu/show/no-occurrence
    @pytest.mark.parametrize("outcome", ["past", "failed"])
    def test_yes_take_it_closes_its_confirmation_on_the_message_of_the_load(
        self,
        client: Any,
        new_client: Callable[[], Any],
        monkeypatch: pytest.MonkeyPatch,
        outcome: str,
    ) -> None:
        """Bruno asked "Take this slot from Chloé?"; Chloé cancelled and signed up again
        since, so the slot is still Chloé's."""
        planning, thursday = thursday_planning(client, new_client)
        registration = planning.registered(
            planning.chloe_client, planning.chloe, thursday, "10:00", "13:00"
        )
        planning.cancel(planning.chloe_client, registration)
        planning.registered(planning.chloe_client, planning.chloe, thursday, "10:00", "13:00")
        then_on_taken(monkeypatch, self.happening(monkeypatch, thursday, outcome))

        response = take_over(
            planning.bruno_client, planning, registration, planning.bruno, thursday
        )

        assert_only_the_load_message(response, thursday, self.message(outcome), "take-over")
