from collections.abc import Callable
from typing import Any

from tests.core.conftest import (
    add_member,
    change_role,
    create_association,
    members_roles,
    remove_member,
    run_sql_rows,
    shown_text,
    sign_up,
    unique_email,
    unique_slug,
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


def local_names(association: dict[str, Any]) -> list[str | None]:
    """The stored local names of the association's memberships, ordered by user, which no screen
    shows apart from the member name."""
    rows = run_sql_rows(
        "SELECT m.local_name FROM membership m JOIN user_account u ON u.id = m.user_id"
        " WHERE m.association_id = :association ORDER BY u.display_name, m.local_name NULLS FIRST",
        association=association["id"],
    )
    return [row[0] for row in rows]


def assert_distinct_names(association: dict[str, Any]) -> None:
    """Checks /core/model/membership/distinct-names on the association's memberships."""
    rows = run_sql_rows(
        "SELECT lower(coalesce(m.local_name, u.display_name)) FROM membership m"
        " JOIN user_account u ON u.id = m.user_id WHERE m.association_id = :association",
        association=association["id"],
    )
    names = [row[0] for row in rows]
    assert len(names) == len(set(names)), names


def joined(new_client: Callable[[], Any], display_name: str) -> str:
    """A user with `display_name` signs up on their own client; returns their email."""
    email = unique_email(display_name)
    sign_up(new_client(), display_name, email)
    return email


class TestSuffixes:
    # /core/operations/general/suffixes
    # /core/operations/add-member/suffixes
    # /core/operations/add-member/new-user
    # /core/model/membership/distinct-names
    def test_two_members_with_the_same_name_get_one_and_two(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Chloé-1", "Chloé-2"]
        assert_distinct_names(association)

    # /core/operations/add-member/suffixes
    # /core/model/membership/distinct-names
    def test_names_are_the_same_ignoring_case_and_keep_their_own(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        add_member(client, association["slug"], "CHLOÉ", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Chloé-1", "CHLOÉ-2"]
        assert_distinct_names(association)

    # /core/operations/add-member/suffixes
    def test_a_name_that_is_not_the_same_is_not_suffixed(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        add_member(client, association["slug"], "Chloé B.", unique_email("Chloe"))
        add_member(client, association["slug"], "Chloé D.", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Chloé", "Chloé B.", "Chloé D."]
        assert local_names(association) == [None, None, None, None]

    # /core/operations/general/suffixes
    # /core/operations/add-member/suffixes
    def test_a_third_member_gets_the_next_number(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        add_member(client, slug, "Chloé", unique_email("Chloe"))
        add_member(client, slug, "Chloé", unique_email("Chloe"))

        add_member(client, slug, "Chloé", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Chloé-1", "Chloé-2", "Chloé-3"]
        assert_distinct_names(association)

    # /core/operations/general/suffixes
    # /core/operations/add-member/suffixes
    # /core/model/membership/distinct-names
    def test_the_smallest_number_not_taken_is_used(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        add_member(client, slug, "Chloé", unique_email("Chloe"))
        add_member(client, slug, "Chloé", unique_email("Chloe"))
        first = _id_of_member_named(client, association, "Chloé-1")
        assert " is removed." in shown_text(remove_member(client, slug, first))

        add_member(client, slug, "Chloé", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Chloé-1", "Chloé-2"]
        assert_distinct_names(association)

    # /core/operations/general/suffixes
    def test_a_long_name_is_cut_to_fit_the_suffix(self, client: Any) -> None:
        association = managed(client)
        name = "x" * 100

        add_member(client, association["slug"], name, unique_email("Long"))
        add_member(client, association["slug"], name, unique_email("Long"))

        assert names_shown(client, association) == ["Alice", "x" * 98 + "-1", "x" * 98 + "-2"]

    # /core/operations/general/suffixes
    def test_a_cut_name_is_trimmed_before_its_suffix(self, client: Any) -> None:
        association = managed(client)
        name = "x" * 97 + " yz"

        add_member(client, association["slug"], name, unique_email("Long"))
        add_member(client, association["slug"], name, unique_email("Long"))

        assert names_shown(client, association) == ["Alice", "x" * 97 + "-1", "x" * 97 + "-2"]

    # /core/operations/add-member/suffixes
    # /core/model/membership/distinct-names
    def test_a_name_shared_in_another_association_is_not_suffixed(self, client: Any) -> None:
        association = managed(client)
        other = create_association(client, "Repair Café", unique_slug())
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        add_member(client, other["slug"], "Chloé", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Chloé"]
        assert names_shown(client, other) == ["Alice", "Chloé"]


def _id_of_member_named(client: Any, association: dict[str, Any], name: str) -> str:
    """The user id of the member that Association shows as `name`, read from the database."""
    rows = run_sql_rows(
        "SELECT u.id FROM membership m JOIN user_account u ON u.id = m.user_id"
        " WHERE m.association_id = :association"
        " AND coalesce(m.local_name, u.display_name) = :name",
        association=association["id"],
        name=name,
    )
    assert len(rows) == 1, rows
    return str(rows[0][0])


class TestAddingAnExistingUser:
    # /core/operations/add-member/existing-user
    # /core/ui/association/list
    def test_the_display_name_given_becomes_the_local_name(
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
    def test_the_display_name_itself_leaves_no_local_name(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        email = joined(new_client, "Bruno")

        shown_text(add_on_screen(client, association["slug"], " Bruno ", email))

        assert names_shown(client, association) == ["Alice", "Bruno"]
        assert local_names(association) == [None, None]

    # /core/operations/add-member/existing-user
    def test_the_display_name_in_other_letters_is_a_local_name(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        email = joined(new_client, "Bruno")

        shown_text(add_on_screen(client, association["slug"], "BRUNO", email))

        assert names_shown(client, association) == ["Alice", "BRUNO"]
        assert local_names(association) == [None, "BRUNO"]

    # /core/operations/add-member/existing-user
    # /core/operations/add-member/suffixes
    # /core/model/membership/distinct-names
    def test_two_users_of_the_same_display_name_are_told_apart(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        first = joined(new_client, "Bruno")
        second = joined(new_client, "Bruno")

        shown_text(add_on_screen(client, slug, "Bruno", first))
        shown_text(add_on_screen(client, slug, "Bruno", second))

        assert names_shown(client, association) == ["Alice", "Bruno-1", "Bruno-2"]
        assert_distinct_names(association)

    # /core/operations/general/suffixes
    # /core/operations/add-member/suffixes
    def test_a_variant_of_the_display_name_as_member_name_makes_the_name_taken(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(add_on_screen(client, slug, "Bruno-2", joined(new_client, "Bruno")))

        shown_text(add_on_screen(client, slug, "Bruno", joined(new_client, "Bruno")))

        assert names_shown(client, association) == ["Alice", "Bruno-1", "Bruno-2"]
        assert_distinct_names(association)

    # /core/operations/general/suffixes
    def test_a_variant_is_ignored_when_the_new_member_name_is_another(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        slug = association["slug"]
        shown_text(add_on_screen(client, slug, "Bruno-2", joined(new_client, "Bruno")))

        shown_text(add_on_screen(client, slug, "Brunette", joined(new_client, "Bruno")))

        assert names_shown(client, association) == ["Alice", "Brunette", "Bruno-2"]


class TestAssociationScreen:
    # /core/ui/association/list
    # /ui/name-order/names
    def test_lists_managers_first_then_by_member_name(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        add_member(client, slug, "Zoé", unique_email("Zoe"), "manager")
        add_member(client, slug, "Bruno", unique_email("Bruno"))
        add_member(client, slug, "Bruno", unique_email("Bruno"))
        add_member(client, slug, "Chloé", unique_email("Chloe"))

        assert names_shown(client, association) == ["Alice", "Zoé", "Bruno-1", "Bruno-2", "Chloé"]

    # /core/ui/association/list
    def test_shows_the_member_name_with_the_email_and_the_role(self, client: Any) -> None:
        association = managed(client)
        email = unique_email("Chloe")
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        add_member(client, association["slug"], "Chloé", email)

        line = line_of(association_page(client, association["slug"]), "Chloé-2")
        assert email in line
        assert "volunteer" in line.lower()
        assert len(lines(association_page(client, association["slug"]))) == 3

    # /core/ui/association/edit
    # /core/ui/association/names
    def test_the_edit_dialog_is_titled_with_the_member_name(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        page = association_page(client, association["slug"])

        assert "Chloé-2" in dialog_named(page, "Chloé-2").text
        assert "Chloé-1" in dialog_named(page, "Chloé-1").text

    # /core/ui/association/names
    # /core/ui/association/added
    def test_the_message_of_an_added_member_has_the_member_name_after_the_operation(
        self, client: Any
    ) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        text = shown_text(
            add_on_screen(client, association["slug"], "Chloé", unique_email("Chloe"))
        )

        assert "Chloé-2 added." in text

    # /core/ui/association/names
    # /core/ui/association/already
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

    # /core/ui/association/names
    # /core/ui/association/changed
    # /core/ui/association/invite
    # /core/ui/association/removed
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

    # /core/ui/association/names
    def test_a_removal_message_has_the_member_name_as_it_was_before(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        add_member(client, slug, "Chloé", unique_email("Chloe"))
        add_member(client, slug, "Chloé", unique_email("Chloe"))
        chloe = _id_of_member_named(client, association, "Chloé-1")

        assert "Chloé-1 is removed." in shown_text(remove_member(client, slug, chloe))
        assert names_shown(client, association) == ["Alice", "Chloé-2"]
