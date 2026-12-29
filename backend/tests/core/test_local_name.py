from collections.abc import Callable
from typing import Any

from tests.core.conftest import (
    add_member,
    create_association,
    redirect_of,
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
    managed,
    names_shown,
    offers_display_name,
)
from tests.page import buttons_named, dialog_named, dialog_opened_by, field_limits, parse

GENERIC = "Something went wrong. Try again."
TAKEN = "Another member already has this name here."
DIALOG = "My name in Jardin partagé des Lilas"


def with_bruno(client: Any) -> dict[str, Any]:
    """Alice manages an association where Chloé and Bruno volunteer."""
    association = managed(client)
    add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
    add_member(client, association["slug"], "Bruno", unique_email("Bruno"))
    return association


class TestSetting:
    # /core/operations/set-local-name/set
    # /core/ui/dialog-my-name-here/submit
    # /core/ui/dialog-my-name-here/submit/set
    def test_a_name_given_becomes_the_member_name_and_says_so(self, client: Any) -> None:
        association = with_bruno(client)

        text = shown_text(set_local_name(client, association["slug"], "Alicia"))

        assert "You are Alicia here." in text
        assert names_shown(client, association) == ["Alicia", "Bruno", "Chloé"]
        assert_distinct_names(client, association)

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
    # /core/ui/dialog-my-name-here/use-display-name-click
    # /core/ui/dialog-my-name-here/use-display-name-click/set
    def test_use_my_display_name_gives_it_back_and_says_so(self, client: Any) -> None:
        association = managed(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        text = shown_text(set_local_name(client, association["slug"], None))

        assert "You are Alice here." in text
        assert names_shown(client, association) == ["Alice"]

    # /core/operations/set-local-name/set
    # /core/ui/dialog-my-name-here/use-display-name
    def test_the_display_name_can_be_typed_again(self, client: Any) -> None:
        association = managed(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        shown_text(set_local_name(client, association["slug"], "Alice"))

        assert names_shown(client, association) == ["Alice"]
        assert not offers_display_name(client, association, "Alice")

    # /core/operations/set-local-name/set
    # /core/ui/dialog-my-name-here/use-display-name
    def test_the_display_name_in_other_letters_is_another_name(self, client: Any) -> None:
        association = managed(client)

        shown_text(set_local_name(client, association["slug"], "ALICE"))

        assert names_shown(client, association) == ["ALICE"]
        assert offers_display_name(client, association, "Alice")

    # /core/operations/set-local-name/set
    def test_the_same_name_in_another_association_is_allowed(self, client: Any) -> None:
        association = with_bruno(client)
        other = create_association(client, "Repair Café", unique_slug())

        shown_text(set_local_name(client, other["slug"], "Bruno"))

        assert names_shown(client, other) == ["Bruno"]
        assert names_shown(client, association) == ["Alice", "Bruno", "Chloé"]
        assert_distinct_names(client, association)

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
    # /core/ui/dialog-my-name-here/submit/same
    def test_the_name_they_have_changes_nothing_and_answers_as_a_success(self, client: Any) -> None:
        association = with_bruno(client)
        for name in ("Alice", "Alicia"):
            shown_text(set_local_name(client, association["slug"], name))

            for same in (name, f" {name} "):
                text = shown_text(set_local_name(client, association["slug"], same))

                assert f"You are {name} here." in text, same
                assert TAKEN not in text
                assert names_shown(client, association) == [name, "Bruno", "Chloé"]

    # /core/operations/set-local-name/same
    # /core/ui/dialog-my-name-here/use-display-name-click
    # /core/ui/dialog-my-name-here/use-display-name-click/same
    def test_use_my_display_name_when_they_have_it_already_answers_as_a_success(
        self, client: Any
    ) -> None:
        association = with_bruno(client)

        text = shown_text(set_local_name(client, association["slug"], None))

        assert "You are Alice here." in text
        assert TAKEN not in text
        assert names_shown(client, association) == ["Alice", "Bruno", "Chloé"]

    # /core/operations/set-local-name/same
    # /core/operations/set-local-name/set
    def test_their_name_in_other_letters_is_not_the_same(self, client: Any) -> None:
        association = managed(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        text = shown_text(set_local_name(client, association["slug"], "ALICIA"))

        assert "You are ALICIA here." in text
        assert names_shown(client, association) == ["ALICIA"]


class TestTaken:
    # /core/operations/set-local-name/taken
    # /core/ui/dialog-my-name-here/submit/taken
    # /core/ui/dialog-my-name-here/error
    def test_the_member_name_of_another_member_is_refused_and_changes_nothing(
        self, client: Any
    ) -> None:
        association = with_bruno(client)

        text = shown_text(set_local_name(client, association["slug"], "Bruno"))

        assert TAKEN in text
        assert "You are" not in text
        assert names_shown(client, association) == ["Alice", "Bruno", "Chloé"]

    # /core/operations/set-local-name/taken
    # /core/model/name/same-name
    def test_it_ignores_case_and_the_ends(self, client: Any) -> None:
        association = with_bruno(client)

        text = shown_text(set_local_name(client, association["slug"], " BRUNO "))

        assert TAKEN in text
        assert names_shown(client, association) == ["Alice", "Bruno", "Chloé"]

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
    # /core/operations/set-local-name/set
    def test_a_name_close_to_another_members_is_not_taken(self, client: Any) -> None:
        association = with_bruno(client)

        for name in ["Bruno-2", "bruno-12", "Bruno-007", "Brunoo", "Bruno-x", "Bruno 2"]:
            text = shown_text(set_local_name(client, association["slug"], name))

            assert TAKEN not in text, name
            assert f"You are {name} here." in text, name
            assert name in names_shown(client, association)

    # /core/operations/set-local-name/taken
    # /core/operations/set-local-name/set
    def test_the_display_name_of_a_member_named_otherwise_is_not_taken(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(add_on_screen(client, slug, "Brunette", joined(new_client, "Bruno")))

        text = shown_text(set_local_name(client, slug, "Bruno"))

        assert "You are Bruno here." in text
        assert names_shown(client, association) == ["Bruno", "Brunette"]

    # /core/operations/set-local-name/taken
    # /core/ui/dialog-my-name-here/use-display-name-click
    # /core/ui/dialog-my-name-here/use-display-name-click/taken
    def test_use_my_display_name_is_refused_when_another_member_has_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(set_local_name(client, slug, "Alicia"))
        shown_text(add_on_screen(client, slug, "Alice", joined(new_client, "Bruno")))

        text = shown_text(set_local_name(client, slug, None))

        assert TAKEN in text
        assert names_shown(client, association) == ["Alicia", "Alice"]


class TestRefused:
    # /core/ui/dialog-my-name-here/use-display-name-click/name
    def test_use_my_display_name_signed_out_leads_to_slash_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        shown_text(set_local_name(client, association["slug"], "Alicia"))

        response = set_local_name(new_client(), association["slug"], None)

        assert redirect_of(response) == "/"
        assert names_shown(client, association) == ["Alicia"]

    # /core/operations/set-local-name/member
    # /core/ui/general/member
    def test_a_user_who_is_not_a_member_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))

        text = shown_text(set_local_name(other, association["slug"], "Alicia"))

        assert GENERIC in text
        assert names_shown(client, association) == ["Alice"]


class TestScreen:
    # /core/ui/page-association/own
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

    # /core/ui/page-association/own
    def test_a_member_sees_the_icon_whatever_their_role(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        bruno = new_client()
        email = unique_email("Bruno")
        sign_up(bruno, "Bruno", email)
        add_member(client, association["slug"], "Bruno", email)

        assert _icons(association_page(bruno, association["slug"])) == ["Bruno"]

    # /core/ui/dialog-my-name-here/title
    # /core/ui/dialog-my-name-here/hint
    # /core/ui/dialog-my-name-here/name
    # /core/ui/dialog-my-name-here/save
    # /core/ui/dialog-my-name-here/use-display-name
    # /common/ui/general/limits
    # /core/ui/page-association/own-click
    # /core/ui/page-association/name-dialog
    def test_the_dialog_has_its_text_and_the_members_name(self, client: Any) -> None:
        association = with_bruno(client)

        page = association_page(client, association["slug"])
        [icon] = buttons_named(parse(page).first("main").html, "Change my name here")

        dialog = dialog_opened_by(page, icon)

        assert dialog.first("h2").text == DIALOG
        assert "Other members see this name here." in dialog.text
        assert field_limits(dialog.html)["Name"] == 100
        assert dialog.first("input").get("value") == "Alice"
        assert [b.text for b in dialog.elements("button") if b.get("type") == "submit"] == ["Save"]
        assert "Use my display name" not in dialog.text

    # /core/ui/dialog-my-name-here/name
    # /core/ui/dialog-my-name-here/use-display-name
    def test_a_member_added_with_a_number_is_offered_their_display_name(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        other, email = new_client(), unique_email("Alice")
        sign_up(other, "Alice", email)
        add_member(client, association["slug"], "Alice", email)

        dialog = dialog_named(association_page(other, association["slug"]), DIALOG)

        assert dialog.first("input").get("value") == "Alice-2"
        assert offers_display_name(other, association, "Alice")
        assert not offers_display_name(client, association, "Alice")

    # /core/ui/dialog-my-name-here/name
    # /core/ui/dialog-my-name-here/use-display-name
    def test_with_another_name_the_dialog_offers_the_display_name(self, client: Any) -> None:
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
