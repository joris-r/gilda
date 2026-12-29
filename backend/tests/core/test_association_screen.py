from collections.abc import Callable
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest

from tests.core.conftest import (
    SIGN_IN_TITLE,
    add_member,
    break_the_mailer,
    change_identifier,
    change_role,
    create_association,
    delete_association,
    email_count,
    email_of_length,
    latest_email,
    latest_invitation_link,
    leaves,
    link_in,
    look_up_email,
    mailpit_email,
    members_roles,
    names_listed,
    patched,
    redirect_of,
    remove_member,
    rename_association,
    run_sql,
    run_sql_rows,
    send_code,
    send_invitation,
    shown_text,
    sign_up,
    signed_in_as,
    signs_in_by_code,
    unique_email,
    unique_slug,
)
from tests.page import (
    buttons_named,
    current_tabs,
    dialog_named,
    dialogs_named,
    field_limits,
    fields_labelled,
    header_path,
    header_path_links,
    header_tabs,
    heading_of,
    lines_of,
    links_named,
    part,
    text_of,
)

NAME = "Jardin partagé des Lilas"
GENERIC = "Something went wrong. Try again."
UNKNOWN = "This association does not exist or you are not a member."
UNKNOWN_ID = "00000000-0000-4000-8000-000000000000"
"""A well-formed id that names no user."""
NOT_JOINED = "not joined yet"
LAST_MANAGER = "An association keeps at least one manager."
NEW_NAME = "Jardin des Lilas"
MALFORMED_SLUG = (
    "Use only lowercase letters, digits and hyphens, starting and ending with a letter or a digit."
)
TAKEN_SLUG = "This association identifier is already taken."
ADD_A_MEMBER = "+ Add a member"
CONFIRM_DELETE = (
    f"Delete {NAME}? Its schedule and its members' registrations are erased. This cannot be undone."
)
CONFIRM_DELETE_FR = (
    f"Supprimer {NAME} ? Son planning et les inscriptions de ses membres sont effacés. "
    "Cette action est irréversible."
)


def lines(page: str) -> list[str]:
    """The text of each list item of main, in order."""
    return lines_of(part(page, "main"))


def line_of(page: str, name: str) -> str:
    """The text of the list item that shows `name`."""
    found = [line for line in lines(page) if name in line]
    assert len(found) == 1, f"{name} in {lines(page)}"
    return found[0]


def association_page(client: Any, slug: str) -> str:
    response = client.get(f"/association/{slug}/association")
    assert response.status_code == 200
    return str(response.text)


def add_on_screen(
    client: Any, slug: str, display_name: str, email: str, role: str = "volunteer"
) -> Any:
    """Submits Add a member, as the screen does."""
    return client.post(
        f"/association/{slug}/association/members",
        json={"displayName": display_name, "email": email, "role": role},
    )


def member_count(client: Any, association: dict[str, Any]) -> int:
    """The number of members that Association shows: five at most, until "Show all"."""
    return len(members_roles(client, association["slug"]))


def _of_member(column: str, association: dict[str, Any], display_name: str) -> str:
    found = run_sql_rows(
        f"SELECT u.{column} FROM user_account u JOIN membership m ON m.user_id = u.id"
        " WHERE m.association_id = :association AND u.display_name = :name",
        association=association["id"],
        name=display_name,
    )
    assert len(found) == 1, found
    return str(found[0][0])


def user_id(client: Any, association: dict[str, Any], display_name: str) -> str:
    """The user ID of the member `display_name`, read from the database: no screen shows it."""
    return _of_member("id", association, display_name)


def role_of(client: Any, association: dict[str, Any], display_name: str) -> str:
    """The role that Association shows for `display_name`, in lowercase."""
    return line_of(association_page(client, association["slug"]), display_name).lower()


def no_email_sent(email: str, already: int = 0) -> bool:
    """Whether `email` got only `already`; an email is sent within its request."""
    return email_count(email) == already


def with_member(client: Any) -> tuple[dict[str, Any], str, str]:
    """Alice manages an association where she added Chloé, a user without a password."""
    association = managed(client)
    email = unique_email("Chloe")
    add_member(client, association["slug"], "Chloé", email)
    return association, user_id(client, association, "Chloé"), email


def managed(client: Any, name: str = NAME) -> dict[str, Any]:
    """Alice signs up and creates an association, which she manages."""
    sign_up(client, "Alice")
    return create_association(client, name, unique_slug())


def with_volunteer(client: Any, new_client: Callable[[], Any]) -> tuple[dict[str, Any], Any]:
    """Alice manages an association; Bruno, signed in on his own client, volunteers in it."""
    association = managed(client)
    bruno = new_client()
    email = unique_email("Bruno")
    sign_up(bruno, "Bruno", email)
    add_member(client, association["slug"], "Bruno", email)
    return association, bruno


class TestAssociation:
    # /core/ui/page-association/member
    def test_shows_each_member_with_email_and_role(self, client: Any) -> None:
        association = managed(client)
        chloe = unique_email("Chloe")
        add_member(client, association["slug"], "Chloé", chloe)

        page = association_page(client, association["slug"])

        line = line_of(page, "Chloé")
        assert chloe in line
        assert "volunteer" in line.lower()
        assert "manager" in line_of(page, "Alice").lower()

    # /core/ui/page-association/members
    def test_lists_managers_first_then_by_display_name(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        add_member(client, association["slug"], "Zoé", unique_email("Zoe"), "manager")
        add_member(client, association["slug"], "Bruno", unique_email("Bruno"))

        page = association_page(client, association["slug"])

        names = [
            next(name for name in ("Alice", "Zoé", "Bruno", "Chloé") if name in line)
            for line in lines(page)
        ]
        assert names == ["Alice", "Zoé", "Bruno", "Chloé"]

    # /core/ui/page-association/members
    # /core/model/name/sort-key
    def test_orders_display_names_ignoring_case_and_accents(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Zoé", unique_email("Zoe"))
        add_member(client, association["slug"], "Émile", unique_email("Emile"))
        add_member(client, association["slug"], "bruno", unique_email("Bruno"))

        page = association_page(client, association["slug"])

        names = [
            next(name for name in ("Alice", "Zoé", "Émile", "bruno") if name in line)
            for line in lines(page)
        ]
        assert names == ["Alice", "bruno", "Émile", "Zoé"]

    # /core/ui/page-association/members
    # /core/operations/show-association/shown
    def test_shows_all_its_members_and_only_theirs(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))
        theirs = create_association(other, "Repair Café")
        add_member(other, theirs["slug"], "David", unique_email("David"))

        page = association_page(client, association["slug"])

        assert len(lines(page)) == 2
        # Raw: no member of another association leaks, in an attribute either.
        assert "Zoé" not in page
        assert "David" not in page

    # /core/ui/page-association/member
    def test_escapes_the_display_name(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "<b>Chloé</b>", unique_email("Chloe"))

        page = association_page(client, association["slug"])

        # Raw: the escaping shows only in the markup.
        assert "<b>Chloé</b>" not in page
        assert "&lt;b&gt;Chloé&lt;/b&gt;" in page

    # /core/ui/page-association/member
    # /core/ui/page-association/not-joined
    # /core/ui/page-association/add
    # /core/ui/component-header/home
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        client.cookies.set("language", "fr")

        page = association_page(client, association["slug"])

        assert header_path(page)[0] == "Mes associations"
        assert "responsable" in line_of(page, "Alice").lower()
        assert "bénévole" in line_of(page, "Chloé").lower()
        assert "pas encore connecté·e" in line_of(page, "Chloé")
        assert "Ajouter un membre" in text_of(part(page, "main"))

    # /core/ui/page-sign-in
    # /core/operations/show-association/signed-out
    def test_signed_out_shows_sign_in(self, client: Any, new_client: Callable[[], Any]) -> None:
        association = managed(client)

        response = new_client().get(f"/association/{association['slug']}/association")

        assert response.status_code == 200
        assert heading_of(response.text) == SIGN_IN_TITLE
        # Raw: the association's name leaks nowhere, in an attribute either.
        assert NAME not in response.text


class TestAssociationHeader:
    # /core/ui/component-header/path
    # /core/ui/component-header/home
    # /core/ui/component-header/name
    # /core/ui/page-association/header
    # /core/ui/component-header/menu
    def test_shows_the_path_from_my_associations_to_the_association(self, client: Any) -> None:
        association = managed(client)

        page = association_page(client, association["slug"])

        assert header_path(page) == ["My associations", NAME]
        assert "Alice" in text_of(part(page, "header"))

    # /core/ui/component-header/home
    # /core/ui/component-header/name
    # /core/ui/component-header/home-click
    # /core/ui/component-header/name-click
    def test_the_path_leads_to_my_associations_and_the_association_schedule(
        self, client: Any
    ) -> None:
        association = managed(client)

        page = association_page(client, association["slug"])

        assert header_path_links(page) == {
            "My associations": "/",
            NAME: f"/association/{association['slug']}",
        }

    # /core/ui/component-header/tabs
    # /core/ui/component-header/tabs-click
    def test_shows_the_tabs_of_the_association_with_association_current(self, client: Any) -> None:
        association = managed(client)
        here = f"/association/{association['slug']}"

        page = association_page(client, association["slug"])

        assert header_tabs(page) == [
            ("Schedule", here),
            ("My availability", f"{here}/availability"),
            ("Slots", f"{here}/slots"),
            ("Association", f"{here}/association"),
        ]
        assert current_tabs(page) == ["Association"]

    # /core/ui/component-header/tabs
    def test_a_volunteer_has_the_same_tabs(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, bruno = with_volunteer(client, new_client)

        page = association_page(bruno, association["slug"])

        assert [name for name, _ in header_tabs(page)] == [
            "Schedule",
            "My availability",
            "Slots",
            "Association",
        ]
        assert current_tabs(page) == ["Association"]

    # /core/ui/component-header/path
    def test_the_path_and_tabs_stand_for_the_title(self, client: Any) -> None:
        association = managed(client)

        main = part(association_page(client, association["slug"]), "main")
        shown_in_main = text_of(main)

        assert "Add a member" in shown_in_main
        assert "Association" not in shown_in_main
        assert NAME not in shown_in_main

    # /core/ui/component-header/path
    # /core/ui/component-header/tabs
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any) -> None:
        association = managed(client)
        client.cookies.set("language", "fr")

        page = association_page(client, association["slug"])

        assert header_path(page) == ["Mes associations", NAME]
        assert [name for name, _ in header_tabs(page)] == [
            "Planning",
            "Mes disponibilités",
            "Créneaux",
            "Association",
        ]
        assert current_tabs(page) == ["Association"]


class TestNotJoinedYet:
    # /core/ui/page-association/not-joined
    def test_shows_on_a_member_added_who_has_no_account(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        page = association_page(client, association["slug"])

        assert NOT_JOINED in line_of(page, "Chloé")
        assert NOT_JOINED not in line_of(page, "Alice")

    # /core/ui/page-association/not-joined
    def test_shows_on_a_member_whose_account_is_not_confirmed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        email = unique_email("Bruno")
        add_member(client, association["slug"], "Bruno", email)
        assert send_code(new_client(), email).status_code == 200

        assert NOT_JOINED in line_of(association_page(client, association["slug"]), "Bruno")

    # /core/ui/page-association/not-joined
    # /core/operations/sign-in-by-code/existing
    def test_leaves_once_the_member_signs_in_by_code(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        email = unique_email("Bruno")
        add_member(client, association["slug"], "Bruno", email)
        assert leaves(signs_in_by_code(new_client(), email))

        assert NOT_JOINED not in line_of(association_page(client, association["slug"]), "Bruno")


class TestShowAll:
    # /core/ui/page-association/members
    # /core/ui/page-association/show-all
    @pytest.mark.parametrize(("count", "shows_the_link"), [(5, False), (6, True), (7, True)])
    def test_shows_beyond_5_members(self, client: Any, count: int, shows_the_link: bool) -> None:
        association = managed(client)
        for n in range(count - 1):
            add_member(client, association["slug"], f"Member {n}", unique_email(f"member{n}"))

        main = text_of(part(association_page(client, association["slug"]), "main"))

        assert (f"Show all {count} members" in main) is shows_the_link
        assert ("Show all" in main) is shows_the_link

    # /core/ui/page-association/show-all
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any) -> None:
        association = managed(client)
        for n in range(6):
            add_member(client, association["slug"], f"Member {n}", unique_email(f"member{n}"))
        client.cookies.set("language", "fr")

        assert buttons_named(association_page(client, association["slug"]), "Voir les 7 membres")


class TestAsAManager:
    # /core/ui/page-association/add
    def test_shows_add_a_member(self, client: Any) -> None:
        association = managed(client)

        main = part(association_page(client, association["slug"]), "main")

        assert buttons_named(main, ADD_A_MEMBER)

    # /core/ui/page-association/add-dialog
    # /core/ui/page-association/add-click
    # /core/ui/dialog-add-a-member/title
    # /core/ui/dialog-add-a-member/display-name
    # /core/ui/dialog-add-a-member/email
    # /core/ui/dialog-add-a-member/role
    # /core/ui/dialog-add-a-member/add
    # /common/ui/general/form
    def test_the_add_a_member_dialog_has_its_title_fields_and_buttons(self, client: Any) -> None:
        association = managed(client)

        form = dialog_named(association_page(client, association["slug"]), "Add a member").html

        assert [b.get("aria-label") for b in buttons_named(form, "Close")] == ["Close"]
        assert fields_labelled(form, "Display name")
        assert fields_labelled(form, "Email")
        [role] = fields_labelled(form, "Role")
        options = list(role.elements("option"))
        assert any(o.get("value") == "volunteer" and o.has("selected") for o in options)
        assert any(o.get("value") == "manager" for o in options)
        assert buttons_named(form, "Add member")
        assert buttons_named(form, "Cancel")

    # /common/ui/general/limits
    def test_the_add_a_member_dialog_limits_display_name_and_email(self, client: Any) -> None:
        association = managed(client)

        form = dialog_named(association_page(client, association["slug"]), "Add a member").html

        limits = field_limits(form)
        assert limits["Display name"] == 100
        assert limits["Email"] == 320

    # /core/model/email/long
    def test_an_email_of_320_characters_is_added(self, client: Any) -> None:
        association = managed(client)
        slug = association["slug"]
        email = email_of_length(320)

        add_member(client, slug, "Yann", email)

        assert email in text_of(part(association_page(client, slug), "main"))

    # /core/ui/page-association/edit
    def test_each_member_has_its_edit_icon(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        main = part(association_page(client, association["slug"]), "main")

        assert buttons_named(main, "Edit Chloé")
        assert buttons_named(main, "Edit Alice")

    # /core/ui/page-association/edit
    # /core/ui/component-header/language-change
    def test_the_edit_icon_follows_the_language(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        client.cookies.set("language", "fr")

        main = part(association_page(client, association["slug"]), "main")

        assert buttons_named(main, "Modifier Chloé")


class TestAsAVolunteer:
    # /core/ui/page-association/add
    # /core/ui/page-association/edit
    def test_shows_the_members_and_their_roles_without_add_a_member(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, bruno = with_volunteer(client, new_client)

        page = association_page(bruno, association["slug"])

        assert "manager" in line_of(page, "Alice").lower()
        assert "volunteer" in line_of(page, "Bruno").lower()
        assert "Add a member" not in text_of(page, hidden=True)
        assert "Add member" not in text_of(page, hidden=True)
        assert buttons_named(page, "Edit Alice", hidden=True) == []

    # /core/ui/page-association/edit
    # /core/model/membership/is-manager
    def test_shows_no_edit_dialog(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)

        page = association_page(bruno, association["slug"])

        assert "Bruno" in text_of(part(page, "main"))
        assert buttons_named(page, "Edit Bruno", hidden=True) == []
        assert "Remove from the association" not in text_of(page, hidden=True)
        assert "Remove Alice from the association?" not in text_of(page, hidden=True)

    # /core/ui/page-association/rename
    # /core/ui/page-association/change-slug
    # /core/ui/page-association/delete
    def test_shows_no_association_actions(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)

        page = association_page(bruno, association["slug"])

        assert "Alice" in text_of(part(page, "main"))
        assert "Rename the association" not in text_of(page, hidden=True)
        assert "Change the association identifier" not in text_of(page, hidden=True)
        assert "Delete the association" not in text_of(page, hidden=True)
        assert f"Delete {NAME}?" not in text_of(page, hidden=True)


class TestUnknownAssociation:
    # /core/ui/page-unknown-association/message
    # /core/ui/page-unknown-association/back
    # /core/ui/page-association/show/unknown
    # /core/operations/show-association/unknown
    # /core/ui/page-unknown-association/back-click
    def test_an_unknown_slug_says_so_with_a_way_back_to_my_associations(self, client: Any) -> None:
        sign_up(client, "Alice")

        response = client.get(f"/association/{unique_slug()}/association")

        main = part(response.text, "main")
        assert UNKNOWN in text_of(main)
        assert "/" in [link.get("href") for link in links_named(main, "Back to My associations")]
        assert "Page not found" not in text_of(response.text)

    # /core/ui/page-unknown-association/header
    # /core/ui/component-header/tabs
    def test_the_header_shows_my_associations_alone_without_tabs(self, client: Any) -> None:
        sign_up(client, "Alice")

        page = client.get(f"/association/{unique_slug()}/association").text

        assert header_path(page) == ["My associations"]
        assert header_path_links(page) == {"My associations": "/"}
        assert header_tabs(page) == []

    # /core/ui/page-unknown-association/message
    # /core/operations/show-association/unknown
    def test_an_association_of_others_says_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))

        response = other.get(f"/association/{association['slug']}/association")

        assert UNKNOWN in text_of(response.text)
        # Raw: neither the association's name nor its members leak, in an attribute either.
        assert NAME not in response.text
        assert "Chloé" not in response.text

    # /core/ui/page-unknown-association/status
    def test_answers_200_for_an_unknown_slug_and_an_association_of_others(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))

        for path in (
            f"/association/{unique_slug()}",
            f"/association/{association['slug']}",
            f"/association/{association['slug']}/association",
        ):
            response = other.get(path)
            assert response.status_code == 200, path
            assert UNKNOWN in text_of(response.text), path

    # /core/ui/page-association/show
    # /core/ui/page-association/show/shown
    def test_does_not_show_for_an_association_of_the_user(self, client: Any) -> None:
        association = managed(client)

        page = association_page(client, association["slug"])

        assert UNKNOWN not in text_of(page)
        assert header_path(page) == ["My associations", NAME]

    # /core/ui/page-unknown-association/message
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any) -> None:
        sign_up(client, "Alice")
        client.cookies.set("language", "fr")

        page = client.get(f"/association/{unique_slug()}/association").text

        assert "Cette association n'existe pas ou vous n'en êtes pas membre." in text_of(page)


class TestAddingAMember:
    # /core/ui/dialog-add-a-member/submit
    # /core/ui/dialog-add-a-member/submit/new-user
    # /core/ui/page-association/done
    # /core/ui/page-association/notice
    # /core/operations/add-member/new-user
    def test_shows_the_member_added_and_says_so(self, client: Any) -> None:
        association = managed(client)
        email = unique_email("Chloe")

        text = shown_text(add_on_screen(client, association["slug"], "Chloé", email))

        assert "Chloé added." in text
        assert email in text
        page = association_page(client, association["slug"])
        assert email in line_of(page, "Chloé")
        assert "volunteer" in line_of(page, "Chloé").lower()

    # /core/operations/add-member/new-user
    def test_can_add_a_manager(self, client: Any) -> None:
        association = managed(client)

        shown_text(
            add_on_screen(client, association["slug"], "Zoé", unique_email("Zoe"), "manager")
        )

        assert "manager" in line_of(association_page(client, association["slug"]), "Zoé").lower()

    # /core/operations/add-member/new-user
    # /core/operations/look-up-email/no-password
    def test_otherwise_a_new_user_without_a_password_is_created(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        email = unique_email("Chloe")
        shown_text(add_on_screen(client, association["slug"], "Chloé", email))

        response = look_up_email(new_client(), email)

        assert f"We are sending a 6-digit code to {email}." in shown_text(response)

    # /core/operations/add-member/existing-user
    # /core/ui/dialog-add-a-member/submit/existing-user
    # /core/model/email/normal-email
    def test_an_existing_user_keeps_their_display_name(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        email = unique_email("Bruno")
        bruno = new_client()
        sign_up(bruno, "Bruno", email)

        text = shown_text(add_on_screen(client, association["slug"], "Someone else", email.upper()))

        assert "Someone else added." in text
        page = association_page(client, association["slug"])
        assert email in line_of(page, "Someone else")
        assert NOT_JOINED not in line_of(page, "Someone else")
        assert signed_in_as(bruno) == "Bruno"

    # /core/operations/add-member/existing-user
    def test_a_user_added_to_two_associations_is_one_user(self, client: Any) -> None:
        sign_up(client, "Alice")
        first = create_association(client, NAME)
        second = create_association(client, "Repair Café Belleville")
        email = unique_email("Chloe")
        shown_text(add_on_screen(client, first["slug"], "Chloé", email))

        shown_text(add_on_screen(client, second["slug"], "Chloé B.", email))

        assert email in line_of(association_page(client, first["slug"]), "Chloé")
        assert email in line_of(association_page(client, second["slug"]), "Chloé B.")
        assert (
            run_sql("SELECT count(*) FROM user_account WHERE email = :token", token=email.lower())
            == 1
        )

    # /core/ui/dialog-add-a-member/submit/already
    # /core/operations/add-member/already
    # /core/model/core/membership-single
    # /core/ui/dialog-add-a-member/error
    def test_an_existing_member_says_so_and_changes_nothing(self, client: Any) -> None:
        association = managed(client)
        email = unique_email("Chloe")
        add_member(client, association["slug"], "Chloé", email)

        text = shown_text(add_on_screen(client, association["slug"], "Chloé", email, "manager"))

        assert "Chloé is already a member." in text
        assert "added." not in text
        assert member_count(client, association) == 2
        assert (
            "volunteer" in line_of(association_page(client, association["slug"]), "Chloé").lower()
        )

    # /core/ui/dialog-add-a-member/submit/new-user
    # /core/ui/dialog-add-a-member/submit/already
    # /core/ui/component-header/language-change
    def test_messages_follow_the_language(self, client: Any) -> None:
        association = managed(client)
        email = unique_email("Chloe")
        client.cookies.set("language", "fr")

        slug = association["slug"]

        assert "Chloé ajouté·e." in shown_text(add_on_screen(client, slug, "Chloé", email))
        assert "Chloé est déjà membre." in shown_text(add_on_screen(client, slug, "Chloé", email))

    # /common/api-server/general/malformed
    @pytest.mark.parametrize(
        "body",
        [
            {"email": "missing-name@example.org", "role": "volunteer"},
            {"displayName": "", "email": "empty-name@example.org", "role": "volunteer"},
            {"displayName": "Chloé", "role": "volunteer"},
            {"displayName": "Chloé", "email": "not-an-email", "role": "volunteer"},
            {"displayName": "Chloé", "email": "bad-role@example.org", "role": "president"},
            {"displayName": "Chloé", "email": "no-role@example.org"},
        ],
    )
    def test_a_missing_or_invalid_field_shows_the_generic_error_and_adds_no_one(
        self, client: Any, body: dict[str, str]
    ) -> None:
        association = managed(client)

        text = shown_text(
            client.post(f"/association/{association['slug']}/association/members", json=body)
        )

        assert GENERIC in text
        assert "added." not in text
        assert member_count(client, association) == 1

    # /core/operations/add-member/manager
    # /core/ui/general/manager
    def test_a_volunteer_adds_no_one(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)

        response = add_on_screen(bruno, association["slug"], "Chloé", unique_email("Chloe"))

        assert GENERIC in shown_text(response)
        assert "Chloé added." not in shown_text(response)
        assert member_count(client, association) == 2

    # /core/operations/add-member/manager
    def test_a_non_member_adds_no_one(self, client: Any, new_client: Callable[[], Any]) -> None:
        association = managed(client)
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))

        response = add_on_screen(other, association["slug"], "Chloé", unique_email("Chloe"))

        assert "Chloé added." not in shown_text(response)
        assert member_count(client, association) == 1


class TestChangingTheRole:
    # /core/ui/dialog-member/submit/changed
    # /core/operations/change-role/changed
    # /core/ui/dialog-member/submit
    def test_another_role_changes_it_and_says_so(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        chloe = user_id(client, association, "Chloé")

        text = shown_text(change_role(client, association["slug"], chloe, "manager"))

        assert "Chloé is now manager." in text
        assert "manager" in role_of(client, association, "Chloé")

    # /core/ui/dialog-member/submit/changed
    # /core/ui/page-association/show
    def test_the_list_shows_the_new_role_at_once(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        chloe = user_id(client, association, "Chloé")

        response = change_role(client, association["slug"], chloe, "manager")
        text = shown_text(response)

        listed = lines_of(patched(response))
        assert any("Chloé" in line and "manager" in line.lower() for line in listed), text

    # /core/ui/dialog-member/submit/changed
    # /core/operations/change-role/changed
    def test_a_manager_becomes_volunteer_when_another_manager_remains(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Zoé", unique_email("Zoe"), "manager")
        zoe = user_id(client, association, "Zoé")

        text = shown_text(change_role(client, association["slug"], zoe, "volunteer"))

        assert "Zoé is now volunteer." in text
        assert "volunteer" in role_of(client, association, "Zoé")

    # /core/ui/dialog-member/submit/changed
    # /core/operations/change-role/changed
    # /core/ui/page-association/current
    def test_a_manager_may_demote_themself_when_another_manager_remains(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Zoé", unique_email("Zoe"), "manager")
        alice = user_id(client, association, "Alice")

        text = shown_text(change_role(client, association["slug"], alice, "volunteer"))

        assert "Alice is now volunteer." in text
        assert "Add a member" not in text_of(
            association_page(client, association["slug"]), hidden=True
        )

    # /core/operations/change-role/changed
    # /core/ui/page-association/current
    # /core/model/membership/is-manager
    def test_the_member_promoted_can_manage_the_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, bruno = with_volunteer(client, new_client)

        member = user_id(client, association, "Bruno")
        shown_text(change_role(client, association["slug"], member, "manager"))

        assert buttons_named(association_page(bruno, association["slug"]), ADD_A_MEMBER)

    # /core/ui/dialog-member/submit/changed
    # /core/operations/change-role/changed
    def test_the_same_role_answers_as_a_success_and_changes_nothing(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        chloe = user_id(client, association, "Chloé")

        text = shown_text(change_role(client, association["slug"], chloe, "volunteer"))

        assert "Chloé is now volunteer." in text
        assert "volunteer" in role_of(client, association, "Chloé")
        assert "manager" in role_of(client, association, "Alice")

    # /core/ui/dialog-member/submit/last-manager
    # /core/operations/change-role/last-manager
    # /core/model/core/manager
    # /core/ui/dialog-member/error
    def test_demoting_the_last_manager_says_so_and_changes_nothing(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        alice = user_id(client, association, "Alice")

        text = shown_text(change_role(client, association["slug"], alice, "volunteer"))

        assert LAST_MANAGER in text
        assert "is now" not in text
        assert "manager" in role_of(client, association, "Alice")

    # /core/ui/dialog-member/submit/changed
    # /core/ui/dialog-member/submit/last-manager
    # /core/ui/component-header/language-change
    def test_messages_follow_the_language(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        chloe = user_id(client, association, "Chloé")
        alice = user_id(client, association, "Alice")
        client.cookies.set("language", "fr")
        slug = association["slug"]

        promoted = shown_text(change_role(client, slug, chloe, "manager"))
        assert "Chloé est maintenant responsable." in promoted
        shown_text(change_role(client, slug, chloe, "volunteer"))
        assert "Une association garde au moins un responsable." in shown_text(
            change_role(client, slug, alice, "volunteer")
        )

    # /common/api-server/general/malformed
    @pytest.mark.parametrize("body", [{}, {"role": ""}, {"role": "president"}])
    def test_a_missing_or_invalid_role_shows_the_generic_error_and_changes_nothing(
        self, client: Any, body: dict[str, str]
    ) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        chloe = user_id(client, association, "Chloé")

        path = f"/association/{association['slug']}/association/members/{chloe}/role"
        text = shown_text(client.post(path, json=body))

        assert GENERIC in text
        assert "volunteer" in role_of(client, association, "Chloé")

    # /core/ui/general/not-member
    # /core/operations/change-role/not-member
    def test_a_user_who_is_not_a_member_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        zoe = sign_up(new_client(), "Zoé", unique_email("Zoe"))

        for user_id in (zoe["id"], UNKNOWN_ID):
            text = shown_text(change_role(client, association["slug"], user_id, "manager"))
            assert GENERIC in text

        assert "Zoé" not in text_of(association_page(client, association["slug"]), hidden=True)

    # /core/operations/change-role/manager
    # /core/ui/general/manager
    def test_a_volunteer_changes_no_role(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)

        member = user_id(client, association, "Bruno")
        response = change_role(bruno, association["slug"], member, "manager")

        assert GENERIC in shown_text(response)
        assert "is now" not in shown_text(response)
        assert "volunteer" in role_of(client, association, "Bruno")

    # /core/operations/change-role/manager
    def test_a_non_member_changes_no_role(self, client: Any, new_client: Callable[[], Any]) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))

        member = user_id(client, association, "Chloé")
        response = change_role(other, association["slug"], member, "manager")

        assert "is now" not in shown_text(response)
        assert "volunteer" in role_of(client, association, "Chloé")


class TestRemovingAMember:
    # /core/ui/dialog-remove-a-member/confirm-click/removed
    # /core/operations/remove-member/removed
    # /core/ui/dialog-remove-a-member/confirm-click
    def test_removes_the_member_and_says_so(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, bruno = with_volunteer(client, new_client)

        member = user_id(client, association, "Bruno")
        text = shown_text(remove_member(client, association["slug"], member))

        assert "Bruno is removed." in text
        assert "Bruno" not in text_of(part(association_page(client, association["slug"]), "main"))
        page = bruno.get(f"/association/{association['slug']}/association")
        assert UNKNOWN in text_of(page.text)
        # Raw: the association leaks nowhere to its former member, in an attribute either.
        assert association["name"] not in bruno.get("/").text

    # /core/ui/dialog-remove-a-member/confirm-click/removed
    # /core/ui/page-association/show
    def test_the_list_leaves_out_the_member_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, _ = with_volunteer(client, new_client)

        member = user_id(client, association, "Bruno")
        response = remove_member(client, association["slug"], member)
        text = shown_text(response)

        listed = lines_of(patched(response))
        assert any("Alice" in line for line in listed), text
        assert not any("Bruno" in line for line in listed)

    # /core/operations/remove-member/removed
    # /core/operations/add-member/existing-user
    def test_the_user_can_be_added_again(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)
        email = email_of(client, association, "Bruno")
        shown_text(
            remove_member(client, association["slug"], user_id(client, association, "Bruno"))
        )

        text = shown_text(add_on_screen(client, association["slug"], "Bruno", email))

        assert "Bruno added." in text
        assert UNKNOWN not in text_of(association_page(bruno, association["slug"]))

    # /core/ui/dialog-remove-a-member/confirm-click/removed
    # /core/operations/remove-member/removed
    def test_a_manager_removes_another_manager(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Zoé", unique_email("Zoe"), "manager")

        member = user_id(client, association, "Zoé")
        text = shown_text(remove_member(client, association["slug"], member))

        assert "Zoé is removed." in text
        assert "Zoé" not in text_of(association_page(client, association["slug"]), hidden=True)

    # /core/ui/dialog-remove-a-member/confirm-click/last-manager
    # /core/operations/remove-member/last-manager
    # /core/model/core/manager
    def test_removing_the_last_manager_says_so_and_changes_nothing(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        member = user_id(client, association, "Alice")
        text = shown_text(remove_member(client, association["slug"], member))

        assert LAST_MANAGER in text
        assert "is removed." not in text
        assert "manager" in role_of(client, association, "Alice")

    # /core/ui/dialog-remove-a-member/confirm-click/last-manager
    # /core/operations/remove-member/last-manager
    def test_the_only_member_cannot_remove_themself(self, client: Any) -> None:
        association = managed(client)

        member = user_id(client, association, "Alice")
        response = remove_member(client, association["slug"], member)

        assert LAST_MANAGER in shown_text(response)
        assert not leaves(response)
        assert "manager" in role_of(client, association, "Alice")

    # /core/ui/dialog-remove-a-member/confirm-click/left
    # /core/operations/remove-member/left
    def test_a_manager_who_removes_themself_is_led_to_my_associations(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Zoé", unique_email("Zoe"), "manager")

        member = user_id(client, association, "Alice")
        response = remove_member(client, association["slug"], member)

        assert redirect_of(response) == "/", response.text
        page = client.get(f"/association/{association['slug']}/association").text
        assert UNKNOWN in text_of(page)

    # /core/ui/dialog-member/remove-dialog
    # /core/ui/dialog-remove-a-member/question
    def test_the_confirmation_asks_with_the_member_name(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        page = association_page(client, association["slug"])

        assert dialogs_named(
            page, "Remove Chloé from the association? Their upcoming registrations are cancelled."
        )

    # /core/ui/dialog-remove-a-member/confirm-click/removed
    # /core/ui/dialog-remove-a-member/confirm-click/last-manager
    # /core/ui/component-header/language-change
    def test_messages_follow_the_language(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        alice = user_id(client, association, "Alice")
        chloe = user_id(client, association, "Chloé")
        client.cookies.set("language", "fr")
        slug = association["slug"]

        assert "Une association garde au moins un responsable." in shown_text(
            remove_member(client, slug, alice)
        )
        assert "Chloé est retiré·e." in shown_text(remove_member(client, slug, chloe))

    # /core/ui/general/not-member
    # /core/operations/remove-member/not-member
    def test_a_user_who_is_not_a_member_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        zoe = sign_up(new_client(), "Zoé", unique_email("Zoe"))

        for user_id in (zoe["id"], UNKNOWN_ID):
            text = shown_text(remove_member(client, association["slug"], user_id))
            assert GENERIC in text
            assert "is removed." not in text

    # /core/operations/remove-member/manager
    # /core/ui/general/manager
    def test_a_volunteer_removes_no_one(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)

        response = remove_member(bruno, association["slug"], user_id(client, association, "Bruno"))

        assert GENERIC in shown_text(response)
        assert "is removed." not in shown_text(response)
        assert member_count(client, association) == 2

    # /core/operations/remove-member/manager
    def test_a_non_member_removes_no_one(self, client: Any, new_client: Callable[[], Any]) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))

        response = remove_member(other, association["slug"], user_id(client, association, "Chloé"))

        assert "is removed." not in shown_text(response)
        assert member_count(client, association) == 2


def invitation_subject(name: str = NAME, language: str = "en") -> str:
    return {
        "en": f"{name}: your volunteer schedule",
        "fr": f"{name} : votre planning de bénévoles",
    }[language]


def assert_invitation_link(link: str, slug: str, email: str) -> None:
    """The link of an invitation leads to `/association/<slug>?email=<email>`."""
    url = urlsplit(link)
    assert url.path == f"/association/{slug}"
    assert parse_qs(url.query) == {"email": [email]}


class TestInvitationDialog:
    # /core/ui/dialog-member/invite
    # /core/ui/dialog-member/invite-dialog
    # /core/ui/dialog-member/invite-click
    # /core/ui/dialog-invite-a-member/question
    # /core/ui/dialog-invite-a-member/confirm
    def test_the_edit_dialog_offers_send_an_invitation_with_its_confirmation(
        self, client: Any
    ) -> None:
        association, _, _ = with_member(client)

        page = association_page(client, association["slug"])

        edit = dialog_named(page, "Chloé")
        assert buttons_named(edit.html, "Send an invitation")
        confirmation = dialog_named(page, f"Send Chloé an invitation to {NAME} by email?")
        assert buttons_named(confirmation.html, "Send")

    # /core/ui/dialog-member/invite
    def test_the_edit_dialog_offers_no_sign_in_link(self, client: Any) -> None:
        association, _, _ = with_member(client)

        edit = dialog_named(association_page(client, association["slug"]), "Chloé")

        assert "Send an invitation" in edit.text
        assert "link" not in edit.text.lower()

    # /core/ui/dialog-member/invite
    # /core/ui/dialog-invite-a-member/question
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any) -> None:
        association, _, _ = with_member(client)
        client.cookies.set("language", "fr")

        page = association_page(client, association["slug"])

        edit = dialog_named(page, "Chloé")
        assert buttons_named(edit.html, "Envoyer une invitation")
        assert dialogs_named(page, f"Envoyer à Chloé une invitation à {NAME} par e-mail ?")

    # /core/ui/page-association/edit
    def test_a_volunteer_sees_none(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)

        page = association_page(bruno, association["slug"])

        assert "Alice" in text_of(part(page, "main"))
        assert "Send an invitation" not in text_of(page, hidden=True)
        assert "an invitation to" not in text_of(page, hidden=True)


class TestSendingAnInvitation:
    # /core/ui/dialog-invite-a-member/confirm-click/sent
    # /core/operations/send-invitation/sent
    # /core/ui/dialog-invite-a-member/confirm-click
    # /core/outbound/invitation/email
    # /core/outbound/invitation/accepted
    @pytest.mark.usefixtures("real_smtp")
    def test_sends_the_invitation_and_says_so(self, client: Any) -> None:
        association, chloe, email = with_member(client)

        text = shown_text(send_invitation(client, association["slug"], chloe))

        assert "We are sending Chloé an invitation." in text
        sent = mailpit_email(email)
        assert sent["Subject"] == invitation_subject()
        assert NAME in sent["Text"]
        assert_invitation_link(link_in(sent["Text"]), association["slug"], email)

    # /core/operations/send-invitation/sent
    # /core/ui/page-sign-in
    def test_the_link_opens_sign_in_at_the_association_signed_out(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, chloe, email = with_member(client)
        shown_text(send_invitation(client, association["slug"], chloe))
        url = urlsplit(latest_invitation_link(email))
        browser = new_client()

        response = browser.get(f"{url.path}?{url.query}")

        assert response.status_code == 200
        assert heading_of(response.text) == SIGN_IN_TITLE
        assert signed_in_as(browser) is None

    # /core/operations/send-invitation/sent
    # /core/outbound/invitation/email
    def test_the_link_of_a_renamed_association_takes_its_name_and_slug(self, client: Any) -> None:
        association, chloe, email = with_member(client)
        new_slug = unique_slug()
        shown_text(rename_association(client, association["slug"], NEW_NAME))
        shown_text(change_identifier(client, association["slug"], new_slug))

        shown_text(send_invitation(client, new_slug, chloe))

        assert latest_email(email)["Subject"] == invitation_subject(NEW_NAME)
        assert_invitation_link(latest_invitation_link(email), new_slug, email)

    # /core/ui/dialog-invite-a-member/confirm-click/sent
    # /core/operations/send-invitation/sent
    # /common/ui/general/language
    # /core/outbound/general/language
    # /core/outbound/invitation/email
    def test_the_email_and_the_message_follow_the_managers_language(self, client: Any) -> None:
        association, chloe, email = with_member(client)

        response = send_invitation(
            client,
            association["slug"],
            chloe,
            headers={"Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8"},
        )

        shown = shown_text(response)
        assert "Chloé" in shown
        assert "invitation" in shown
        assert "We are sending" not in shown
        assert latest_email(email)["Subject"] == invitation_subject(language="fr")

    # /core/operations/send-invitation/sent
    # /core/ui/component-header/language-change
    def test_the_managers_language_cookie_wins_over_their_browser(self, client: Any) -> None:
        association, chloe, email = with_member(client)
        client.cookies.set("language", "fr")

        send_invitation(client, association["slug"], chloe, headers={"Accept-Language": "en"})

        assert latest_email(email)["Subject"] == invitation_subject(language="fr")

    # /core/operations/send-invitation/sent
    def test_sending_again_sends_another_invitation(self, client: Any) -> None:
        association, chloe, email = with_member(client)
        shown_text(send_invitation(client, association["slug"], chloe))

        text = shown_text(send_invitation(client, association["slug"], chloe))

        assert "We are sending Chloé an invitation." in text
        assert email_count(email) == 2

    # /core/ui/dialog-invite-a-member/confirm-click/sent
    # /core/operations/send-invitation/sent
    def test_a_manager_invites_themself(self, client: Any) -> None:
        association, _, _ = with_member(client)
        alice = user_id(client, association, "Alice")
        alice_email = email_of(client, association, "Alice")
        before = email_count(alice_email)

        text = shown_text(send_invitation(client, association["slug"], alice))

        assert "We are sending Alice an invitation." in text
        assert email_count(alice_email) == before + 1
        assert latest_email(alice_email)["Subject"] == invitation_subject()

    # /core/operations/send-invitation/sent
    def test_a_member_with_a_password_is_invited_too(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, _ = with_volunteer(client, new_client)
        bruno = user_id(client, association, "Bruno")
        bruno_email = email_of(client, association, "Bruno")

        text = shown_text(send_invitation(client, association["slug"], bruno))

        assert "We are sending Bruno an invitation." in text
        link = latest_invitation_link(bruno_email)
        assert_invitation_link(link, association["slug"], bruno_email)

    # /core/ui/dialog-invite-a-member/confirm-click/sent
    # /core/operations/send-invitation/sent
    def test_an_invitation_whose_email_fails_answers_as_sent(
        self, client: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        association, chloe, email = with_member(client)
        break_the_mailer(monkeypatch)

        text = shown_text(send_invitation(client, association["slug"], chloe))

        assert "We are sending Chloé an invitation." in text
        monkeypatch.undo()
        assert no_email_sent(email)

    # /core/ui/general/not-member
    # /core/operations/send-invitation/not-member
    def test_a_user_who_is_not_a_member_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        email = unique_email("Zoe")
        zoe = sign_up(new_client(), "Zoé", email)
        before = email_count(email)

        for user_id in (zoe["id"], UNKNOWN_ID):
            text = shown_text(send_invitation(client, association["slug"], user_id))
            assert GENERIC in text
            assert "invitation" not in text

        assert no_email_sent(email, already=before)

    # /core/operations/send-invitation/manager
    # /core/ui/general/manager
    def test_a_volunteer_sends_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)
        chloe_email = unique_email("Chloe")
        add_member(client, association["slug"], "Chloé", chloe_email)

        response = send_invitation(
            bruno, association["slug"], user_id(client, association, "Chloé")
        )

        assert GENERIC in shown_text(response)
        assert "invitation" not in shown_text(response)
        assert no_email_sent(chloe_email)

    # /core/operations/send-invitation/manager
    def test_a_non_member_sends_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, chloe, email = with_member(client)
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))

        response = send_invitation(other, association["slug"], chloe)

        assert GENERIC in shown_text(response)
        assert "invitation" not in shown_text(response)
        assert no_email_sent(email)


def name_of(client: Any, association: dict[str, Any]) -> str:
    """The association's name, read from the database by its id, which no change alters."""
    return str(run_sql("SELECT name FROM association WHERE id = :id", id=association["id"]))


def slug_of(client: Any, association: dict[str, Any]) -> str:
    """The association's slug, read from the database by its id, which no change alters."""
    return str(run_sql("SELECT slug FROM association WHERE id = :id", id=association["id"]))


def email_of(client: Any, association: dict[str, Any], display_name: str) -> str:
    """The email of the member `display_name`, read from the database."""
    return _of_member("email", association, display_name)


def promoted(client: Any, association: dict[str, Any], display_name: str) -> None:
    """Alice makes `display_name` a manager."""
    member = user_id(client, association, display_name)
    assert "is now manager." in shown_text(
        change_role(client, association["slug"], member, "manager")
    )


def other_user(new_client: Callable[[], Any]) -> Any:
    """Zoé, signed in on her own client, who is not a member."""
    other = new_client()
    sign_up(other, "Zoé", unique_email("Zoe"))
    return other


class TestAssociationActions:
    # /core/ui/page-association/rename
    # /core/ui/page-association/change-slug
    # /core/ui/page-association/delete
    def test_a_manager_sees_the_three_actions(self, client: Any) -> None:
        association = managed(client)

        main = part(association_page(client, association["slug"]), "main")

        assert buttons_named(main, "Rename the association")
        assert buttons_named(main, "Change the association identifier")
        assert buttons_named(main, "Delete the association")

    # /core/ui/page-association/rename-dialog
    # /core/ui/page-association/rename-click
    # /core/ui/dialog-rename-the-association/title
    # /core/ui/dialog-rename-the-association/name
    def test_rename_the_association_opens_its_dialog(self, client: Any) -> None:
        association = managed(client)

        dialog = dialog_named(
            association_page(client, association["slug"]), "Rename the association"
        )

        assert fields_labelled(dialog.html, "Name")

    # /common/ui/general/limits
    def test_the_rename_dialog_limits_name_to_100_characters(self, client: Any) -> None:
        association = managed(client)

        dialog = dialog_named(
            association_page(client, association["slug"]), "Rename the association"
        )

        assert field_limits(dialog.html)["Name"] == 100

    # /core/ui/page-association/slug-dialog
    # /core/ui/page-association/change-slug-click
    # /core/ui/dialog-change-the-association-identifier/title
    # /core/ui/dialog-change-the-association-identifier/slug
    def test_change_the_association_identifier_opens_its_dialog(self, client: Any) -> None:
        association = managed(client)

        page = association_page(client, association["slug"])

        dialog = dialog_named(page, "Change the association identifier")
        assert fields_labelled(dialog.html, "Association identifier")
        assert "/association/" in dialog.text

    # /core/ui/page-association/delete-dialog
    # /core/ui/page-association/delete-click
    # /core/ui/dialog-delete-the-association/question
    # /core/ui/dialog-delete-the-association/typed
    # /core/ui/dialog-delete-the-association/confirm
    def test_delete_the_association_asks_with_its_name(self, client: Any) -> None:
        association = managed(client)

        dialog = dialog_named(association_page(client, association["slug"]), CONFIRM_DELETE)

        assert "Type the association's name to confirm" in dialog.text
        assert buttons_named(dialog.html, "Delete")

    # /core/ui/page-association/rename
    # /core/ui/page-association/change-slug
    # /core/ui/page-association/delete
    # /core/ui/dialog-delete-the-association/question
    # /core/ui/component-header/language-change
    def test_follow_the_language(self, client: Any) -> None:
        association = managed(client)
        client.cookies.set("language", "fr")

        page = association_page(client, association["slug"])

        main = text_of(part(page, "main"))
        assert "Renommer l'association" in main
        assert "Modifier l'identifiant de l'association" in main
        assert "Supprimer l'association" in main
        dialog = dialog_named(page, CONFIRM_DELETE_FR)
        assert "Saisissez le nom de l'association pour confirmer" in dialog.text


class TestRenamingTheAssociation:
    # /core/ui/dialog-rename-the-association/submit
    # /core/ui/dialog-rename-the-association/submit/changed
    # /core/operations/update-association/renamed
    # /core/operations/update-association/changed
    def test_another_name_changes_it_and_says_so(self, client: Any) -> None:
        association = managed(client)

        text = shown_text(rename_association(client, association["slug"], NEW_NAME))

        assert f"The association is now {NEW_NAME}." in text
        assert name_of(client, association) == NEW_NAME
        assert NEW_NAME in text_of(part(association_page(client, association["slug"]), "header"))
        assert NEW_NAME in names_listed(client)

    # /core/ui/dialog-rename-the-association/submit/changed
    # /core/ui/page-association/show
    # /core/ui/component-header/name
    def test_updates_the_header_at_once(self, client: Any) -> None:
        association = managed(client)

        response = rename_association(client, association["slug"], NEW_NAME)

        links = links_named(patched(response), NEW_NAME)
        assert f"/association/{association['slug']}" in [link.get("href") for link in links]

    # /core/ui/page-association/show
    # /core/ui/page-association/show/shown
    # /core/ui/dialog-invite-a-member/question
    # /core/ui/dialog-my-name-here/title
    def test_shows_the_members_and_the_new_name_in_their_dialogs_at_once(self, client: Any) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

        response = rename_association(client, association["slug"], NEW_NAME)

        assert any("Chloé" in line for line in lines_of(patched(response)))
        assert dialogs_named(patched(response), f"Send Chloé an invitation to {NEW_NAME} by email?")
        assert dialogs_named(patched(response), f"My name in {NEW_NAME}")

    # /core/operations/update-association/renamed
    def test_the_slug_stays_unchanged(self, client: Any) -> None:
        association = managed(client)

        shown_text(rename_association(client, association["slug"], NEW_NAME))

        assert slug_of(client, association) == association["slug"]
        assert UNKNOWN not in text_of(association_page(client, association["slug"]))

    # /core/ui/dialog-rename-the-association/submit/changed
    def test_the_same_name_answers_as_a_success_and_changes_nothing(self, client: Any) -> None:
        association = managed(client)

        text = shown_text(rename_association(client, association["slug"], NAME))

        assert f"The association is now {NAME}." in text
        assert name_of(client, association) == NAME

    # /core/ui/dialog-rename-the-association/submit/changed
    def test_the_same_name_between_spaces_changes_nothing(self, client: Any) -> None:
        association = managed(client)

        text = shown_text(rename_association(client, association["slug"], f" \t{NAME}\n "))

        assert f"The association is now {NAME}." in text
        page = association_page(client, association["slug"])
        field = next(dialog_named(page, "Rename the association").elements("input", hidden=True))
        assert field.get("value") == NAME

    # /core/ui/dialog-rename-the-association/submit/changed
    def test_another_name_between_spaces_says_the_name_as_stored(self, client: Any) -> None:
        association = managed(client)

        text = shown_text(rename_association(client, association["slug"], f" \t{NEW_NAME}\n "))

        assert f"The association is now {NEW_NAME}." in text

    # /core/ui/dialog-rename-the-association/submit/changed
    # /core/operations/update-association/renamed
    def test_accepts_the_name_of_another_association(self, client: Any) -> None:
        association = managed(client)
        create_association(client, NEW_NAME)

        text = shown_text(rename_association(client, association["slug"], NEW_NAME))

        assert f"The association is now {NEW_NAME}." in text
        assert name_of(client, association) == NEW_NAME

    # /core/ui/dialog-rename-the-association/submit/changed
    def test_escapes_the_name(self, client: Any) -> None:
        association = managed(client)

        response = rename_association(client, association["slug"], "<b>Jardin</b>")

        # Raw: the escaping shows only in the markup.
        assert "<b>Jardin</b>" not in response.text
        assert "<b>Jardin</b>" not in association_page(client, association["slug"])

    # /core/operations/update-association/renamed
    def test_by_any_manager(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)
        promoted(client, association, "Bruno")

        shown_text(rename_association(bruno, association["slug"], NEW_NAME))

        assert name_of(client, association) == NEW_NAME

    # /core/operations/update-association/changed
    def test_the_members_are_not_told(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, _ = with_volunteer(client, new_client)
        email = email_of(client, association, "Bruno")
        before = email_count(email)

        shown_text(rename_association(client, association["slug"], NEW_NAME))

        assert no_email_sent(email, already=before)

    # /core/ui/dialog-rename-the-association/submit/changed
    # /core/ui/component-header/language-change
    def test_the_message_follows_the_language(self, client: Any) -> None:
        association = managed(client)
        client.cookies.set("language", "fr")

        text = shown_text(rename_association(client, association["slug"], NEW_NAME))

        assert f"L'association s'appelle désormais {NEW_NAME}." in text

    # /common/api-server/general/malformed
    # /core/model/name/trimmed
    @pytest.mark.parametrize("body", [{}, {"name": ""}, {"name": " \t\n "}])
    def test_a_missing_or_blank_name_shows_the_generic_error_and_changes_nothing(
        self, client: Any, body: dict[str, str]
    ) -> None:
        association = managed(client)

        text = shown_text(client.post(f"/association/{association['slug']}/rename", json=body))

        assert GENERIC in text
        assert name_of(client, association) == NAME

    # /core/operations/update-association/manager
    # /core/ui/general/manager
    def test_a_volunteer_renames_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)

        response = rename_association(bruno, association["slug"], NEW_NAME)

        assert GENERIC in shown_text(response)
        assert "is now" not in shown_text(response)
        assert name_of(client, association) == NAME

    # /core/operations/update-association/manager
    def test_a_non_member_renames_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        association = managed(client)

        response = rename_association(other_user(new_client), association["slug"], NEW_NAME)

        assert "is now" not in shown_text(response)
        assert name_of(client, association) == NAME


class TestChangingTheIdentifier:
    # /core/ui/dialog-change-the-association-identifier/submit/changed
    # /core/operations/update-association/new-slug
    # /core/ui/dialog-change-the-association-identifier/submit
    def test_another_slug_changes_it_and_leads_to_its_new_url(self, client: Any) -> None:
        association = managed(client)
        slug = unique_slug()

        response = change_identifier(client, association["slug"], slug)

        assert redirect_of(response) == f"/association/{slug}/association", response.text
        assert slug_of(client, association) == slug
        assert NAME in text_of(part(association_page(client, slug), "header"))

    # /core/model/slug/format
    # /core/operations/update-association/new-slug
    def test_accepts_a_slug_of_50_characters(self, client: Any) -> None:
        association = managed(client)
        slug = unique_slug().ljust(50, "x")

        shown_text(change_identifier(client, association["slug"], slug))

        assert slug_of(client, association) == slug

    # /core/operations/update-association/new-slug
    # /core/ui/page-unknown-association/message
    def test_the_former_slug_no_longer_leads_to_the_association(self, client: Any) -> None:
        association = managed(client)

        shown_text(change_identifier(client, association["slug"], unique_slug()))

        page = client.get(f"/association/{association['slug']}/association").text
        assert UNKNOWN in text_of(page)

    # /core/operations/update-association/new-slug
    def test_another_association_can_take_the_former_slug(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association = managed(client)
        shown_text(change_identifier(client, association["slug"], unique_slug()))
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))

        theirs = create_association(other, "Repair Café", association["slug"])

        assert "Repair Café" in text_of(part(association_page(other, theirs["slug"]), "header"))

    # /core/ui/dialog-change-the-association-identifier/submit/changed
    # /core/operations/update-association/changed
    def test_the_same_slug_changes_nothing_and_leads_to_the_page_again(self, client: Any) -> None:
        association = managed(client)

        response = change_identifier(client, association["slug"], association["slug"])

        assert redirect_of(response) == f"/association/{association['slug']}/association"
        assert slug_of(client, association) == association["slug"]

    # /core/ui/dialog-change-the-association-identifier/submit/slug
    # /core/model/slug/format
    @pytest.mark.parametrize(
        "slug", ["Jardin", "jardin lilas", "jardin_lilas", "-jardin", "jardin-", "jardín", "a" * 51]
    )
    def test_a_malformed_slug_shows_its_message(self, client: Any, slug: str) -> None:
        association = managed(client)

        response = change_identifier(client, association["slug"], slug)

        assert MALFORMED_SLUG in shown_text(response)
        assert not leaves(response)
        assert slug_of(client, association) == association["slug"]

    # /core/ui/dialog-change-the-association-identifier/submit/taken
    # /core/operations/update-association/taken
    def test_a_slug_taken_by_another_association_shows_its_message(self, client: Any) -> None:
        association = managed(client)
        other = create_association(client, "Repair Café", unique_slug())

        text = shown_text(change_identifier(client, association["slug"], other["slug"]))

        assert TAKEN_SLUG in text
        assert slug_of(client, association) == association["slug"]

    # /core/ui/dialog-change-the-association-identifier/submit/taken
    # /core/operations/update-association/taken
    def test_the_slug_new_shows_the_taken_message(self, client: Any) -> None:
        association = managed(client)

        text = shown_text(change_identifier(client, association["slug"], "new"))

        assert TAKEN_SLUG in text
        assert slug_of(client, association) == association["slug"]

    # /core/ui/dialog-change-the-association-identifier/submit/slug
    # /core/ui/dialog-change-the-association-identifier/submit/taken
    # /core/ui/component-header/language-change
    def test_messages_follow_the_language(self, client: Any) -> None:
        association = managed(client)
        other = create_association(client, "Repair Café", unique_slug())
        client.cookies.set("language", "fr")
        slug = association["slug"]

        assert "Utilisez uniquement des lettres minuscules" in shown_text(
            change_identifier(client, slug, "Jardin")
        )
        assert "Cet identifiant d'association est déjà pris." in shown_text(
            change_identifier(client, slug, other["slug"])
        )

    # /common/api-server/general/malformed
    def test_a_missing_slug_shows_the_generic_error(self, client: Any) -> None:
        association = managed(client)

        text = shown_text(client.post(f"/association/{association['slug']}/identifier", json={}))

        assert GENERIC in text
        assert slug_of(client, association) == association["slug"]

    # /core/operations/update-association/new-slug
    def test_by_any_manager(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)
        promoted(client, association, "Bruno")
        slug = unique_slug()

        shown_text(change_identifier(bruno, association["slug"], slug))

        assert slug_of(client, association) == slug

    # /core/operations/update-association/changed
    def test_the_members_are_not_told(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, _ = with_volunteer(client, new_client)
        email = email_of(client, association, "Bruno")
        before = email_count(email)

        shown_text(change_identifier(client, association["slug"], unique_slug()))

        assert no_email_sent(email, already=before)

    # /core/operations/update-association/manager
    # /core/ui/general/manager
    def test_a_volunteer_changes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)
        slug = unique_slug()

        response = change_identifier(bruno, association["slug"], slug)

        assert GENERIC in shown_text(response)
        assert "is now" not in shown_text(response)
        assert slug_of(client, association) == association["slug"]

    # /core/operations/update-association/manager
    def test_a_non_member_changes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        association = managed(client)
        slug = unique_slug()

        response = change_identifier(other_user(new_client), association["slug"], slug)

        # Raw: the new identifier shows nowhere, in a URL either.
        assert slug not in response.text
        assert slug_of(client, association) == association["slug"]


class TestDeletingTheAssociation:
    # /core/ui/dialog-delete-the-association/confirm-click
    # /core/ui/dialog-delete-the-association/confirm-click/deleted
    # /core/operations/delete-association/deleted
    def test_deletes_it_and_leads_to_my_associations(self, client: Any) -> None:
        association = managed(client)

        response = delete_association(client, association["slug"])

        assert redirect_of(response) == "/", response.text
        assert names_listed(client) == []
        page = client.get(f"/association/{association['slug']}/association").text
        assert UNKNOWN in text_of(page)

    # /core/operations/delete-association/deleted
    def test_by_any_manager(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)
        promoted(client, association, "Bruno")

        shown_text(delete_association(bruno, association["slug"]))

        assert names_listed(client) == []

    # /core/operations/delete-association/deleted
    def test_members_stay_users_in_their_other_associations(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, bruno = with_volunteer(client, new_client)
        other = create_association(client, "Repair Café Belleville", unique_slug())
        add_member(client, other["slug"], "Bruno", email_of(client, association, "Bruno"))

        shown_text(delete_association(client, association["slug"]))

        assert signed_in_as(bruno) is not None
        assert names_listed(bruno) == [other["name"]]
        assert "Repair Café Belleville" in text_of(
            part(association_page(client, other["slug"]), "header")
        )

    # /core/operations/delete-association/deleted
    def test_a_member_left_in_no_association_stays_a_user(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, bruno = with_volunteer(client, new_client)

        shown_text(delete_association(client, association["slug"]))

        assert signed_in_as(bruno) is not None
        assert names_listed(bruno) == []

    # /core/operations/delete-association/deleted
    # /core/operations/add-member/existing-user
    def test_an_added_user_can_be_added_to_another_association_afterwards(
        self, client: Any
    ) -> None:
        association, chloe, email = with_member(client)
        shown_text(delete_association(client, association["slug"]))
        other = create_association(client, "Repair Café Belleville", unique_slug())

        text = shown_text(add_on_screen(client, other["slug"], "Chloé", email))

        assert "Chloé added." in text
        assert user_id(client, other, "Chloé") == chloe

    # /core/operations/delete-association/deleted
    def test_the_members_are_not_told(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, _ = with_volunteer(client, new_client)
        email = email_of(client, association, "Bruno")
        before = email_count(email)

        shown_text(delete_association(client, association["slug"]))

        assert no_email_sent(email, already=before)

    # /core/ui/dialog-delete-the-association/confirm-click/manager
    # /core/operations/delete-association/manager
    def test_refused_shows_association_again_as_it_now_is(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, bruno = with_volunteer(client, new_client)
        promoted(client, association, "Bruno")
        assert buttons_named(association_page(bruno, association["slug"]), "Delete the association")
        member = user_id(client, association, "Bruno")
        shown_text(change_role(client, association["slug"], member, "volunteer"))

        response = delete_association(bruno, association["slug"])

        members = f"/association/{association['slug']}/association"
        assert redirect_of(response) == members, response.text
        page = association_page(bruno, association["slug"])
        assert UNKNOWN not in text_of(page)
        assert "Delete the association" not in text_of(page, hidden=True)

    # /core/ui/dialog-delete-the-association/confirm-click/manager
    def test_refused_once_deleted_shows_the_unknown_association(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, bruno = with_volunteer(client, new_client)
        promoted(client, association, "Bruno")
        shown_text(delete_association(client, association["slug"]))

        response = delete_association(bruno, association["slug"])

        members = f"/association/{association['slug']}/association"
        assert redirect_of(response) == members, response.text
        assert UNKNOWN in text_of(association_page(bruno, association["slug"]))

    # /core/operations/delete-association/manager
    def test_a_volunteer_deletes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        association, bruno = with_volunteer(client, new_client)

        delete_association(bruno, association["slug"])

        page = association_page(client, association["slug"])
        assert UNKNOWN not in text_of(page)
        assert header_path(page) == ["My associations", NAME]

    # /core/operations/delete-association/manager
    def test_a_non_member_deletes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        association = managed(client)

        delete_association(other_user(new_client), association["slug"])

        page = association_page(client, association["slug"])
        assert UNKNOWN not in text_of(page)
        assert header_path(page) == ["My associations", NAME]
