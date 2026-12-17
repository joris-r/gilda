from collections.abc import Callable
from typing import Any

from tests.core.conftest import (
    add_member,
    create_association,
    set_local_name,
    shown_text,
    sign_up,
    unique_email,
    unique_slug,
)
from tests.core.test_association_screen import add_on_screen, association_page
from tests.core.test_member_names import (
    assert_distinct_names,
    joined,
    local_names,
    managed,
    names_shown,
)
from tests.page import dialog_named, field_limits, parse

GENERIC = "Something went wrong. Try again."
TAKEN = "Another member already has this name here, or one too close to it."
DIALOG = "My name in Jardin partagé des Lilas"


def with_bruno(client: Any) -> dict[str, Any]:
    """Alice manages an association where Chloé and Bruno volunteer."""
    association = managed(client)
    add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
    add_member(client, association["slug"], "Bruno", unique_email("Bruno"))
    return association


class TestSetting:
    # /core/operations/set-local-name/set
    # /core/ui/association/local-saved
    def test_a_name_given_becomes_the_member_name_and_says_so(self, client: Any) -> None:
        association = with_bruno(client)

        text = shown_text(set_local_name(client, association["slug"], "Alicia"))

        assert "You are Alicia here." in text
        assert names_shown(client, association) == ["Alicia", "Bruno", "Chloé"]
        assert local_names(association) == ["Alicia", None, None]

    # /core/operations/set-local-name/set
    def test_the_other_members_keep_their_names_and_the_other_associations_theirs(
        self, client: Any
    ) -> None:
        association = with_bruno(client)
        other = create_association(client, "Repair Café", unique_slug())

        shown_text(set_local_name(client, association["slug"], "Alicia"))

        assert names_shown(client, other) == ["Alice"]
        assert "Bruno" in names_shown(client, association)

    # /core/operations/set-local-name/set
    # /core/ui/association/local-saved
    def test_none_given_leaves_no_local_name_and_says_the_display_name(self, client: Any) -> None:
        association = managed(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        text = shown_text(set_local_name(client, association["slug"], None))

        assert "You are Alice here." in text
        assert names_shown(client, association) == ["Alice"]
        assert local_names(association) == [None]

    # /core/operations/set-local-name/set
    def test_the_display_name_given_letter_for_letter_leaves_no_local_name(
        self, client: Any
    ) -> None:
        association = managed(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        shown_text(set_local_name(client, association["slug"], "Alice"))

        assert names_shown(client, association) == ["Alice"]
        assert local_names(association) == [None]

    # /core/operations/set-local-name/set
    def test_the_display_name_in_other_letters_is_a_local_name(self, client: Any) -> None:
        association = managed(client)

        shown_text(set_local_name(client, association["slug"], "ALICE"))

        assert names_shown(client, association) == ["ALICE"]
        assert local_names(association) == ["ALICE"]

    # /core/operations/set-local-name/set
    # /core/model/membership/distinct-names
    def test_a_variant_of_the_own_display_name_is_allowed(self, client: Any) -> None:
        association = managed(client)

        shown_text(set_local_name(client, association["slug"], "Alice-2"))

        assert names_shown(client, association) == ["Alice-2"]

    # /core/operations/set-local-name/set
    def test_a_variant_of_another_members_local_name_is_allowed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(add_on_screen(client, slug, "Brunette", joined(new_client, "Bruno")))

        shown_text(set_local_name(client, slug, "Brunette-3"))

        assert names_shown(client, association) == ["Brunette-3", "Brunette"]

    # /core/operations/set-local-name/set
    def test_the_same_name_in_another_association_is_allowed(self, client: Any) -> None:
        association = with_bruno(client)
        other = create_association(client, "Repair Café", unique_slug())

        shown_text(set_local_name(client, other["slug"], "Bruno"))

        assert names_shown(client, other) == ["Bruno"]
        assert names_shown(client, association) == ["Alice", "Bruno", "Chloé"]
        assert_distinct_names(association)

    # /core/operations/set-local-name/set
    def test_a_volunteer_sets_their_own_name(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        bruno = new_client()
        email = unique_email("Bruno")
        sign_up(bruno, "Bruno", email)
        add_member(client, association["slug"], "Bruno", email)

        text = shown_text(set_local_name(bruno, association["slug"], "Bruni"))

        assert "You are Bruni here." in text
        assert names_shown(client, association) == ["Alice", "Bruni"]


class TestSame:
    # /core/operations/set-local-name/same
    def test_the_member_name_given_changes_nothing(self, client: Any) -> None:
        association = managed(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        response = set_local_name(client, association["slug"], "Alicia")

        assert GENERIC not in shown_text(response)
        assert names_shown(client, association) == ["Alicia"]
        assert local_names(association) == ["Alicia"]

    # /core/operations/set-local-name/same
    def test_the_display_name_given_without_a_local_name_leaves_none(self, client: Any) -> None:
        association = managed(client)

        response = set_local_name(client, association["slug"], "Alice")

        assert GENERIC not in shown_text(response)
        assert local_names(association) == [None]

    # /core/operations/set-local-name/same
    def test_none_given_without_a_local_name_changes_nothing(self, client: Any) -> None:
        association = managed(client)

        response = set_local_name(client, association["slug"], None)

        assert GENERIC not in shown_text(response)
        assert local_names(association) == [None]

    # /core/operations/set-local-name/same
    def test_the_member_name_given_trimmed_changes_nothing(self, client: Any) -> None:
        association = managed(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        response = set_local_name(client, association["slug"], " Alicia ")

        assert GENERIC not in shown_text(response)
        assert local_names(association) == ["Alicia"]

    # /core/operations/set-local-name/same
    # /core/operations/set-local-name/set
    def test_a_member_name_in_other_letters_is_not_the_same(self, client: Any) -> None:
        association = managed(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        shown_text(set_local_name(client, association["slug"], "ALICIA"))

        assert names_shown(client, association) == ["ALICIA"]

    # /core/operations/set-local-name/same
    # /core/operations/set-local-name/set
    def test_a_suffix_given_is_the_same_and_the_display_name_is_not(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        add_member(client, slug, "Alice", unique_email("Alice"))
        assert names_shown(client, association)[0] == "Alice-1"

        assert GENERIC not in shown_text(set_local_name(client, slug, "Alice-1"))
        assert names_shown(client, association)[0] == "Alice-1"
        assert TAKEN in shown_text(set_local_name(client, slug, "Alice-2"))
        assert TAKEN in shown_text(set_local_name(client, slug, "Alice"))
        assert names_shown(client, association) == ["Alice-1", "Alice-2"]


class TestOwnName:
    # /core/operations/set-local-name/taken
    # /core/operations/set-local-name/set
    def test_the_own_member_name_in_other_letters_is_not_taken(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        add_member(client, slug, "Alice", unique_email("Alice"))
        assert names_shown(client, association) == ["Alice-1", "Alice-2"]

        text = shown_text(set_local_name(client, slug, "alice-1"))

        assert TAKEN not in text
        assert "You are alice-1 here." in text
        assert names_shown(client, association) == ["alice-1", "Alice-2"]
        assert_distinct_names(association)


class TestTaken:
    # /core/operations/set-local-name/taken
    # /core/ui/association/local-taken
    def test_the_member_name_of_another_member_is_refused_and_changes_nothing(
        self, client: Any
    ) -> None:
        association = with_bruno(client)

        text = shown_text(set_local_name(client, association["slug"], "Bruno"))

        assert TAKEN in text
        assert "You are" not in text
        assert names_shown(client, association) == ["Alice", "Bruno", "Chloé"]
        assert local_names(association) == [None, None, None]

    # /core/operations/set-local-name/taken
    def test_it_ignores_case_and_the_ends(self, client: Any) -> None:
        association = with_bruno(client)

        text = shown_text(set_local_name(client, association["slug"], " BRUNO "))

        assert TAKEN in text
        assert local_names(association) == [None, None, None]

    # /core/operations/set-local-name/taken
    def test_the_member_name_of_another_member_who_has_a_local_name_is_refused(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(add_on_screen(client, slug, "Brunette", joined(new_client, "Bruno")))

        text = shown_text(set_local_name(client, slug, "brunette"))

        assert TAKEN in text
        assert names_shown(client, association) == ["Alice", "Brunette"]

    # /core/operations/set-local-name/taken
    def test_a_variant_of_another_members_display_name_is_refused(self, client: Any) -> None:
        association = with_bruno(client)

        for name in ["Bruno-2", "bruno-12", "BRUNO-007"]:
            text = shown_text(set_local_name(client, association["slug"], name))

            assert TAKEN in text, name
        assert local_names(association) == [None, None, None]

    # /core/operations/set-local-name/taken
    def test_a_variant_of_the_display_name_of_a_member_who_has_a_local_name_is_refused(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(add_on_screen(client, slug, "Brunette", joined(new_client, "Bruno")))

        text = shown_text(set_local_name(client, slug, "Bruno-2"))

        assert TAKEN in text
        assert names_shown(client, association) == ["Alice", "Brunette"]

    # /core/operations/set-local-name/taken
    def test_the_display_name_of_a_member_who_has_a_local_name_is_refused(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(add_on_screen(client, slug, "Brunette", joined(new_client, "Bruno")))

        text = shown_text(set_local_name(client, slug, "Bruno"))

        assert TAKEN in text
        assert names_shown(client, association) == ["Alice", "Brunette"]

    # /core/operations/set-local-name/taken
    def test_none_given_is_refused_when_the_display_name_is_a_variant_of_another_members(
        self, client: Any
    ) -> None:
        sign_up(client, "Bruno-2")
        association = create_association(client, "Jardin partagé des Lilas", unique_slug())
        slug = association["slug"]
        add_member(client, slug, "Bruno", unique_email("Bruno"))
        shown_text(set_local_name(client, slug, "Bruni"))

        text = shown_text(set_local_name(client, slug, None))

        assert TAKEN in text
        assert names_shown(client, association) == ["Bruni", "Bruno"]

    # /core/operations/set-local-name/taken
    def test_a_name_that_is_not_a_variant_is_not_taken(self, client: Any) -> None:
        association = with_bruno(client)

        for name in ["Brunoo", "Bruno-x", "Bruno 2", "Bruno-"]:
            text = shown_text(set_local_name(client, association["slug"], name))

            assert TAKEN not in text, name
            assert f"You are {name} here." in text, name

    # /core/operations/set-local-name/taken
    # /core/operations/set-local-name/set
    def test_none_given_is_refused_when_the_display_name_is_another_members_name(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(set_local_name(client, slug, "Alicia"))
        shown_text(add_on_screen(client, slug, "Alice", joined(new_client, "Bruno")))

        text = shown_text(set_local_name(client, slug, None))

        assert TAKEN in text
        assert names_shown(client, association) == ["Alicia", "Alice"]
        assert local_names(association) == ["Alicia", "Alice"]

    # /core/operations/set-local-name/taken
    def test_the_display_name_given_is_refused_when_it_is_another_members_name(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(set_local_name(client, slug, "Alicia"))
        shown_text(add_on_screen(client, slug, "Alice", joined(new_client, "Bruno")))

        text = shown_text(set_local_name(client, slug, "Alice"))

        assert TAKEN in text
        assert names_shown(client, association) == ["Alicia", "Alice"]


class TestRefused:
    # /core/operations/set-local-name/member
    # /core/operations/general/member
    def test_a_user_who_is_not_a_member_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))

        text = shown_text(set_local_name(other, association["slug"], "Alicia"))

        assert GENERIC in text
        assert names_shown(client, association) == ["Alice"]
        assert local_names(association) == [None]


class TestScreen:
    # /core/ui/association/own
    def test_each_member_has_the_icon_on_their_own_line_only(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        bruno = new_client()
        email = unique_email("Bruno")
        sign_up(bruno, "Bruno", email)
        add_member(client, association["slug"], "Bruno", email)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        for who, own in [(client, "Alice"), (bruno, "Bruno")]:
            page = association_page(who, association["slug"])
            icons = _icons(page)
            assert icons == [own], icons

    # /core/ui/association/own
    def test_a_member_sees_the_icon_whatever_their_role(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        bruno = new_client()
        email = unique_email("Bruno")
        sign_up(bruno, "Bruno", email)
        add_member(client, association["slug"], "Bruno", email)

        assert _icons(association_page(bruno, association["slug"])) == ["Bruno"]

    # /core/ui/association/local-name
    # /ui/forms/limits
    # /core/model/name/long
    def test_the_dialog_has_its_text_and_the_member_name_in_name(self, client: Any) -> None:
        association = with_bruno(client)

        dialog = dialog_named(association_page(client, association["slug"]), DIALOG)

        assert "Other members see this name here." in dialog.text
        assert field_limits(dialog.html)["Name"] == 100
        assert dialog.first("input").get("value") == "Alice"
        assert "Use my display name" not in dialog.text

    # /core/ui/association/local-name
    def test_the_name_is_the_member_name_when_it_is_suffixed(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Alice", unique_email("Alice"))

        dialog = dialog_named(association_page(client, association["slug"]), DIALOG)

        assert dialog.first("input").get("value") == "Alice-1"
        assert "Use my display name (Alice)" in dialog.text

    # /core/ui/association/local-name
    def test_with_a_local_name_the_dialog_offers_the_display_name(self, client: Any) -> None:
        association = managed(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        dialog = dialog_named(association_page(client, association["slug"]), DIALOG)

        assert dialog.first("input").get("value") == "Alicia"
        assert "Use my display name (Alice)" in dialog.text


def _icons(page: str) -> list[str]:
    """The members whose line shows the icon "Change my name here", by the name of the line."""
    found = []
    for item in parse(page).first("main").outermost("li"):
        labels = [b.get("aria-label") for b in item.elements("button", hidden=True)]
        if "Change my name here" in labels:
            name = item.first("div").text_with(lambda e: "" if e.tag in ("span", "div") else None)
            found.append(name)
    return found
