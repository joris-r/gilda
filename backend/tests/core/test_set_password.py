import time
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest

from tests.conftest import clock
from tests.core.conftest import (
    PASSWORD,
    break_the_mailer,
    email_count,
    latest_code,
    legacy_access_link,
    new_code,
    patched,
    shown,
    sign_in,
    sign_in_by_code,
    sign_up,
    signed_in_as,
    signs_in_by_code,
    unique_email,
)
from tests.core.test_sign_in_code import manager_with_member
from tests.page import (
    Element,
    buttons_named,
    collapsed,
    dialog_named,
    dialog_opened_by,
    parse,
    text_of,
    user_menu_button,
    user_menu_entries,
)

NEW_PASSWORD = "battery staple"
SET = "Your password is set. Your other sessions are signed out."
SHORT = "Use at least 8 characters."
LONG = "Use at most 128 characters."
COMMON = "This password is too common. Choose another."
CONFIRM = "Confirm it's you to continue."
WRONG = "Wrong password."
PAUSED = "Too many wrong passwords. Sign in again with a code, or try again in 15 minutes."
SIGN_IN_PAUSED = "Too many wrong passwords. Sign in with a code, or try again in 15 minutes."
WRONG_CODE = "Wrong code."
INVALID = "This code is no longer valid. Send a new code."
NEW_CODE_SENT = "A new code has been sent."
NOT_SENT = "We couldn't send the code. Try again later."
GRANT = timedelta(minutes=15)


def ask(email: str) -> str:
    return f"To confirm it's you, we will send a code to {email}."


def sent(email: str) -> str:
    return f"We sent a 6-digit code to {email}. It is valid for 30 minutes."


def too_many(email: str) -> str:
    return f"Too many codes were sent to {email}. Try again in an hour."


def set_password(
    client: Any, password: str, current: str | None = None, code: str | None = None
) -> Any:
    """Submits the dialog "Set a password" or "Change my password", as the header does: Current
    password or Code only when given, as the dialog sends them only when it shows them."""
    signals = {"password": password}
    if current is not None:
        signals["currentPassword"] = current
    if code is not None:
        signals["code"] = code
    return client.post("/set-password", json=signals)


def send_password_code(client: Any, again: bool = False) -> Any:
    """Clicks "Send me a code", or with `again` "Send a new code", in the dialog "Set a
    password"."""
    return client.post("/set-password/send-code", json={"again": again})


def password_code(client: Any, email: str) -> str:
    """Sends a code from the dialog "Set a password" of `client`, waits for its email to
    `email`, and returns the code."""
    before = email_count(email)
    if before:
        time.sleep(0.01)  # Mailpit orders by Created, at millisecond precision.
    response = send_password_code(client)
    assert sent(email) in said(response), response.text
    deadline = time.monotonic() + 5
    while email_count(email) == before:
        assert time.monotonic() < deadline, f"no code was sent to {email}"
        time.sleep(0.05)
    return latest_code(email)


def said(response: Any) -> str:
    """What an action's response shows, its spaces collapsed."""
    return text_of(patched(response))


def signs_in(new_client: Callable[[], Any], email: str, password: str) -> bool:
    """Submits Sign in on a browser of its own, and tells whether it leads on, signed in."""
    return "window.location" in shown(sign_in(new_client(), email, password))


def chloe_signed_in_by_code(client: Any, new_client: Callable[[], Any]) -> tuple[Any, str]:
    """Alice adds Chloé, a user without a password, who signs in with a code; returns Chloé's
    browser and email. Her session is granted."""
    _, chloe_email = manager_with_member(client)
    chloe = new_client()
    assert "window.location" in shown(signs_in_by_code(chloe, chloe_email))
    return chloe, chloe_email


def chloe_no_longer_granted(client: Any, new_client: Callable[[], Any]) -> tuple[Any, str]:
    """Chloé, without a password, signed in with a code 15 minutes ago."""
    chloe, chloe_email = chloe_signed_in_by_code(client, new_client)
    clock.shift(GRANT)
    return chloe, chloe_email


def alice_with_a_password(client: Any) -> str:
    """Alice has a password, and her session on `client` is not granted: setting it ended the
    grant of her sign-in by code."""
    email = unique_email("Alice")
    sign_up(client, "Alice", email)
    return email


def alice_granted(client: Any, new_client: Callable[[], Any]) -> str:
    """Alice has a password, and has just signed in with a code on `client`."""
    email = unique_email("Alice")
    sign_up(new_client(), "Alice", email)
    assert "window.location" in shown(signs_in_by_code(client, email))
    return email


def wrong_current_passwords(client: Any, count: int) -> None:
    """Saves the dialog `count` times with a wrong current password, each answered
    "Wrong password."."""
    for index in range(count):
        response = set_password(client, NEW_PASSWORD, f"not the password {index}")
        assert WRONG in said(response)
        assert PAUSED not in said(response)


def labels_of(element: Element) -> list[str]:
    """The text of each label shown, in order."""
    return [collapsed(label.text) for label in element.elements("label")]


def password_dialog(page: str, entry: str) -> Element:
    return dialog_opened_by(page, user_menu_button(page, entry))


def assert_is_the_password_dialog(page: str, entry: str) -> None:
    """The menu entry `entry` opens the dialog of that name: New password and Save."""
    dialog = password_dialog(page, entry)
    assert dialog.get("id") == dialog_named(page, entry).get("id")
    labels = [label for label in dialog.elements("label") if "New password" in label.text]
    assert len(labels) == 1, dialog
    assert [i.get("type") for i in labels[0].elements("input")] == ["password"]
    assert [b.text for b in dialog.elements("button") if b.get("type") == "submit"] == ["Save"]


class TestMenu:
    # /core/ui/header/menu
    def test_with_a_password_the_menu_offers_change_my_password(self, client: Any) -> None:
        email = unique_email("Alice")
        sign_up(client, "Alice", email)
        legacy_access_link(email)

        entries = user_menu_entries(client.get("/").text)

        assert entries == [
            "Change my password",
            "Change my name",
            "Delete my account",
            "Sign out",
        ]

    # /core/ui/header/menu
    def test_without_a_password_the_menu_offers_set_a_password(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, _ = chloe_signed_in_by_code(client, new_client)

        entries = user_menu_entries(chloe.get("/").text)

        assert entries == [
            "Set a password",
            "Change my name",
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
        chloe, _ = chloe_signed_in_by_code(client, new_client)

        assert_is_the_password_dialog(chloe.get("/").text, "Set a password")

    # /core/ui/header/password
    # /core/ui/header/current
    def test_not_granted_change_my_password_asks_for_the_current_password_first(
        self, client: Any
    ) -> None:
        alice_with_a_password(client)

        dialog = password_dialog(client.get("/").text, "Change my password")

        assert labels_of(dialog) == ["Current password", "New password"]
        [current] = [label for label in dialog.elements("label") if "Current" in label.text]
        assert [i.get("type") for i in current.elements("input")] == ["password"]

    # /core/ui/header/password
    # /core/ui/header/current
    def test_granted_change_my_password_shows_no_proof(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        alice_granted(client, new_client)

        dialog = password_dialog(client.get("/").text, "Change my password")

        assert labels_of(dialog) == ["New password"]

    # /core/ui/header/password
    # /core/ui/header/code
    def test_not_granted_set_a_password_offers_to_send_a_code_first(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_no_longer_granted(client, new_client)

        dialog = password_dialog(chloe.get("/").text, "Set a password")

        assert ask(chloe_email) in dialog.text
        assert dialog.text.index(ask(chloe_email)) < dialog.text.index("New password")
        assert len(buttons_named(dialog.html, "Send me a code")) == 1
        assert labels_of(dialog) == ["New password"]

    # /core/ui/header/password
    # /core/ui/header/code
    def test_granted_set_a_password_shows_no_proof(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_signed_in_by_code(client, new_client)

        dialog = password_dialog(chloe.get("/").text, "Set a password")

        assert ask(chloe_email) not in dialog.text
        assert buttons_named(dialog.html, "Send me a code") == []
        assert labels_of(dialog) == ["New password"]


class TestSendCode:
    # /core/ui/header/send-code
    # /core/ui/header/code-sent
    # /core/ui/header/code
    # /core/operations/request-sign-in-code/sent
    def test_send_me_a_code_sends_one_to_the_users_email_and_shows_code(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_no_longer_granted(client, new_client)
        before = email_count(chloe_email)

        response = send_password_code(chloe)

        page = said(response)
        assert sent(chloe_email) in page
        assert ask(chloe_email) not in page
        fragment = parse(patched(response))
        assert "Code" in labels_of(fragment)
        assert len(buttons_named(fragment.html, "Send a new code")) == 1
        assert buttons_named(fragment.html, "Send me a code") == []
        assert NEW_CODE_SENT not in page
        deadline = time.monotonic() + 5
        while email_count(chloe_email) == before:
            assert time.monotonic() < deadline
            time.sleep(0.05)

    # /core/ui/header/code-sent
    def test_send_a_new_code_says_a_new_code_has_been_sent(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_no_longer_granted(client, new_client)
        password_code(chloe, chloe_email)

        response = send_password_code(chloe, again=True)

        assert sent(chloe_email) in said(response)
        assert NEW_CODE_SENT in said(response)

    # /core/ui/header/code-too-many
    # /core/operations/request-sign-in-code/too-many
    def test_a_sixth_code_within_the_hour_is_refused(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_no_longer_granted(client, new_client)
        for _ in range(4):
            password_code(chloe, chloe_email)
        before = email_count(chloe_email)

        response = send_password_code(chloe)

        assert too_many(chloe_email) in said(response)
        assert email_count(chloe_email) == before

    # /core/ui/header/code-not-sent
    # /core/operations/request-sign-in-code/not-sent
    def test_a_code_that_cannot_be_sent_shows_the_message(
        self, client: Any, new_client: Callable[[], Any], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        chloe, chloe_email = chloe_no_longer_granted(client, new_client)
        break_the_mailer(monkeypatch)

        response = send_password_code(chloe)

        assert NOT_SENT in said(response)
        assert sent(chloe_email) not in said(response)


class TestSetPassword:
    # /core/operations/set-password/set
    # /core/ui/header/set
    def test_changes_the_password_and_signs_out_only_the_users_other_sessions(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)
        other = new_client()
        assert signs_in(lambda: other, email, PASSWORD)
        bruno = new_client()
        bruno_email = unique_email("Bruno")
        sign_up(bruno, "Bruno", bruno_email)

        response = set_password(client, NEW_PASSWORD, PASSWORD)

        assert SET in said(response)
        assert signed_in_as(client) == "Alice"
        assert signed_in_as(other) is None
        assert signed_in_as(bruno) == "Bruno"
        assert signs_in(new_client, email, NEW_PASSWORD)
        assert not signs_in(new_client, email, PASSWORD)
        assert signs_in(new_client, bruno_email, PASSWORD)

    # /core/operations/set-password/set
    # /core/operations/set-password/granted
    # /core/ui/header/set
    def test_a_user_without_a_password_sets_one_and_the_menu_then_offers_to_change_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_signed_in_by_code(client, new_client)
        assert not signs_in(new_client, chloe_email, NEW_PASSWORD)

        response = set_password(chloe, NEW_PASSWORD)

        assert SET in said(response)
        assert signed_in_as(chloe) == "Chloé"
        assert signs_in(new_client, chloe_email, NEW_PASSWORD)
        page = chloe.get("/").text
        entries = user_menu_entries(page)
        assert "Change my password" in entries
        assert "Set a password" not in entries
        assert labels_of(password_dialog(page, "Change my password")) == [
            "Current password",
            "New password",
        ]

    # /core/operations/set-password/set
    def test_a_password_of_8_characters_is_set(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)

        response = set_password(client, "8 chars!", PASSWORD)

        assert SET in said(response)
        assert signs_in(new_client, email, "8 chars!")

    # /core/operations/set-password/short-password
    # /core/ui/header/short
    def test_a_password_of_7_characters_is_refused_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)
        other = new_client()
        assert signs_in(lambda: other, email, PASSWORD)

        response = set_password(client, "1234567", PASSWORD)

        page = said(response)
        assert SHORT in page
        assert SET not in page
        assert signed_in_as(client) == "Alice"
        assert signed_in_as(other) == "Alice"
        assert signs_in(new_client, email, PASSWORD)
        assert not signs_in(new_client, email, "1234567")

    # /core/operations/set-password/short-password
    def test_a_short_password_is_refused_before_its_proof_is_read(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)

        for index in range(10):
            response = set_password(client, "1234567", f"not the password {index}")
            assert SHORT in said(response)
            assert WRONG not in said(response)
        no_proof = set_password(client, "1234567")

        assert SHORT in said(no_proof)
        assert CONFIRM not in said(no_proof)
        assert SET in said(set_password(client, NEW_PASSWORD, PASSWORD))
        assert signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/set-password/long-password
    # /core/ui/header/long
    def test_a_password_of_129_characters_is_refused_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)
        other = new_client()
        assert signs_in(lambda: other, email, PASSWORD)

        response = set_password(client, "\U0001f600" * 129, PASSWORD)

        page = said(response)
        assert LONG in page
        assert SET not in page
        assert signed_in_as(client) == "Alice"
        assert signed_in_as(other) == "Alice"
        assert signs_in(new_client, email, PASSWORD)

    # /core/operations/set-password/long-password
    def test_a_long_password_is_refused_before_its_proof_is_read(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)

        for index in range(10):
            response = set_password(client, "x" * 129, f"not the password {index}")
            assert LONG in said(response)
            assert WRONG not in said(response)
        no_proof = set_password(client, "x" * 129)

        assert LONG in said(no_proof)
        assert CONFIRM not in said(no_proof)
        assert SET in said(set_password(client, NEW_PASSWORD, PASSWORD))
        assert signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/set-password/long-password
    # /core/operations/set-password/set
    @pytest.mark.parametrize("password", ["x" * 128, "\U0001f600" * 128])
    def test_a_password_of_128_characters_is_set(
        self, client: Any, new_client: Callable[[], Any], password: str
    ) -> None:
        email = alice_with_a_password(client)

        response = set_password(client, password, PASSWORD)

        assert SET in said(response)
        assert signs_in(new_client, email, password)
        assert not signs_in(new_client, email, PASSWORD)


class TestCommonPassword:
    # /core/operations/set-password/common-password
    # /core/ui/header/common
    @pytest.mark.parametrize(
        "password",
        [
            "password1",  # near the top of the list
            "crossroad",  # its last entry of at least 8 characters
            "ganja123",  # an entry of exactly 8 characters
        ],
    )
    def test_a_common_password_is_refused_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any], password: str
    ) -> None:
        email = alice_with_a_password(client)
        other = new_client()
        assert signs_in(lambda: other, email, PASSWORD)

        response = set_password(client, password, PASSWORD)

        page = said(response)
        assert COMMON in page
        assert SET not in page
        assert signed_in_as(client) == "Alice"
        assert signed_in_as(other) == "Alice"
        assert signs_in(new_client, email, PASSWORD)
        assert not signs_in(new_client, email, password)

    # /core/operations/set-password/common-password
    @pytest.mark.parametrize("password", ["PaSsWoRd1", "CROSSROAD", "Ganja123"])
    def test_a_common_password_in_other_case_is_refused(
        self, client: Any, new_client: Callable[[], Any], password: str
    ) -> None:
        email = alice_with_a_password(client)

        response = set_password(client, password, PASSWORD)

        assert COMMON in said(response)
        assert signs_in(new_client, email, PASSWORD)

    # /core/operations/set-password/common-password
    # /core/operations/set-password/set
    def test_a_password_that_only_contains_a_common_one_is_set(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)

        response = set_password(client, "my crossroad", PASSWORD)

        assert SET in said(response)
        assert signs_in(new_client, email, "my crossroad")

    # /core/operations/set-password/common-password
    def test_a_common_password_is_refused_before_its_proof_is_read(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)

        for index in range(10):
            response = set_password(client, "password1", f"not the password {index}")
            assert COMMON in said(response)
            assert WRONG not in said(response)
        no_proof = set_password(client, "password1")

        assert COMMON in said(no_proof)
        assert CONFIRM not in said(no_proof)
        assert SET in said(set_password(client, NEW_PASSWORD, PASSWORD))
        assert signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/set-password/common-password
    # /core/operations/set-password/granted
    def test_a_user_without_a_password_cannot_set_a_common_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_signed_in_by_code(client, new_client)

        response = set_password(chloe, "password1")

        assert COMMON in said(response)
        assert SET not in said(response)
        assert not signs_in(new_client, chloe_email, "password1")
        assert SET in said(set_password(chloe, NEW_PASSWORD))


class TestGrant:
    # /core/operations/sign-in-by-code/grant
    # /core/operations/set-password/granted
    def test_14_minutes_after_a_sign_in_by_code_no_proof_is_needed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_granted(client, new_client)
        clock.shift(timedelta(minutes=14, seconds=59))

        response = set_password(client, NEW_PASSWORD)

        assert SET in said(response)
        assert signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/sign-in-by-code/grant
    # /core/operations/set-password/no-proof
    # /core/ui/header/no-proof
    def test_15_minutes_after_a_sign_in_by_code_the_current_password_is_asked(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_granted(client, new_client)
        clock.shift(GRANT)

        response = set_password(client, NEW_PASSWORD)

        page = said(response)
        assert CONFIRM in page
        assert SET not in page
        assert "Current password" in labels_of(parse(patched(response)))
        assert signs_in(new_client, email, PASSWORD)
        assert not signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/set-password/granted
    def test_granted_a_wrong_current_password_is_not_read(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_granted(client, new_client)

        response = set_password(client, NEW_PASSWORD, "not the password")

        assert SET in said(response)
        assert signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/sign-in/new-session
    # /core/operations/set-password/no-proof
    def test_a_session_opened_with_a_password_is_not_granted(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(new_client())
        assert signs_in(lambda: client, email, PASSWORD)

        response = set_password(client, NEW_PASSWORD)

        assert CONFIRM in said(response)
        assert signs_in(new_client, email, PASSWORD)

    # /core/operations/set-password/set
    # /core/operations/set-password/no-proof
    def test_setting_a_password_ends_the_grant(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_granted(client, new_client)
        assert SET in said(set_password(client, NEW_PASSWORD))

        response = set_password(client, "horse battery")

        assert CONFIRM in said(response)
        assert signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/sign-in-by-code/grant
    # /core/operations/set-password/no-proof
    def test_the_grant_is_only_the_sessions_the_code_opened(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(new_client())
        assert signs_in(lambda: client, email, PASSWORD)
        assert "window.location" in shown(signs_in_by_code(new_client(), email))

        response = set_password(client, NEW_PASSWORD)

        assert CONFIRM in said(response)
        assert signs_in(new_client, email, PASSWORD)


class TestCurrentPassword:
    # /core/operations/set-password/no-proof
    # /core/operations/general/refused
    def test_without_the_current_password_it_is_refused_and_counts_no_failure(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)
        other = new_client()
        assert signs_in(lambda: other, email, PASSWORD)

        for _ in range(10):
            assert CONFIRM in said(set_password(client, NEW_PASSWORD))

        assert signed_in_as(other) == "Alice"
        assert signs_in(new_client, email, PASSWORD)
        assert SET in said(set_password(client, NEW_PASSWORD, PASSWORD))

    # /core/operations/set-password/no-proof
    def test_a_code_is_no_proof_for_a_user_with_a_password(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)
        code = new_code(new_client(), email)

        response = set_password(client, NEW_PASSWORD, code=code)

        assert CONFIRM in said(response)
        assert signs_in(new_client, email, PASSWORD)

    # /core/operations/set-password/wrong-password
    # /core/ui/header/wrong-password
    def test_a_wrong_current_password_is_refused_and_changes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)
        other = new_client()
        assert signs_in(lambda: other, email, PASSWORD)

        response = set_password(client, NEW_PASSWORD, "not the password")

        assert WRONG in said(response)
        assert SET not in said(response)
        assert signed_in_as(other) == "Alice"
        assert signs_in(new_client, email, PASSWORD)
        assert not signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/set-password/paused
    # /core/operations/set-password/wrong-password
    # /core/ui/header/paused
    # /core/operations/general/refused
    def test_ten_wrong_current_passwords_pause_the_change_for_15_minutes(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)
        wrong_current_passwords(client, 5)
        clock.shift(timedelta(minutes=10))
        wrong_current_passwords(client, 5)

        paused = set_password(client, NEW_PASSWORD, PASSWORD)

        assert PAUSED in said(paused)
        assert WRONG not in said(paused)
        clock.shift(timedelta(minutes=5, seconds=1))
        assert SET in said(set_password(client, NEW_PASSWORD, PASSWORD))
        assert signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/set-password/paused
    def test_nine_wrong_current_passwords_do_not_pause_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)
        wrong_current_passwords(client, 9)

        response = set_password(client, NEW_PASSWORD, PASSWORD)

        assert SET in said(response)
        assert signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/set-password/wrong-password
    # /core/operations/sign-in/paused
    def test_wrong_current_passwords_pause_sign_in(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)
        wrong_current_passwords(client, 10)

        response = sign_in(new_client(), email, PASSWORD)

        assert SIGN_IN_PAUSED in shown(response)

    # /core/operations/set-password/paused
    def test_wrong_passwords_on_sign_in_pause_the_change(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)
        mallory = new_client()
        for index in range(10):
            assert WRONG in shown(sign_in(mallory, email, f"not the password {index}"))

        response = set_password(client, NEW_PASSWORD, PASSWORD)

        assert PAUSED in said(response)
        assert not signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/set-password/granted
    # /core/operations/set-password/paused
    def test_a_paused_user_who_signs_in_by_code_changes_the_password_without_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(new_client())
        mallory = new_client()
        for index in range(10):
            assert WRONG in shown(sign_in(mallory, email, f"not the password {index}"))
        assert "window.location" in shown(signs_in_by_code(client, email))

        response = set_password(client, NEW_PASSWORD)

        assert SET in said(response)
        clock.shift(timedelta(minutes=15, seconds=1))
        assert signs_in(new_client, email, NEW_PASSWORD)

    # /core/operations/set-password/proved
    def test_a_change_with_the_current_password_keeps_the_users_sign_in_code(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = alice_with_a_password(client)
        elsewhere = new_client()
        code = new_code(elsewhere, email)

        assert SET in said(set_password(client, NEW_PASSWORD, PASSWORD))

        assert "window.location" in shown(sign_in_by_code(elsewhere, email, code))
        assert signed_in_as(elsewhere) == "Alice"


class TestCode:
    # /core/operations/set-password/no-proof
    # /core/ui/header/no-proof
    def test_without_a_code_it_is_refused_and_offers_to_send_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_no_longer_granted(client, new_client)

        response = set_password(chloe, NEW_PASSWORD)

        assert CONFIRM in said(response)
        assert ask(chloe_email) in said(response)
        assert len(buttons_named(patched(response), "Send me a code")) == 1
        assert not signs_in(new_client, chloe_email, NEW_PASSWORD)
        assert "Set a password" in user_menu_entries(chloe.get("/").text)

    # /core/operations/set-password/proved
    # /core/operations/set-password/set
    def test_the_code_sent_sets_the_password_and_is_deleted(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_no_longer_granted(client, new_client)
        other = new_client()
        assert "window.location" in shown(signs_in_by_code(other, chloe_email))
        clock.shift(GRANT)
        code = password_code(chloe, chloe_email)

        response = set_password(chloe, NEW_PASSWORD, code=code)

        assert SET in said(response)
        assert signed_in_as(chloe) == "Chloé"
        assert signed_in_as(other) is None
        assert signs_in(new_client, chloe_email, NEW_PASSWORD)
        assert INVALID in shown(sign_in_by_code(new_client(), chloe_email, code))

    # /core/operations/set-password/invalid
    # /core/ui/header/invalid
    def test_without_a_code_sent_it_is_refused(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_no_longer_granted(client, new_client)

        response = set_password(chloe, NEW_PASSWORD, code="123456")

        assert INVALID in said(response)
        assert not signs_in(new_client, chloe_email, NEW_PASSWORD)

    # /core/operations/set-password/invalid
    def test_an_expired_code_is_refused(self, client: Any, new_client: Callable[[], Any]) -> None:
        chloe, chloe_email = chloe_no_longer_granted(client, new_client)
        code = password_code(chloe, chloe_email)
        clock.shift(timedelta(minutes=31))

        response = set_password(chloe, NEW_PASSWORD, code=code)

        assert INVALID in said(response)
        assert not signs_in(new_client, chloe_email, NEW_PASSWORD)

    # /core/operations/set-password/wrong-code
    # /core/ui/header/wrong-code
    def test_a_wrong_code_is_refused_and_four_wrong_codes_keep_the_code(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_no_longer_granted(client, new_client)
        code = password_code(chloe, chloe_email)
        wrong = "000000" if code != "000000" else "111111"

        for _ in range(4):
            response = set_password(chloe, NEW_PASSWORD, code=wrong)
            assert WRONG_CODE in said(response)
            assert SET not in said(response)
        assert not signs_in(new_client, chloe_email, NEW_PASSWORD)

        assert SET in said(set_password(chloe, NEW_PASSWORD, code=code))

    # /core/operations/set-password/wrong-code
    # /core/operations/set-password/invalid
    def test_after_five_wrong_codes_the_code_is_no_longer_valid(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        chloe, chloe_email = chloe_no_longer_granted(client, new_client)
        code = password_code(chloe, chloe_email)
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            assert WRONG_CODE in said(set_password(chloe, NEW_PASSWORD, code=wrong))

        response = set_password(chloe, NEW_PASSWORD, code=code)

        assert INVALID in said(response)
        assert not signs_in(new_client, chloe_email, NEW_PASSWORD)
