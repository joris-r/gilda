import re
from collections.abc import Callable
from typing import Any

from tests.core.conftest import (
    add_member,
    change_role,
    create_association,
    member_line,
    members_roles,
    remove_member,
    shown_text,
    sign_up,
    unique_email,
    unique_slug,
    user_id_of,
)
from tests.core.test_association_screen import (
    add_on_screen,
    association_page,
    line_of,
    lines,
)
from tests.page import dialog_named


def managed(client: Any) -> dict[str, Any]:
    """Alice signs up and creates an association, which she manages."""
    sign_up(client, "Alice")
    return create_association(client, "Jardin partagé des Lilas", unique_slug())


def names_shown(client: Any, association: dict[str, Any]) -> list[str]:
    """The member names that Association shows, in order: the first five, until "Show all"."""
    return list(members_roles(client, association["slug"]))


def assert_distinct_names(client: Any, association: dict[str, Any]) -> None:
    """Checks /core/model/core/distinct-names on the members that Association shows to
    `client`: the first five."""
    names = [name.casefold() for name in names_shown(client, association)]
    assert names
    assert len(names) == len(set(names)), names


def offers_display_name(client: Any, association: dict[str, Any], display_name: str) -> bool:
    """Whether "My name here" offers `client`'s user, displayed as `display_name`, to use that
    name: it does when their name in the association is another."""
    page = association_page(client, association["slug"])
    dialog = dialog_named(page, f"My name in {association['name']}")
    offered = [b.text for b in dialog.elements("button") if b.text.startswith("Use my")]
    assert offered in ([], [f"Use my display name ({display_name})"]), offered
    return bool(offered)


def joined(new_client: Callable[[], Any], display_name: str) -> str:
    """A user with `display_name` signs up on their own client; returns their email."""
    email = unique_email(display_name)
    sign_up(new_client(), display_name, email)
    return email


class TestFreeName:
    # /core/operations/add-member/free-name
    # /core/operations/add-member/new-user
    # /core/model/core/distinct-names
    def test_a_member_added_with_a_name_taken_gets_two_and_the_other_keeps_theirs(
        self, client: Any
    ) -> None:
        association = managed(client)
        first = unique_email("Chloe")
        add_member(client, association["slug"], "Chloé", first)

        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Chloé", "Chloé-2"]
        assert member_line(client, association["slug"], first).startswith("Chloé not joined yet")
        assert_distinct_names(client, association)

    # /core/operations/add-member/free-name
    # /core/model/name/same-name
    # /core/model/core/distinct-names
    def test_names_are_the_same_ignoring_case_and_keep_their_own(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        add_member(client, association["slug"], "CHLOÉ", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Chloé", "CHLOÉ-2"]
        assert_distinct_names(client, association)

    # /core/operations/add-member/free-name
    # /core/model/name/same-name
    def test_a_name_that_is_not_the_same_is_kept(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        add_member(client, association["slug"], "Chloé B.", unique_email("Chloe"))
        add_member(client, association["slug"], "Chloe", unique_email("Chloe"))

        assert sorted(names_shown(client, association)) == ["Alice", "Chloe", "Chloé", "Chloé B."]

    # /core/operations/add-member/free-name
    def test_a_name_beside_the_same_one_with_a_number_is_kept(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Dana-1", unique_email("Dana"))

        add_member(client, association["slug"], "Dana", unique_email("Dana"))

        assert names_shown(client, association) == ["Alice", "Dana", "Dana-1"]

    # /core/operations/add-member/free-name
    def test_a_third_member_gets_the_next_number(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        add_member(client, slug, "Chloé", unique_email("Chloe"))
        add_member(client, slug, "Chloé", unique_email("Chloe"))

        add_member(client, slug, "Chloé", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Chloé", "Chloé-2", "Chloé-3"]
        assert_distinct_names(client, association)

    # /core/operations/add-member/free-name
    # /core/model/core/distinct-names
    def test_the_smallest_number_not_taken_is_used(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        for name in ("Chloé", "Chloé-2", "Chloé-3"):
            add_member(client, slug, name, unique_email("Chloe"))
        second = _id_of_member_named(client, association, "Chloé-2")
        assert " is removed." in shown_text(remove_member(client, slug, second))

        add_member(client, slug, "Chloé", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Chloé", "Chloé-2", "Chloé-3"]
        assert_distinct_names(client, association)

    # /core/operations/add-member/free-name
    # /core/model/name/long
    def test_a_long_name_is_cut_to_fit_the_number(self, client: Any) -> None:
        association = managed(client)
        name = "x" * 100

        add_member(client, association["slug"], name, unique_email("Long"))
        add_member(client, association["slug"], name, unique_email("Long"))

        assert set(names_shown(client, association)) == {"Alice", name, "x" * 98 + "-2"}

    # /core/operations/add-member/free-name
    # /core/model/name/trim
    def test_a_cut_name_is_trimmed_before_its_number(self, client: Any) -> None:
        association = managed(client)
        name = "x" * 97 + " yz"

        add_member(client, association["slug"], name, unique_email("Long"))
        add_member(client, association["slug"], name, unique_email("Long"))

        assert set(names_shown(client, association)) == {"Alice", name, "x" * 97 + "-2"}

    # /core/operations/add-member/free-name
    # /core/model/core/distinct-names
    def test_a_name_taken_in_another_association_is_kept(self, client: Any) -> None:
        association = managed(client)
        other = create_association(client, "Repair Café", unique_slug())
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        add_member(client, other["slug"], "Chloé", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Chloé"]
        assert names_shown(client, other) == ["Alice", "Chloé"]


def _id_of_member_named(client: Any, association: dict[str, Any], name: str) -> str:
    """The user id of the member that Association shows as `name`, letter for letter."""
    shown = lines(association_page(client, association["slug"]))
    found = [line for line in shown if line.startswith(f"{name} ")]
    assert len(found) == 1, f"{name} in {shown}"
    email = re.search(r"\S+@\S+", found[0])
    assert email, found
    return user_id_of(email.group(0))


class TestAddingAnExistingUser:
    # /core/operations/add-member/existing-user
    # /core/ui/page-association/member
    # /core/model/membership/is-member
    def test_the_display_name_given_becomes_their_name_there(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        email = joined(new_client, "Bruno")

        shown_text(add_on_screen(client, association["slug"], "Bruno from the garden", email))

        assert names_shown(client, association) == ["Alice", "Bruno from the garden"]

    # /core/operations/add-member/existing-user
    def test_the_display_name_given_is_trimmed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        email = joined(new_client, "Bruno")

        shown_text(add_on_screen(client, association["slug"], "  Brunette ", email))

        assert names_shown(client, association) == ["Alice", "Brunette"]

    # /core/operations/add-member/existing-user
    def test_their_own_display_name_can_be_given(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        email = joined(new_client, "Bruno")

        shown_text(add_on_screen(client, association["slug"], " Bruno ", email))

        assert names_shown(client, association) == ["Alice", "Bruno"]

    # /core/operations/add-member/existing-user
    def test_the_display_name_in_other_letters_is_kept_as_given(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        email = joined(new_client, "Bruno")

        shown_text(add_on_screen(client, association["slug"], "BRUNO", email))

        assert names_shown(client, association) == ["Alice", "BRUNO"]

    # /core/operations/add-member/existing-user
    # /core/operations/add-member/free-name
    # /core/model/core/distinct-names
    def test_two_users_of_the_same_display_name_are_told_apart(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        first = joined(new_client, "Bruno")
        second = joined(new_client, "Bruno")

        shown_text(add_on_screen(client, slug, "Bruno", first))
        shown_text(add_on_screen(client, slug, "Bruno", second))

        assert names_shown(client, association) == ["Alice", "Bruno", "Bruno-2"]
        assert_distinct_names(client, association)

    # /core/operations/add-member/free-name
    def test_the_display_name_of_a_member_named_otherwise_is_not_taken(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(add_on_screen(client, slug, "Bruno-2", joined(new_client, "Bruno")))

        shown_text(add_on_screen(client, slug, "Bruno", joined(new_client, "Bruno")))

        assert names_shown(client, association) == ["Alice", "Bruno", "Bruno-2"]


class TestAssociationScreen:
    # /core/ui/page-association/members
    # /core/model/name/sort-key
    def test_lists_managers_first_then_by_member_name(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        add_member(client, slug, "Zoé", unique_email("Zoe"), "manager")
        add_member(client, slug, "Bruno", unique_email("Bruno"))
        add_member(client, slug, "Bruno", unique_email("Bruno"))
        add_member(client, slug, "Chloé", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Zoé", "Bruno", "Bruno-2", "Chloé"]

    # /core/ui/page-association/member
    def test_shows_the_member_name_with_the_email_and_the_role(self, client: Any) -> None:
        association = managed(client)
        email = unique_email("Chloe")
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        add_member(client, association["slug"], "Chloé", email)

        line = line_of(association_page(client, association["slug"]), "Chloé-2")
        assert email in line
        assert "volunteer" in line.lower()
        assert len(lines(association_page(client, association["slug"]))) == 3

    # /core/ui/dialog-member/title
    def test_the_edit_dialog_is_titled_with_the_member_name(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        page = association_page(client, association["slug"])

        assert "Chloé-2" in dialog_named(page, "Chloé-2").text
        assert "Chloé" in dialog_named(page, "Chloé").text

    # /core/ui/dialog-add-a-member/submit/new-user
    def test_the_message_of_an_added_member_has_the_member_name_after_the_operation(
        self, client: Any
    ) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        text = shown_text(
            add_on_screen(client, association["slug"], "Chloé", unique_email("Chloe"))
        )

        assert "Chloé-2 added." in text

    # /core/ui/dialog-add-a-member/submit/already
    def test_the_already_a_member_message_has_the_member_name_of_the_existing_member(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        email = joined(new_client, "Bruno")
        shown_text(add_on_screen(client, slug, "Bruno the gardener", email))

        text = shown_text(add_on_screen(client, slug, "Bruno", email))

        assert "Bruno the gardener is already a member." in text
        assert "added." not in text

    # /core/ui/dialog-invite-a-member/question
    # /core/ui/dialog-member/submit/changed
    # /core/ui/dialog-remove-a-member/confirm-click/removed
    def test_the_other_messages_and_questions_have_the_member_name(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        add_member(client, slug, "Chloé", unique_email("Chloe"))
        add_member(client, slug, "Chloé", unique_email("Chloe"))
        chloe = _id_of_member_named(client, association, "Chloé-2")

        page = association_page(client, slug)
        assert dialog_named(
            page, "Send Chloé-2 an invitation to Jardin partagé des Lilas by email?"
        )
        assert "Chloé-2 is now manager." in shown_text(change_role(client, slug, chloe, "manager"))
        assert "Chloé-2 is removed." in shown_text(remove_member(client, slug, chloe))

    # /core/ui/dialog-remove-a-member/confirm-click/removed
    def test_a_removal_leaves_the_name_of_the_others(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        add_member(client, slug, "Chloé", unique_email("Chloe"))
        add_member(client, slug, "Chloé", unique_email("Chloe"))
        chloe = _id_of_member_named(client, association, "Chloé")

        assert "Chloé is removed." in shown_text(remove_member(client, slug, chloe))
        assert names_shown(client, association) == ["Alice", "Chloé-2"]
