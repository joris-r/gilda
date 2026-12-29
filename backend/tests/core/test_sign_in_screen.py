import uuid
from collections.abc import Callable
from typing import Any

from tests.core.conftest import (
    PASSWORD,
    SIGN_IN_TITLE,
    add_member,
    create_association,
    heading,
    leaves,
    redirect_of,
    shown_text,
    sign_up,
    signed_in_as,
    unique_email,
)
from tests.page import part, text_of

WRONG_EN = "Wrong password."


def sign_in(client: Any, email: str, password: str = PASSWORD, **kwargs: Any) -> Any:
    signals = {"email": email, "password": password, "shared": False}
    return client.post("/sign-in", json=signals, **kwargs)


def assert_is_event_stream(response: Any) -> None:
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")


class TestSignIn:
    # /core/ui/page-sign-in/title
    # /home/operations/list-my-associations/signed-out
    def test_is_titled_sign_in_or_create_an_account(self, client: Any) -> None:
        response = client.get("/")

        assert response.status_code == 200, response.text
        assert heading(response) == "Sign in or create an account"

    # /core/ui/page-sign-in/error
    def test_shows_no_wrong_password_message_until_submitted(self, client: Any) -> None:
        response = client.get("/")

        assert heading(response) == SIGN_IN_TITLE
        assert WRONG_EN not in text_of(response.text)

    # /core/ui/component-header/language
    # /core/ui/page-sign-in/header
    def test_signed_out_header_has_the_language_selector(self, client: Any) -> None:
        header = text_of(part(client.get("/").text, "header"))

        assert "English" in header
        assert "Français" in header

    # /core/ui/page-sign-in/password-submit/wrong
    # /core/operations/sign-in/wrong
    def test_wrong_password_shows_the_message(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)

        response = sign_in(client, email, "not the password")

        assert_is_event_stream(response)
        assert WRONG_EN in shown_text(response)
        assert heading(client.get("/")) == SIGN_IN_TITLE

    # /core/ui/page-sign-in/password-submit/no-account
    # /core/operations/sign-in/no-account
    def test_unknown_email_shows_the_same_message(self, client: Any) -> None:
        response = sign_in(client, unique_email("Nobody"))

        assert_is_event_stream(response)
        assert WRONG_EN in shown_text(response)

    # /core/ui/page-sign-in/password-submit/signed-in
    # /core/operations/sign-in/signed-in
    # /core/ui/page-sign-in/password-submit
    # /core/operations/general/empty
    def test_success_signs_in_and_leads_to_slash(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)

        response = sign_in(client, email)

        assert_is_event_stream(response)
        assert WRONG_EN not in shown_text(response)
        assert heading(client.get("/")) == "My associations"

    # /core/model/core/session-id
    def test_two_browsers_signed_in_as_one_user_get_different_session_ids(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(client, "Alice", email)
        other = new_client()

        sign_in(other, email)

        assert other.cookies["session"] != client.cookies["session"]
        assert signed_in_as(other) == "Alice"
        assert signed_in_as(client) == "Alice"

    # /core/operations/sign-in/signed-in
    def test_a_new_session_id_replaces_the_previous_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(client, "Alice", email)
        previous = client.cookies["session"]

        sign_in(client, email)

        assert client.cookies["session"] != previous
        stale = new_client()
        stale.cookies.set("session", previous)
        assert heading(stale.get("/")) == SIGN_IN_TITLE

    # /core/operations/sign-in/signed-in
    def test_replaces_a_session_id_planted_in_the_browser(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)
        planted = uuid.uuid4().hex
        client.cookies.set("session", planted)
        attacker = new_client()
        attacker.cookies.set("session", planted)

        response = sign_in(client, email)

        assert leaves(response)
        assert response.cookies.get("session") not in (None, planted)
        assert signed_in_as(client) == "Alice"
        assert signed_in_as(attacker) is None

    # /core/operations/sign-in/signed-in
    def test_replaces_the_id_of_an_existing_session(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)
        attacker = new_client()
        sign_up(attacker, "Mallory")
        planted = attacker.cookies.get("session")
        client.cookies.set("session", planted)

        response = sign_in(client, email)

        assert leaves(response)
        assert response.cookies.get("session") not in (None, planted)
        assert signed_in_as(client) == "Alice"
        assert signed_in_as(attacker) is None

    # /core/operations/sign-in/signed-in
    # /core/model/email/normal-email
    # /core/model/email/lowercase
    def test_ignores_the_case_of_the_email(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)

        response = sign_in(client, email.upper())

        assert WRONG_EN not in shown_text(response)
        assert signed_in_as(client) == "Alice"

    # /core/ui/page-sign-in/password-submit/no-account
    # /core/operations/sign-in/no-account
    def test_a_member_added_without_a_password_shows_the_same_message(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        manager = new_client()
        sign_up(manager, "Alice")
        association = create_association(manager)
        email = unique_email("Chloe")
        add_member(manager, association["slug"], "Chloé", email)

        response = sign_in(client, email)

        assert WRONG_EN in shown_text(response)
        assert signed_in_as(client) is None


class TestLeadsToSignIn:
    # /common/ui/general/signed-out
    # /core/ui/component-header/sign-out
    # /core/ui/component-header/sign-out-click
    def test_sign_out_leads_to_slash_signed_out(self, client: Any) -> None:
        sign_up(client, "Alice")

        response = client.post("/sign-out")

        assert redirect_of(response) == "/"
        assert signed_in_as(client) is None
