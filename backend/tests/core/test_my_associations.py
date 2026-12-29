from collections.abc import Callable
from typing import Any

import pytest

from tests.core.conftest import (
    SIGN_IN_TITLE,
    add_member,
    create_association,
    delete_association,
    leaves,
    listed,
    names_listed,
    redirect_of,
    shown_text,
    sign_up,
    unique_email,
    unique_slug,
)
from tests.page import (
    buttons_named,
    field_limits,
    fields_labelled,
    header_path,
    header_path_links,
    header_tabs,
    heading_of,
    links_named,
    parse,
    part,
    text_of,
)

NAME = "Jardin partagé des Lilas"
SCHEDULE_LINK = "Schedule \N{SINGLE RIGHT-POINTING ANGLE QUOTATION MARK}"
SCHEDULE_LINK_FR = "Planning \N{SINGLE RIGHT-POINTING ANGLE QUOTATION MARK}"
GENERIC = "Something went wrong. Try again."
MALFORMED_EN = (
    "Use only lowercase letters, digits and hyphens, starting and ending with a letter or a digit."
)
MALFORMED_FR = (
    "Utilisez uniquement des lettres minuscules, des chiffres et des tirets, "
    "en commençant et en finissant par une lettre ou un chiffre."
)
TAKEN_EN = "This association identifier is already taken."
TAKEN_FR = "Cet identifiant d'association est déjà pris."
FR_NONE = "Vous n'êtes membre d'aucune association."


def line_of(page: str, name: str) -> str:
    """What the association named `name` shows outside its registrations."""
    items = listed(part(page, "main"))
    found = [item.text for item in items if item.name == name]
    assert len(found) == 1, f"{name} in {items}"
    return found[0]


def create_on_screen(client: Any, name: str, slug: str) -> Any:
    """Submits New association, as the screen does."""
    return client.post("/association/new", json={"name": name, "slug": slug})


def my_associations(client: Any) -> str:
    response = client.get("/")
    assert response.status_code == 200
    return str(response.text)


def new_association(client: Any) -> str:
    response = client.get("/association/new")
    assert response.status_code == 200
    return str(response.text)


class TestMyAssociations:
    # /home/ui/page-my-associations/association
    # /home/ui/page-my-associations/name
    # /home/ui/page-my-associations/role
    # /home/operations/list-my-associations/listed
    def test_shows_each_association_with_the_users_role(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        alice = sign_up(client, "Alice")
        create_association(client, NAME)
        bruno = new_client()
        bruno_email = unique_email("Bruno")
        sign_up(bruno, "Bruno", bruno_email)
        theirs = create_association(bruno, "Repair Café Belleville")
        add_member(bruno, theirs["slug"], "Alice", alice["email"])

        page = my_associations(client)

        assert "manager" in line_of(page, NAME).lower()
        assert "volunteer" in line_of(page, "Repair Café Belleville").lower()

    # /home/ui/page-my-associations/associations
    # /core/model/name/sort-key
    def test_lists_the_associations_by_name_ignoring_case_and_accents(self, client: Any) -> None:
        sign_up(client, "Alice")
        for name in ("zèbre", "Émile", "atelier", "Boulangerie"):
            create_association(client, name)

        assert names_listed(client) == ["atelier", "Boulangerie", "Émile", "zèbre"]

    # /home/ui/page-my-associations/role
    # /core/ui/component-header/language-change
    def test_roles_follow_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        alice = sign_up(client, "Alice")
        create_association(client, NAME)
        bruno = new_client()
        sign_up(bruno, "Bruno", unique_email("Bruno"))
        theirs = create_association(bruno, "Repair Café Belleville")
        add_member(bruno, theirs["slug"], "Alice", alice["email"])
        client.cookies.set("language", "fr")

        page = my_associations(client)

        assert "responsable" in line_of(page, NAME).lower()
        assert "bénévole" in line_of(page, "Repair Café Belleville").lower()

    # /home/operations/list-my-associations/listed
    def test_shows_only_the_users_associations(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        sign_up(client, "Alice")
        create_association(client, NAME)
        bruno = new_client()
        sign_up(bruno, "Bruno", unique_email("Bruno"))
        create_association(bruno, "Repair Café Belleville")

        assert names_listed(client) == [NAME]
        assert "Repair Café Belleville" not in text_of(my_associations(client), hidden=True)

    # /home/ui/page-my-associations/name
    # /home/ui/page-my-associations/schedule-click
    def test_each_name_leads_to_the_associations_schedule(self, client: Any) -> None:
        sign_up(client, "Alice")
        slug = unique_slug()
        create_association(client, NAME, slug)

        page = part(my_associations(client), "main")

        assert f"/association/{slug}" in [link.get("href") for link in links_named(page, NAME)]

    # /home/ui/page-my-associations/open-schedule
    # /home/ui/page-my-associations/schedule-click
    def test_each_association_has_a_schedule_link_to_its_schedule(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        alice = sign_up(client, "Alice")
        mine = create_association(client, NAME, unique_slug())
        bruno = new_client()
        sign_up(bruno, "Bruno", unique_email("Bruno"))
        theirs = create_association(bruno, "Repair Café Belleville", unique_slug())
        add_member(bruno, theirs["slug"], "Alice", alice["email"])

        page = my_associations(client)

        for association, name in ((mine, NAME), (theirs, "Repair Café Belleville")):
            item = next(i for i in parse(part(page, "main")).elements("li") if name in i.text)
            links = {a.text: a.get("href") for a in item.elements("a")}
            assert links[SCHEDULE_LINK] == f"/association/{association['slug']}"

    # /home/ui/page-my-associations/open-schedule
    # /core/ui/component-header/language-change
    def test_the_schedule_link_follows_the_language(self, client: Any) -> None:
        sign_up(client, "Alice")
        association = create_association(client, NAME, unique_slug())
        client.cookies.set("language", "fr")

        page = my_associations(client)

        item = next(i for i in parse(part(page, "main")).elements("li") if NAME in i.text)
        links = {a.text: a.get("href") for a in item.elements("a")}
        assert links[SCHEDULE_LINK_FR] == f"/association/{association['slug']}"

    # /home/ui/page-my-associations/none
    def test_with_no_association_shows_the_message(self, client: Any) -> None:
        sign_up(client, "Alice")

        page = my_associations(client)

        assert "You are not a member of any association yet." in text_of(part(page, "main"))

    # /home/ui/page-my-associations/none
    # /home/ui/page-my-associations/association
    def test_with_an_association_does_not_show_the_message(self, client: Any) -> None:
        sign_up(client, "Alice")
        create_association(client, NAME)

        page = my_associations(client)

        assert names_listed(client) == [NAME]
        assert "You are not a member of any association yet." not in text_of(page)

    # /home/ui/page-my-associations/none
    # /home/ui/page-my-associations/new
    # /core/ui/component-header/language-change
    def test_the_message_and_new_association_follow_the_language(self, client: Any) -> None:
        sign_up(client, "Alice")
        client.cookies.set("language", "fr")

        page = text_of(part(my_associations(client), "main"))

        assert FR_NONE in page
        assert "Nouvelle association" in page

    # /home/ui/page-my-associations/new
    # /home/ui/page-my-associations/new-click
    @pytest.mark.parametrize("with_association", [False, True])
    def test_new_association_leads_to_its_screen(self, client: Any, with_association: bool) -> None:
        sign_up(client, "Alice")
        if with_association:
            create_association(client, NAME)

        page = part(my_associations(client), "main")

        links = links_named(page, "+ New association")
        assert "/association/new" in [link.get("href") for link in links], page

    def test_escapes_the_association_name(self, client: Any) -> None:
        sign_up(client, "Alice")
        create_association(client, "<b>Lilas</b>")

        page = my_associations(client)

        # Raw: the escaping shows only in the markup.
        assert "<b>Lilas</b>" not in page
        assert "&lt;b&gt;Lilas&lt;/b&gt;" in page


class TestNewAssociationScreen:
    # /core/ui/page-new-association/name
    # /core/ui/page-new-association/slug
    # /core/ui/page-new-association/create
    def test_shows_the_form(self, client: Any) -> None:
        sign_up(client, "Alice")

        page = part(new_association(client), "main")

        assert fields_labelled(page, "Name")
        assert fields_labelled(page, "Association identifier")
        assert "/association/" in text_of(page)
        assert buttons_named(page, "Create association")

    # /common/ui/general/limits
    def test_the_form_limits_name_to_100_characters(self, client: Any) -> None:
        sign_up(client, "Alice")

        page = part(new_association(client), "main")

        assert field_limits(page)["Name"] == 100

    # /core/ui/page-new-association/cancel-click
    # /core/ui/page-new-association/cancel
    def test_cancel_leads_to_my_associations(self, client: Any) -> None:
        sign_up(client, "Alice")

        page = part(new_association(client), "main")

        assert "/" in [link.get("href") for link in links_named(page, "Cancel")]

    # /core/ui/component-header/path
    # /core/ui/component-header/home
    # /core/ui/component-header/new
    # /core/ui/page-new-association/header
    # /core/ui/component-header/menu
    def test_header_location_leads_to_my_associations_then_names_the_screen(
        self, client: Any
    ) -> None:
        sign_up(client, "Alice")

        page = new_association(client)

        assert header_path(page) == ["My associations", "New association"]
        assert header_path_links(page) == {"My associations": "/"}
        assert "Alice" in text_of(part(page, "header"))

    # /core/ui/component-header/tabs
    def test_shows_no_tabs(self, client: Any) -> None:
        sign_up(client, "Alice")

        page = new_association(client)

        assert header_tabs(page) == []
        assert header_path(page) == ["My associations", "New association"]

    # /core/ui/component-header/path
    def test_has_no_title_in_the_page(self, client: Any) -> None:
        sign_up(client, "Alice")

        page = new_association(client)

        assert "New association" in text_of(part(page, "header"))
        assert "New association" not in text_of(part(page, "main"))

    # /core/ui/component-header/home
    # /core/ui/component-header/new
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any) -> None:
        sign_up(client, "Alice")
        client.cookies.set("language", "fr")

        page = new_association(client)

        assert "Mes associations" in text_of(part(page, "header"))
        assert "Nouvelle association" in text_of(part(page, "header"))

    # /core/ui/page-sign-in
    def test_signed_out_shows_sign_in(self, client: Any) -> None:
        response = client.get("/association/new")

        assert response.status_code == 200
        assert heading_of(response.text) == SIGN_IN_TITLE


class TestCreating:
    # /core/operations/create-association/created
    # /core/ui/page-new-association/submit
    def test_makes_the_user_its_manager(self, client: Any) -> None:
        sign_up(client, "Alice")
        slug = unique_slug()

        shown_text(create_on_screen(client, NAME, slug))

        assert names_listed(client) == [NAME]
        links = links_named(my_associations(client), NAME)
        assert f"/association/{slug}" in [link.get("href") for link in links]
        assert "manager" in line_of(my_associations(client), NAME).lower()

    # /core/ui/page-new-association/submit/created
    def test_leads_to_the_new_associations_schedule(self, client: Any) -> None:
        sign_up(client, "Alice")
        slug = unique_slug()

        response = create_on_screen(client, NAME, slug)

        assert redirect_of(response) == f"/association/{slug}"

    # /core/ui/page-new-association/submit/slug
    # /core/model/slug/format
    # /core/ui/page-new-association/error
    @pytest.mark.parametrize(
        "slug",
        ["Jardin", "jardin lilas", "jardin_lilas", "-jardin", "jardin-", "jardín", "a" * 51],
    )
    def test_a_malformed_slug_shows_its_message(self, client: Any, slug: str) -> None:
        sign_up(client, "Alice")

        response = create_on_screen(client, NAME, slug)

        assert MALFORMED_EN in shown_text(response)
        assert not leaves(response)
        assert names_listed(client) == []

    # /core/model/slug/format
    @pytest.mark.parametrize("slug", ["a", "7", "2-jardins", "jardin-des-lilas"])
    def test_a_well_formed_slug_is_not_refused_as_malformed(self, client: Any, slug: str) -> None:
        sign_up(client, "Alice")

        response = create_on_screen(client, NAME, slug)

        # These fixed slugs may be held already, by another test of the run.
        assert MALFORMED_EN not in shown_text(response)
        assert redirect_of(response) == f"/association/{slug}" or TAKEN_EN in shown_text(response)

    # /core/model/slug/format
    # /core/operations/create-association/created
    def test_accepts_a_slug_of_50_characters(self, client: Any) -> None:
        sign_up(client, "Alice")
        slug = unique_slug().ljust(50, "x")

        response = create_on_screen(client, NAME, slug)

        assert redirect_of(response) == f"/association/{slug}"
        assert names_listed(client) == [NAME]

    # /core/operations/create-association/created
    # /core/operations/delete-association/deleted
    def test_accepts_the_slug_of_a_deleted_association(self, client: Any) -> None:
        sign_up(client, "Alice")
        slug = unique_slug()
        create_association(client, NAME, slug)
        assert leaves(delete_association(client, slug))

        response = create_on_screen(client, "Repair Café", slug)

        assert redirect_of(response) == f"/association/{slug}"
        assert names_listed(client) == ["Repair Café"]

    # /core/ui/page-new-association/submit/taken
    # /core/operations/create-association/taken
    def test_a_taken_slug_shows_its_message(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        sign_up(client, "Alice")
        slug = unique_slug()
        create_association(client, NAME, slug)
        other = new_client()
        sign_up(other, "Zoé", unique_email("Zoe"))

        response = create_on_screen(other, "Repair Café", slug)

        assert TAKEN_EN in shown_text(response)
        assert not leaves(response)
        assert names_listed(other) == []

    # /core/ui/page-new-association/submit/taken
    # /core/operations/create-association/taken
    def test_the_slug_new_shows_the_taken_message(self, client: Any) -> None:
        sign_up(client, "Alice")

        assert TAKEN_EN in shown_text(create_on_screen(client, NAME, "new"))
        assert names_listed(client) == []

    # /core/ui/page-new-association/submit/slug
    # /core/ui/page-new-association/submit/taken
    # /core/ui/component-header/language-change
    def test_messages_follow_the_language(self, client: Any) -> None:
        sign_up(client, "Alice")
        slug = unique_slug()
        create_association(client, NAME, slug)
        client.cookies.set("language", "fr")

        assert MALFORMED_FR in shown_text(create_on_screen(client, NAME, "Jardin"))
        assert TAKEN_FR in shown_text(create_on_screen(client, NAME, slug))

    # /core/model/name/trimmed
    # /core/model/slug/format
    # /common/api-server/general/malformed
    @pytest.mark.parametrize(
        "body",
        [
            {"name": "", "slug": "a-slug"},
            {"name": " \t\n ", "slug": "a-slug"},
            {"slug": "a-slug"},
            {"name": NAME, "slug": ""},
            {"name": NAME},
            {"name": 7, "slug": "a-slug"},
        ],
    )
    def test_a_missing_field_saves_nothing(self, client: Any, body: dict[str, Any]) -> None:
        sign_up(client, "Alice")
        if body.get("slug"):
            body = {**body, "slug": unique_slug()}

        create_association(client, "Repair Café Belleville")

        response = client.post("/association/new", json=body)

        assert not leaves(response)
        assert names_listed(client) == ["Repair Café Belleville"]

    # /common/api-server/general/malformed
    # /core/model/name/trimmed
    @pytest.mark.parametrize("name", ["", " \t\n "])
    def test_an_empty_or_blank_name_shows_the_generic_error_message(
        self, client: Any, name: str
    ) -> None:
        sign_up(client, "Alice")

        assert GENERIC in shown_text(create_on_screen(client, name, unique_slug()))
