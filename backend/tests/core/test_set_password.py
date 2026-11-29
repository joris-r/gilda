from collections.abc import Callable
from typing import Any

from tests.core.conftest import (
    ask_for_link,
    latest_access_token,
    open_link,
    patched,
    shown,
    sign_in,
    sign_up,
    signed_in_as,
    unique_email,
)
from tests.core.test_access_link import manager_with_member
from tests.page import (
    dialog_named,
    dialog_opened_by,
    text_of,
    user_menu_button,
    user_menu_entries,
)

NEW_PASSWORD = "battery staple"
SET = "Your password is set. Your other sessions are signed out."
SHORT = "Use at least 8 characters."


def set_password(client: Any, password: str) -> Any:
    """Submits the dialog "Set a password" or "Change my password", as the header does."""
    return client.post("/set-password", json={"password": password})


def signs_in(new_client: Callable[[], Any], email: str, password: str) -> bool:
    """Submits Sign in on a browser of its own, and tells whether it leads on, signed in."""
    return "window.location" in shown(sign_in(new_client(), email, password))


def chloe_signed_in_by_link(client: Any, new_client: Callable[[], Any]) -> tuple[Any, str]:
    """Alice adds Chloé, a user without a password, who signs in with her sign-in link; returns
    Chloé's browser and email."""
    _, _, chloe_email = manager_with_member(client)
    chloe = new_client()
    ask_for_link(chloe, chloe_email)
    assert "window.location" in shown(open_link(chloe, latest_access_token(chloe_email)))
    return chloe, chloe_email


def assert_is_the_password_dialog(page: str, entry: str) -> None:
    """The menu entry `entry` opens the dialog of that name: New password and Save."""
    dialog = dialog_opened_by(page, user_menu_button(page, entry))
    assert dialog.get("id") == dialog_named(page, entry).get("id")
    labels = [label for label in dialog.elements("label") if "New password" in label.text]
    assert len(labels) == 1, dialog
    assert [i.get("type") for i in labels[0].elements("input")] == ["password"]
    assert [b.text for b in dialog.elements("button") if b.get("type") == "submit"] == ["Save"]


class TestMenu:
    # /core/ui/header/menu
    def test_with_a_password_and_a_link_the_menu_offers_change_my_password(
        self, client: Any
    ) -> None:
        email = unique_email("Alice")
        sign_up(client, "Alice", email)
        ask_for_link(client, email)

        entries = user_menu_entries(client.get("/").text)

        assert entries == [
            "Change my password",
            "Revoke my sign-in link",
            "Delete my account",
            "Sign out",
        ]

    # /core/ui/header/menu
    def test_without_a_password_the_menu_offers_set_a_password(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, _ = chloe_signed_in_by_link(client, new_client)

        entries = user_menu_entries(chloe.get("/").text)

        assert entries == [
            "Set a password",
            "Revoke my sign-in link",
            "Delete my account",
            "Sign out",
        ]


class TestDialog:
    # /core/ui/header/password
    def test_change_my_password_opens_its_dialog(self, client: Any) -> None:
        sign_up(client, "Alice")

        assert_is_the_password_dialog(client.get("/").text, "Change my password")

    # /core/ui/header/password
    def test_set_a_password_opens_its_dialog(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, _ = chloe_signed_in_by_link(client, new_client)

        assert_is_the_password_dialog(chloe.get("/").text, "Set a password")


class TestSetPassword:
    # /core/operations/set-password/set
    # /core/ui/header/set
    def test_changes_the_password_and_signs_out_only_the_users_other_sessions(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(client, "Alice", email)
        other = new_client()
        assert signs_in(lambda: other, email, "correct horse")
        bruno = new_client()
        bruno_email = unique_email("Bruno")
        sign_up(bruno, "Bruno", bruno_email)

        response = set_password(client, NEW_PASSWORD)

        assert SET in text_of(patched(response))
        assert signed_in_as(client) == "Alice"
        assert signed_in_as(other) is None
        assert signed_in_as(bruno) == "Bruno"
        assert signs_in(new_client, email, NEW_PASSWORD)
        assert not signs_in(new_client, email, "correct horse")
        assert signs_in(new_client, bruno_email, "correct horse")

    # /core/operations/set-password/set
    # /core/ui/header/set
    def test_a_user_without_a_password_sets_one_and_the_menu_then_offers_to_change_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_signed_in_by_link(client, new_client)
        assert not signs_in(new_client, chloe_email, NEW_PASSWORD)

        response = set_password(chloe, NEW_PASSWORD)

        assert SET in text_of(patched(response))
        assert signed_in_as(chloe) == "Chloé"
        assert signs_in(new_client, chloe_email, NEW_PASSWORD)
        entries = user_menu_entries(chloe.get("/").text)
        assert "Change my password" in entries
        assert "Set a password" not in entries

    # /core/operations/set-password/set
    def test_a_password_of_8_characters_is_set(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(client, "Alice", email)

        response = set_password(client, "12345678")

        assert SET in text_of(patched(response))
        assert signs_in(new_client, email, "12345678")

    # /core/operations/set-password/short-password
    # /core/ui/header/short
    def test_a_password_of_7_characters_is_refused_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(client, "Alice", email)
        other = new_client()
        assert signs_in(lambda: other, email, "correct horse")

        response = set_password(client, "1234567")

        page = text_of(patched(response))
        assert SHORT in page
        assert SET not in page
        assert signed_in_as(client) == "Alice"
        assert signed_in_as(other) == "Alice"
        assert signs_in(new_client, email, "correct horse")
        assert not signs_in(new_client, email, "1234567")
