import html
import uuid
from collections.abc import Callable
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError

from tests.core.conftest import (
    SIGN_IN_TITLE,
    add_member,
    create_association,
    heading,
    leaves,
    legacy_access_link,
    run_sql,
    sign_up,
    signed_in_as,
    signs_in_by_code,
    unique_email,
    user_id_of,
)
from tests.page import part, signals_of, text_of

RETIRED = "Sign-in links are replaced by codes sent by email."
RETIRED_FR = "Les liens de connexion sont remplacés par des codes envoyés par e-mail."


def main_of(response: Any) -> str:
    """The main part of a page."""
    assert response.status_code == 200
    return part(response.text, "main")


def member_with_link(client: Any) -> tuple[str, str]:
    """Alice manages an association where she added Chloé, a user without a password, who holds a
    sign-in link sent before sign-in codes; returns Chloé's email and the link's token."""
    sign_up(client, "Alice")
    association = create_association(client)
    email = unique_email("Chloe")
    add_member(client, association["slug"], "Chloé", email)
    return email, legacy_access_link(email)


class TestRetiredLink:
    # /core/ui/access-link/retired
    # /core/operations/look-up-access-link/known
    def test_signed_out_shows_sign_in_with_the_notice_and_the_links_email(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email, token = member_with_link(client)
        browser = new_client()

        response = browser.get(f"/access?token={token}")

        assert response.status_code == 200
        assert heading(response) == SIGN_IN_TITLE
        main = main_of(response)
        assert RETIRED in text_of(main)
        assert any(email in signals for signals in signals_of(main))
        assert text_of(main).index(RETIRED) < text_of(main).index("Email")

    # /core/ui/access-link/retired
    # /core/operations/look-up-access-link/unknown
    def test_an_unknown_token_shows_sign_in_with_the_notice_and_no_email(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email, _ = member_with_link(client)
        browser = new_client()

        response = browser.get("/access?token=unknown-token")

        assert heading(response) == SIGN_IN_TITLE
        main = main_of(response)
        assert RETIRED in text_of(main)
        # Raw: the email leaks nowhere, in an attribute either.
        assert email not in html.unescape(main)

    # /core/ui/access-link/retired
    def test_without_a_token_shows_sign_in_with_the_notice(self, client: Any) -> None:
        response = client.get("/access")

        assert heading(response) == SIGN_IN_TITLE
        assert RETIRED in text_of(main_of(response))

    # /core/ui/access-link/retired
    # /core/ui/header/language
    def test_the_notice_follows_the_language(self, client: Any) -> None:
        client.cookies.set("language", "fr")

        assert RETIRED_FR in text_of(main_of(client.get("/access?token=unknown-token")))

    # /core/ui/access-link/retired
    def test_the_page_carries_the_token_safely(self, client: Any) -> None:
        response = client.get("/access", params={"token": "'\"><script>alert(1)</script>"})

        assert response.status_code == 200
        # Raw: the escaping shows only in the markup.
        assert "<script>alert(1)</script>" not in html.unescape(response.text)

    # /core/ui/access-link/retired
    # /core/ui/access/return
    def test_signing_in_there_leads_to_my_associations(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email, token = member_with_link(client)
        browser = new_client()
        browser.get(f"/access?token={token}")

        assert leaves(signs_in_by_code(browser, email))

        assert signed_in_as(browser) == "Chloé"
        assert heading(browser.get(f"/access?token={token}")) == "My associations"


class TestSignedIn:
    # /core/ui/access-link/signed-in
    def test_shows_my_associations(self, client: Any) -> None:
        _, token = member_with_link(client)

        response = client.get(f"/access?token={token}")

        assert response.status_code == 200
        assert heading(response) == "My associations"

    # /core/ui/access-link/signed-in
    def test_with_an_unknown_token_shows_my_associations(self, client: Any) -> None:
        sign_up(client, "Alice")

        response = client.get("/access?token=unknown-token")

        assert response.status_code == 200
        assert heading(response) == "My associations"


class TestStatus:
    # /core/ui/access-link/status
    def test_the_page_answers_200_whether_the_link_is_valid_or_not(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        _, token = member_with_link(client)
        browser = new_client()

        assert browser.get(f"/access?token={token}").status_code == 200
        assert browser.get("/access?token=unknown-token").status_code == 200
        assert browser.get("/access").status_code == 200


class TestInvariants:
    # /core/model/accesslink/single
    def test_a_user_holds_at_most_one_link(self, client: Any) -> None:
        email, _ = member_with_link(client)

        with pytest.raises(IntegrityError):
            legacy_access_link(email)

    # /core/model/accesslink/token
    def test_two_links_never_share_a_token(self, client: Any) -> None:
        _, token = member_with_link(client)
        other = unique_email("Bruno")
        sign_up(client, "Bruno", other)

        with pytest.raises(IntegrityError):
            run_sql(
                "INSERT INTO access_link (id, user_id, token)"
                " VALUES (CAST(:id AS uuid), CAST(:user_id AS uuid), :token)",
                id=str(uuid.uuid4()),
                user_id=user_id_of(other),
                token=token,
            )
