from collections.abc import Callable
from typing import Any

import pytest

from tests.core.conftest import (
    SIGN_IN_TITLE,
    create_association,
    heading,
    names_listed,
    sign_up,
    signed_in_as,
    unique_email,
    unique_slug,
)
from tests.page import (
    header_links,
    header_path,
    header_path_links,
    header_tabs,
    heading_of,
    links_named,
    parse,
    part,
    text_of,
    user_menu,
    user_menu_entries,
)

UNKNOWN_ID = "00000000-0000-4000-8000-000000000000"


class TestHeader:
    # /home/ui/page-my-associations/header
    # /core/ui/component-header/home
    # /core/ui/component-header/menu
    # /core/ui/component-header/show
    # /core/ui/component-header/show/shown
    # /core/operations/show-account/shown
    def test_signed_in_shows_my_associations_the_user_and_sign_out(self, client: Any) -> None:
        sign_up(client, "Alice")

        page = client.get("/").text

        assert heading(client.get("/")) == "My associations"
        assert "Alice" in text_of(part(page, "header"))
        assert "Sign out" in user_menu_entries(page)

    # /core/ui/component-header/path
    # /core/ui/component-header/home
    # /core/ui/component-header/home-click
    def test_header_location_shows_my_associations_in_place_of_a_title(self, client: Any) -> None:
        sign_up(client, "Alice")

        page = client.get("/").text

        assert header_path(page) == ["My associations"]
        assert header_path_links(page) == {"My associations": "/"}
        assert "My associations" not in text_of(part(page, "main"))

    # /core/ui/component-header/brand
    # /core/ui/component-header/home-click
    @pytest.mark.parametrize("path", ["/", "/association/new", "/access"])
    def test_signed_out_shows_the_name_next_to_the_logo_leading_home(
        self, client: Any, path: str
    ) -> None:
        response = client.get(path)

        assert response.status_code == 200
        assert heading(response) == SIGN_IN_TITLE
        assert ("Gilda", "/") in header_links(response.text)

    # /core/ui/component-header/brand
    def test_not_found_shows_the_name_signed_in_or_not(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        sign_up(client, "Alice")

        for as_client in (new_client(), client):
            response = as_client.get("/nothing-here")
            assert response.status_code == 404
            assert ("Gilda", "/") in header_links(response.text)

    # /core/ui/component-header/brand
    # /core/ui/component-header/path
    # /core/ui/component-header/home
    # /core/ui/component-header/name
    # /core/ui/component-header/new
    @pytest.mark.parametrize(
        ("screen", "path"),
        [
            ("my-associations", ["My associations"]),
            ("schedule", ["My associations", "Jardin partagé des Lilas"]),
            ("new-association", ["My associations", "New association"]),
        ],
    )
    def test_with_a_path_the_name_is_not_shown(
        self, client: Any, screen: str, path: list[str]
    ) -> None:
        sign_up(client, "Alice")
        slug = create_association(client)["slug"]
        url = {
            "my-associations": "/",
            "schedule": f"/association/{slug}",
            "new-association": "/association/new",
        }[screen]

        response = client.get(url)

        assert response.status_code == 200
        assert header_path(response.text) == path
        assert "Gilda" not in text_of(part(response.text, "header"))

    # /core/ui/component-header/tabs
    def test_my_associations_shows_no_tabs(self, client: Any) -> None:
        sign_up(client, "Alice")

        page = client.get("/").text

        assert header_tabs(page) == []
        assert header_path(page) == ["My associations"]

    # /core/ui/component-header/menu
    def test_the_menu_has_the_language_selector_delete_my_account_and_sign_out(
        self, client: Any
    ) -> None:
        sign_up(client, "Alice")

        page = client.get("/").text

        assert "Français" in user_menu(page).text
        assert "Delete my account" in user_menu_entries(page)
        assert "Sign out" in user_menu_entries(page)
        assert "sign-in link" not in text_of(page, hidden=True)
        assert not any("sign-in link" in entry for entry in user_menu_entries(page))

    # /core/ui/component-header/home
    # /core/ui/component-header/menu
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any) -> None:
        email = unique_email("Alice")
        sign_up(client, "Alice", email)
        client.cookies.set("language", "fr")

        page = client.get("/").text

        assert "Mes associations" in text_of(part(page, "header"))
        assert "Se déconnecter" in user_menu_entries(page)
        assert "Supprimer mon compte" in user_menu_entries(page)

    # /core/ui/component-header/menu
    def test_escapes_the_display_name(self, client: Any) -> None:
        sign_up(client, "<b>Alice</b>", unique_email("Alice"))

        page = client.get("/").text

        # Raw: the escaping shows only in the markup.
        assert "<b>Alice</b>" not in page
        assert "&lt;b&gt;Alice&lt;/b&gt;" in page

    # /core/ui/component-header/sign-out
    # /core/ui/component-header/sign-out-click
    # /core/operations/sign-out/signed-out
    def test_sign_out_leads_to_sign_in(self, client: Any, new_client: Callable[[], Any]) -> None:
        sign_up(client, "Alice")
        session = client.cookies["session"]

        response = client.post("/sign-out")

        assert response.status_code == 200, response.text
        assert response.headers["content-type"].startswith("text/event-stream")
        assert signed_in_as(client) is None
        stale = new_client()
        stale.cookies.set("session", session)
        assert signed_in_as(stale) is None


class TestNotFound:
    # /ui/page-not-found/status
    # /ui/page-not-found/title
    @pytest.mark.parametrize(
        "path",
        [
            "/nothing-here",
            "/static/nothing-here.css",
            "/a/b/c",
            "/associations/new",
            "/association/jardin/schedule",
            "/signup",
            "/verify-email?token=anything",
            "/forgot-password",
            "/reset-password?token=anything",
            "/sign-in-link",
            "/schema",
            "/schema/openapi.json",
            "/schema/openapi.yaml",
            "/schema/swagger",
            "/schema/redoc",
        ],
    )
    def test_answers_an_html_page(self, client: Any, path: str) -> None:
        response = client.get(path)

        assert response.status_code == 404
        assert response.headers["content-type"].startswith("text/html")
        assert heading_of(response.text) == "Page not found"

    # /ui/page-not-found/status
    # /ui/page-not-found/title
    @pytest.mark.parametrize(
        "path",
        [
            "/sign-in",
            "/sign-out",
            "/delete-account",
            "/revoke-access-link",
            "/language",
            "/sign-in/code",
            "/association/jardin/rename",
            "/association/jardin/identifier",
            "/association/jardin/delete",
            "/association/jardin/slots/slots",
            "/association/jardin/slots/period",
            "/association/jardin/slots/period/clear",
            "/association/jardin/slots/closures",
            "/association/jardin/slots/preferences/00000000-0000-4000-8000-000000000000"
            "/00000000-0000-4000-8000-000000000000",
            "/association/jardin/availability/preferences/00000000-0000-4000-8000-000000000000",
            "/association/jardin/availability/absences",
            "/association/jardin/availability/note",
            "/association/jardin/availability/note/delete",
            "/association/jardin/weeks",
            "/association/jardin/slots/share-link",
            "/association/jardin/slots/share-link/revoke",
            "/shared/Hq3v/weeks",
            "/association/jardin/summary/00000000-0000-4000-8000-000000000000/cancel",
        ],
    )
    def test_a_path_only_actions_use_answers_it_too(self, client: Any, path: str) -> None:
        response = client.get(path)

        assert response.status_code == 404
        assert heading_of(response.text) == "Page not found"

    # /ui/page-not-found/back
    # /ui/page-not-found/back-click
    def test_leads_to_the_home_page(self, client: Any) -> None:
        page = client.get("/nothing-here").text

        assert "/" in [link.get("href") for link in links_named(page, "Back to the home page")]

    # /core/ui/component-header/language
    def test_has_the_signed_out_header(self, client: Any) -> None:
        page = client.get("/nothing-here").text

        assert "English" in text_of(part(page, "header"))
        assert "Français" in text_of(part(page, "header"))

    # /ui/page-not-found/status
    # /ui/page-not-found/title
    # /ui/page-not-found/header
    def test_signed_in_shows_the_same_and_stays_signed_in(self, client: Any) -> None:
        sign_up(client, "Alice")

        response = client.get("/nothing-here")

        assert response.status_code == 404
        assert heading_of(response.text) == "Page not found"
        assert "Sign out" not in text_of(response.text, hidden=True)
        assert signed_in_as(client) == "Alice"

    # /ui/page-not-found/title
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any) -> None:
        client.cookies.set("language", "fr")

        assert heading_of(client.get("/nothing-here").text) == "Page introuvable"

    # /ui/page-not-found/title
    # /ui/page-not-found/back
    # /common/ui/general/language
    def test_follows_the_browser_language(self, client: Any) -> None:
        page = client.get("/nothing-here", headers={"Accept-Language": "fr"}).text

        assert heading_of(page) == "Page introuvable"
        assert links_named(page, "Retour à la page d'accueil")

    # /ui/page-not-found/status
    # /ui/page-not-found/title
    @pytest.mark.parametrize(
        ("method", "path"),
        [
            ("POST", "/api/session"),
            ("GET", "/api/session"),
            ("DELETE", "/api/session"),
            ("POST", "/api/session/access-link"),
            ("DELETE", "/api/access-link"),
            ("POST", "/api/accounts"),
            ("DELETE", "/api/accounts/me"),
            ("POST", "/api/accounts/verify"),
            ("POST", "/api/accounts/verify/resend"),
            ("POST", "/api/accounts/password-reset"),
            ("POST", "/api/accounts/password-reset/confirm"),
            ("GET", "/api/associations"),
            ("POST", "/api/associations"),
            ("GET", "/api/associations/by-slug/jardin"),
            ("GET", f"/api/associations/{UNKNOWN_ID}"),
            ("PATCH", f"/api/associations/{UNKNOWN_ID}"),
            ("DELETE", f"/api/associations/{UNKNOWN_ID}"),
            ("POST", f"/api/associations/{UNKNOWN_ID}/members"),
            ("POST", f"/api/associations/{UNKNOWN_ID}/members/{UNKNOWN_ID}/access-link"),
            ("GET", f"/api/associations/{UNKNOWN_ID}/slots"),
            ("POST", f"/api/associations/{UNKNOWN_ID}/slots"),
            ("PUT", f"/api/associations/{UNKNOWN_ID}/slots/{UNKNOWN_ID}"),
            ("GET", f"/api/associations/{UNKNOWN_ID}/closures"),
            ("POST", f"/api/associations/{UNKNOWN_ID}/closures"),
            ("DELETE", f"/api/associations/{UNKNOWN_ID}/closures/{UNKNOWN_ID}"),
            ("GET", f"/api/associations/{UNKNOWN_ID}/planning-period"),
            ("PUT", f"/api/associations/{UNKNOWN_ID}/planning-period"),
            ("GET", f"/api/associations/{UNKNOWN_ID}/preferences"),
            ("GET", f"/api/associations/{UNKNOWN_ID}/absences"),
            ("POST", f"/api/associations/{UNKNOWN_ID}/absences"),
            ("PUT", f"/api/associations/{UNKNOWN_ID}/absences/{UNKNOWN_ID}"),
            ("GET", f"/api/associations/{UNKNOWN_ID}/note"),
            ("PUT", f"/api/associations/{UNKNOWN_ID}/note"),
            ("GET", f"/api/associations/{UNKNOWN_ID}/member-absences"),
            ("GET", f"/api/associations/{UNKNOWN_ID}/notes"),
            ("GET", f"/api/associations/{UNKNOWN_ID}/registration-counts"),
            ("GET", f"/api/associations/{UNKNOWN_ID}/schedule"),
            ("POST", f"/api/associations/{UNKNOWN_ID}/registrations"),
            ("PATCH", f"/api/associations/{UNKNOWN_ID}/registrations/{UNKNOWN_ID}"),
            ("GET", f"/api/associations/{UNKNOWN_ID}/share-link"),
            ("GET", "/api/shared/Hq3v"),
            ("GET", "/api/shared/Hq3v/schedule"),
            ("GET", "/api/nothing-here"),
        ],
    )
    def test_the_former_json_api_paths_answer_it_signed_in(
        self, client: Any, method: str, path: str
    ) -> None:
        sign_up(client, "Alice")

        response = client.request(method, path, json={})

        assert response.status_code == 404
        assert response.headers["content-type"].startswith("text/html")
        assert heading_of(response.text) == "Page not found"

    # /ui/page-not-found/status
    def test_a_former_json_api_creation_creates_nothing(self, client: Any) -> None:
        sign_up(client, "Alice")
        slug = unique_slug()

        response = client.post("/api/associations", json={"name": "Jardin", "slug": slug})

        assert response.status_code == 404
        assert names_listed(client) == []

    # /ui/page-not-found/status
    def test_a_former_json_api_write_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        sign_up(client, "Alice")
        association = create_association(client)
        bruno = new_client()
        bruno_email = unique_email("Bruno")
        sign_up(bruno, "Bruno", bruno_email)

        response = client.post(
            f"/api/associations/{association['id']}/members",
            json={"display_name": "Bruno", "email": bruno_email, "role": "volunteer"},
        )

        assert response.status_code == 404
        assert names_listed(bruno) == []


class TestNoJavaScript:
    # /common/ui/general/no-javascript
    @pytest.mark.parametrize(
        ("language", "notice"),
        [
            ("en", "Gilda needs JavaScript to work. Please enable it in your browser."),
            (
                "fr",
                "Gilda a besoin de JavaScript pour fonctionner. "
                "Veuillez l'activer dans votre navigateur.",
            ),
        ],
    )
    @pytest.mark.parametrize(
        ("path", "status"), [("/", 200), ("/association/new", 200), ("/nothing-here", 404)]
    )
    def test_every_page_has_the_notice_above_the_header_in_the_language(
        self, client: Any, path: str, status: int, language: str, notice: str
    ) -> None:
        client.cookies.set("language", language)

        response = client.get(path)

        assert response.status_code == status
        assert text_of(part(response.text, "noscript")) == notice
        assert noscript_before_header(response.text)

    # /common/ui/general/no-javascript
    def test_a_signed_in_page_has_the_notice_above_the_header(self, client: Any) -> None:
        sign_up(client, "Alice")

        response = client.get("/")

        assert response.status_code == 200
        assert text_of(part(response.text, "noscript")).startswith("Gilda needs JavaScript")
        assert noscript_before_header(response.text)


def noscript_before_header(page: str) -> bool:
    """Whether the page's first `noscript` comes before its first `header`."""
    tags = [e.tag for e in parse(page).elements() if e.tag in ("noscript", "header")]
    return tags.index("noscript") < tags.index("header")
