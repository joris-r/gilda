from typing import Any

import pytest

from tests.core.conftest import reloads
from tests.core.test_requests import YEAR, cookie_parts
from tests.page import text_of

FRENCH = "Se connecter"
ENGLISH = "Sign in"


class TestLanguage:
    # /common/ui/general/language
    @pytest.mark.parametrize(
        ("header", "expected"),
        [
            ("fr", FRENCH),
            ("fr-CA,fr;q=0.9,en;q=0.8", FRENCH),
            ("en;q=0.5,fr;q=0.8", FRENCH),
            ("de,fr;q=0.8", FRENCH),
            ("en", ENGLISH),
            ("en,fr;q=0.5", ENGLISH),
            ("de", ENGLISH),
        ],
    )
    def test_opens_in_french_when_the_browser_prefers_french(
        self, client: Any, header: str, expected: str
    ) -> None:
        raw = client.get("/", headers={"Accept-Language": header}).text
        page = text_of(raw)
        hidden = text_of(raw, hidden=True)

        assert expected in page
        assert (FRENCH in page) == (expected == FRENCH)
        assert (FRENCH in hidden) == (expected == FRENCH)

    # /common/ui/general/language
    def test_opens_in_english_without_a_browser_preference(self, client: Any) -> None:
        raw = client.get("/").text

        assert ENGLISH in text_of(raw)
        assert FRENCH not in text_of(raw, hidden=True)

    # /core/ui/component-header/language-change
    @pytest.mark.parametrize(
        ("cookie", "header", "expected"),
        [
            ("fr", "en", FRENCH),
            ("en", "fr", ENGLISH),
        ],
    )
    def test_the_language_cookie_wins_over_the_browser(
        self, client: Any, cookie: str, header: str, expected: str
    ) -> None:
        client.cookies.set("language", cookie)

        raw = client.get("/", headers={"Accept-Language": header}).text
        page = text_of(raw)
        hidden = text_of(raw, hidden=True)

        assert expected in page
        assert (FRENCH in page) == (expected == FRENCH)
        assert (FRENCH in hidden) == (expected == FRENCH)

    # /common/ui/general/language
    def test_an_unknown_cookie_value_falls_back_to_the_browser(self, client: Any) -> None:
        client.cookies.set("language", "de")

        page = text_of(client.get("/", headers={"Accept-Language": "fr"}).text)

        assert FRENCH in page


class TestChoosing:
    # /core/ui/component-header/language-change
    # /core/ui/component-header/language-change/chosen
    # /core/operations/choose-language/chosen
    # /core/api-browser/keep-language/chosen
    # /core/api-browser/keep-language/kept
    # /core/operations/keep-language/kept
    @pytest.mark.parametrize(
        ("language", "header", "expected"), [("fr", "en", FRENCH), ("en", "fr", ENGLISH)]
    )
    def test_loads_the_page_again_in_the_language_chosen_kept_for_a_year(
        self, client: Any, language: str, header: str, expected: str
    ) -> None:
        response = client.post("/language", json={"language": language})

        assert reloads(response)
        [cookie] = response.headers.get_list("set-cookie")
        assert cookie.startswith("language=")
        value, attributes = cookie_parts(cookie)
        assert value == language
        assert attributes["max-age"] == str(YEAR)
        page = text_of(client.get("/", headers={"Accept-Language": header}).text)
        assert expected in page
        assert (FRENCH in page) == (expected == FRENCH)

    # /core/ui/component-header/language-change/language
    @pytest.mark.parametrize("signals", [{"language": "de"}, {"language": 12}, {}])
    def test_a_value_that_is_no_language_sets_no_cookie_and_loads_the_page_again(
        self, client: Any, signals: dict[str, Any]
    ) -> None:
        response = client.post("/language", json=signals)

        assert reloads(response)
        assert response.headers.get_list("set-cookie") == []
