import re
from collections.abc import Callable
from typing import Any

from tests.core.conftest import (
    add_member,
    change_display_name,
    create_association,
    set_local_name,
    shown_text,
    sign_up,
    unique_email,
    unique_slug,
)
from tests.core.test_association_screen import add_on_screen
from tests.core.test_member_names import (
    assert_distinct_names,
    joined,
    managed,
    names_shown,
    offers_display_name,
)
from tests.page import dialog_named, dialog_opened_by, field_limits, user_menu_button

GENERIC = "Something went wrong. Try again."
LILAS = "Jardin partagé des Lilas"
TAKEN = "Another member of {} already has this name."
DIALOG = "My name in Jardin partagé des Lilas"


def displayed(client: Any) -> str:
    """The display name that the header shows, as sent."""
    # Raw: the parser collapses the spaces inside a name, as a browser does; it is read as sent.
    found = re.search(r'class="user-button"[^>]*>(.*?) ▾</button>', client.get("/").text, re.S)
    assert found, "not signed in"
    return found.group(1).strip()


def with_bruno(client: Any) -> dict[str, Any]:
    """Alice manages an association where Bruno volunteers."""
    association = managed(client)
    add_member(client, association["slug"], "Bruno", unique_email("Bruno"))
    return association


class TestChanged:
    # /core/operations/change-display-name/changed
    # /core/ui/dialog-change-my-name/submit
    # /core/ui/dialog-change-my-name/submit/changed
    # /core/ui/component-header/name-done
    # /core/ui/component-header/notice
    def test_the_header_shows_the_new_name_and_says_so(self, client: Any) -> None:
        sign_up(client, "Alice")

        text = shown_text(change_display_name(client, "Alicia"))

        assert "You are now Alicia." in text
        assert GENERIC not in text
        assert displayed(client) == "Alicia"

    # /core/operations/change-display-name/changed
    # /core/ui/component-header/name-done
    def test_the_name_is_trimmed_and_said_as_stored(self, client: Any) -> None:
        sign_up(client, "Alice")

        text = shown_text(change_display_name(client, "  Alicia "))

        assert "You are now Alicia." in text
        assert displayed(client) == "Alicia"

    # /core/operations/change-display-name/changed
    def test_the_name_in_other_letters_is_a_change(self, client: Any) -> None:
        association = managed(client)

        shown_text(change_display_name(client, "ALICE"))

        assert displayed(client) == "ALICE"
        assert names_shown(client, association) == ["ALICE"]

    # /core/operations/change-display-name/changed
    def test_it_changes_the_name_in_each_association_where_it_was_the_display_name(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = with_bruno(client)
        other = create_association(client, "Repair Café", unique_slug())

        shown_text(change_display_name(client, "Alicia"))

        assert names_shown(client, association) == ["Alicia", "Bruno"]
        assert names_shown(client, other) == ["Alicia"]

    # /core/operations/change-display-name/changed
    def test_another_member_sees_it(self, client: Any, new_client: Callable[[], Any]) -> None:
        association = managed(client)
        bruno = new_client()
        email = unique_email("Bruno")
        sign_up(bruno, "Bruno", email)
        add_member(client, association["slug"], "Bruno", email)

        shown_text(change_display_name(client, "Alicia"))

        assert names_shown(bruno, association) == ["Alicia", "Bruno"]

    # /core/operations/change-display-name/changed
    def test_a_name_other_than_the_display_name_is_kept(self, client: Any) -> None:
        association = managed(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        shown_text(change_display_name(client, "Alina"))

        assert names_shown(client, association) == ["Alicia"]
        assert displayed(client) == "Alina"

    # /core/operations/change-display-name/changed
    # /core/ui/dialog-my-name-here/use-display-name
    def test_a_name_that_becomes_the_display_name_follows_its_changes(self, client: Any) -> None:
        first = managed(client)
        second = create_association(client, "Repair Café", unique_slug())
        shown_text(set_local_name(client, first["slug"], "Alicia"))
        shown_text(set_local_name(client, second["slug"], "ALICIA"))

        shown_text(change_display_name(client, "Alicia"))

        assert names_shown(client, first) == ["Alicia"]
        assert not offers_display_name(client, first, "Alicia")
        assert names_shown(client, second) == ["ALICIA"]
        assert offers_display_name(client, second, "Alicia")
        shown_text(change_display_name(client, "Alina"))
        assert names_shown(client, first) == ["Alina"]
        assert names_shown(client, second) == ["ALICIA"]
        assert offers_display_name(client, second, "Alina")

    # /core/operations/change-display-name/changed
    # /core/ui/dialog-my-name-here/use-display-name
    def test_a_name_given_a_number_that_makes_it_the_display_name_follows_its_changes(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        add_member(client, slug, "Dana", unique_email("Dana"))
        dana, email = new_client(), unique_email("Dana")
        sign_up(dana, "Dana-2", email)
        add_member(client, slug, "Dana", email)
        assert names_shown(client, association) == ["Alice", "Dana", "Dana-2"]
        assert not offers_display_name(dana, association, "Dana-2")

        shown_text(change_display_name(dana, "Daniel"))

        assert names_shown(client, association) == ["Alice", "Dana", "Daniel"]

    # /core/operations/change-display-name/changed
    # /core/model/core/distinct-names
    def test_a_name_another_member_has_is_allowed_where_the_user_has_another_name(
        self, client: Any
    ) -> None:
        association = with_bruno(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        text = shown_text(change_display_name(client, "Bruno"))

        assert "You are now Bruno." in text
        assert names_shown(client, association) == ["Alicia", "Bruno"]
        assert_distinct_names(client, association)

    # /core/operations/change-display-name/changed
    # /core/operations/change-display-name/taken
    def test_a_name_close_to_another_members_is_not_taken(self, client: Any) -> None:
        association = with_bruno(client)

        for name in ["Bruno-2", "bruno-12", "Bruno-007", "Brunoo", "Bruno-x", "Bruno 2"]:
            text = shown_text(change_display_name(client, name))

            assert "You are now" in text, name
            assert names_shown(client, association) == [name, "Bruno"], name

    # /core/operations/change-display-name/changed
    # /core/operations/change-display-name/taken
    def test_the_display_name_of_a_member_named_otherwise_is_not_taken(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(add_on_screen(client, slug, "Brunette", joined(new_client, "Bruno")))

        assert "You are now Bruno." in shown_text(change_display_name(client, "Bruno"))
        assert names_shown(client, association) == ["Bruno", "Brunette"]


class TestSame:
    # /core/operations/change-display-name/same
    # /core/ui/dialog-change-my-name/submit/same
    # /core/ui/component-header/name-done
    def test_the_display_name_letter_for_letter_changes_nothing_and_answers_as_a_success(
        self, client: Any
    ) -> None:
        association = with_bruno(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        text = shown_text(change_display_name(client, "Alice"))

        assert GENERIC not in text
        assert "You are now Alice." in text
        assert displayed(client) == "Alice"
        assert names_shown(client, association) == ["Alicia", "Bruno"]

    # /core/operations/change-display-name/same
    # /core/ui/dialog-change-my-name/submit/same
    def test_the_display_name_given_trimmed_changes_nothing(self, client: Any) -> None:
        association = managed(client)

        text = shown_text(change_display_name(client, " Alice "))

        assert "You are now Alice." in text
        assert displayed(client) == "Alice"
        assert names_shown(client, association) == ["Alice"]


class TestTaken:
    # /core/operations/change-display-name/taken
    # /core/ui/dialog-change-my-name/submit/taken
    # /core/ui/dialog-change-my-name/error
    def test_the_member_name_of_another_member_is_refused_and_changes_nothing(
        self, client: Any
    ) -> None:
        association = with_bruno(client)

        text = shown_text(change_display_name(client, "Bruno"))

        assert TAKEN.format(LILAS) in text
        assert "You are now" not in text
        assert displayed(client) == "Alice"
        assert names_shown(client, association) == ["Alice", "Bruno"]

    # /core/operations/change-display-name/taken
    # /core/model/name/same-name
    def test_it_ignores_case_and_the_ends(self, client: Any) -> None:
        with_bruno(client)

        text = shown_text(change_display_name(client, " BRUNO "))

        assert TAKEN.format(LILAS) in text
        assert displayed(client) == "Alice"

    # /core/operations/change-display-name/taken
    def test_the_member_name_of_another_member_who_has_a_local_name_is_refused(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(add_on_screen(client, slug, "Brunette", joined(new_client, "Bruno")))

        assert TAKEN.format(LILAS) in shown_text(change_display_name(client, "brunette"))
        assert displayed(client) == "Alice"

    # /core/operations/change-display-name/taken
    def test_a_refusal_in_one_association_changes_nothing_in_the_others(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        other = create_association(client, "Repair Café", unique_slug())
        add_member(client, other["slug"], "Bruno", unique_email("Bruno"))

        assert TAKEN.format("Repair Café") in shown_text(change_display_name(client, "Bruno"))

        assert names_shown(client, association) == ["Alice", "Chloé"]
        assert names_shown(client, other) == ["Alice", "Bruno"]

    # /core/operations/change-display-name/taken
    def test_only_an_association_where_the_user_has_their_display_name_refuses(
        self, client: Any
    ) -> None:
        first = with_bruno(client)
        second = create_association(client, "Repair Café", unique_slug())
        add_member(client, second["slug"], "Chloé", unique_email("Chloe"))
        shown_text(set_local_name(client, first["slug"], "Alicia"))

        assert TAKEN.format("Repair Café") in shown_text(change_display_name(client, "Chloé"))
        assert displayed(client) == "Alice"
        assert "You are now Bruno." in shown_text(change_display_name(client, "Bruno"))
        assert names_shown(client, first) == ["Alicia", "Bruno"]

    # /core/operations/change-display-name/taken
    def test_it_names_one_of_the_associations_that_refuse(self, client: Any) -> None:
        sign_up(client, "Alice")
        for name in ["Zèbre", "Abeille", "Mésange"]:
            slug = unique_slug()
            create_association(client, name, slug)
            add_member(client, slug, "Bruno", unique_email("Bruno"))

        text = shown_text(change_display_name(client, "Bruno"))

        named = [name for name in ["Zèbre", "Abeille", "Mésange"] if TAKEN.format(name) in text]
        assert len(named) == 1, text
        assert displayed(client) == "Alice"


class TestScreen:
    # /core/ui/component-header/name-entry
    # /core/ui/component-header/change-name
    # /core/ui/component-header/name-entry-click
    # /core/ui/dialog-change-my-name/title
    # /core/ui/dialog-change-my-name/name
    # /core/ui/dialog-change-my-name/save
    # /common/ui/general/limits
    def test_the_menu_entry_opens_the_dialog_with_the_display_name(self, client: Any) -> None:
        sign_up(client, "Alice")
        page = client.get("/").text

        dialog = dialog_opened_by(page, user_menu_button(page, "Change my name"))

        assert dialog.get("id") == dialog_named(page, "Change my name").get("id")
        assert [label.text.strip() for label in dialog.elements("label")] == ["Display name"]
        assert dialog.first("input").get("value") == "Alice"
        assert field_limits(dialog.html)["Display name"] == 100
        assert [b.text for b in dialog.elements("button") if b.get("type") == "submit"] == ["Save"]

    # /core/ui/dialog-change-my-name/name
    def test_the_dialog_is_filled_with_the_current_display_name(self, client: Any) -> None:
        sign_up(client, "Alice")
        shown_text(change_display_name(client, "Alicia"))

        page = client.get("/").text

        dialog = dialog_named(page, "Change my name")
        assert dialog.first("input").get("value") == "Alicia"
