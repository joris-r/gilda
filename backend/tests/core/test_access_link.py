import html
from collections.abc import Callable
from typing import Any

from tests.core.conftest import (
    SIGN_IN_TITLE,
    heading,
    leaves,
    sign_up,
    signed_in_as,
    signs_in_by_code,
    unique_email,
)
from tests.page import part, signals_of, text_of

RETIRED = "Sign-in links are replaced by codes sent by email."
RETIRED_FR = "Les liens de connexion sont remplacés par des codes envoyés par e-mail."


def main_of(response: Any) -> str:
    """The main part of a page."""
    assert response.status_code == 200
    return part(response.text, "main")


class TestRetiredLink:
    # /core/ui/page-sign-in/retired
    # /core/ui/page-sign-in/status
    def test_shows_sign_in_with_the_notice_above_the_email(self, client: Any) -> None:
        for path in ("/access?token=some-token", "/access"):
            response = client.get(path)

            assert response.status_code == 200
            assert heading(response) == SIGN_IN_TITLE
            shown = text_of(main_of(response))
            assert RETIRED in shown
            assert shown.index(RETIRED) < shown.index("Email")

    # /core/ui/page-sign-in/email
    def test_the_email_is_empty(self, client: Any) -> None:
        main = main_of(client.get("/access?token=some-token"))

        assert text_of(main)
        assert any("_email: ''" in s or '_email: ""' in s for s in signals_of(main))

    # /core/ui/page-sign-in/retired
    def test_the_notice_shows_at_access_only(self, client: Any) -> None:
        response = client.get("/")

        assert heading(response) == SIGN_IN_TITLE
        assert RETIRED not in text_of(main_of(response), hidden=True)

    # /core/ui/page-sign-in/retired
    # /core/ui/component-header/language-change
    def test_the_notice_follows_the_language(self, client: Any) -> None:
        client.cookies.set("language", "fr")

        assert RETIRED_FR in text_of(main_of(client.get("/access?token=some-token")))

    # /core/ui/page-sign-in/retired
    def test_the_page_carries_the_token_safely(self, client: Any) -> None:
        response = client.get("/access", params={"token": "'\"><script>alert(1)</script>"})

        assert response.status_code == 200
        # Raw: the escaping shows only in the markup.
        assert "<script>alert(1)</script>" not in html.unescape(response.text)

    # /core/ui/page-sign-in/code-submit/existing
    # /core/ui/page-sign-in/access
    def test_signing_in_there_leads_to_my_associations(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Chloe")
        sign_up(client, "Chloé", email)
        browser = new_client()
        browser.get("/access?token=some-token")

        assert leaves(signs_in_by_code(browser, email))

        assert signed_in_as(browser) == "Chloé"
        assert heading(browser.get("/access?token=some-token")) == "My associations"


class TestSignedIn:
    # /core/ui/page-sign-in/access
    # /core/ui/page-sign-in/status
    def test_shows_my_associations(self, client: Any) -> None:
        sign_up(client, "Alice")

        for path in ("/access?token=some-token", "/access"):
            response = client.get(path)

            assert response.status_code == 200
            assert heading(response) == "My associations"
