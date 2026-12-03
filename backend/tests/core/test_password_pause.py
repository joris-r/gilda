import asyncio
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import httpx

from tests.conftest import DATASTAR, clock
from tests.core.conftest import (
    PASSWORD,
    add_member,
    create_association,
    patched,
    sign_in,
    sign_up,
    signed_in_as,
    unique_email,
)
from tests.page import text_of

WRONG = "Wrong password."
PAUSED = "Too many wrong passwords. Sign in with a code, or try again in 15 minutes."


def shown_text(response: Any) -> str:
    """What an action's response shows, its spaces collapsed."""
    return text_of(patched(response))


def wrong_passwords(client: Any, email: str, count: int) -> None:
    """Types `count` wrong passwords for `email`, its case changing every other time, each one
    answered "Wrong password."."""
    for index in range(count):
        typed = email.upper() if index % 2 else email
        response = sign_in(client, typed, f"not the password {index}")
        assert WRONG in shown_text(response)
        assert PAUSED not in shown_text(response)


def sign_in_together(server: Any, email: str, passwords: list[str]) -> list[httpx.Response]:
    """Submits Sign in for `email` once per password, all at the same time, each from its own
    browser."""

    async def one(password: str) -> httpx.Response:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=server.app),
            base_url=str(server.base_url),
            headers=DATASTAR,
        ) as browser:
            signals = {"email": email, "password": password, "shared": False}
            return await browser.post("/sign-in", json=signals)

    async def every() -> list[httpx.Response]:
        return list(await asyncio.gather(*(one(password) for password in passwords)))

    responses: list[httpx.Response] = server.blocking_portal.call(every)
    return responses


class TestPasswordPause:
    # /core/operations/sign-in/paused
    # /core/operations/sign-in/wrong
    # /core/ui/sign-in/paused
    # /core/operations/general/refused
    def test_ten_wrong_passwords_pause_sign_in_for_15_minutes(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)
        bruno = unique_email("Bruno")
        sign_up(new_client(), "Bruno", bruno)
        wrong_passwords(client, email, 5)
        clock.shift(timedelta(minutes=10))
        wrong_passwords(client, email, 5)

        response = sign_in(client, email)

        assert PAUSED in shown_text(response)
        assert WRONG not in shown_text(response)
        assert signed_in_as(client) is None
        for index in range(5):
            assert PAUSED in shown_text(sign_in(client, email, f"still not it {index}"))
        other = new_client()
        assert "window.location" in patched(sign_in(other, bruno))
        assert signed_in_as(other) == "Bruno"

        clock.shift(timedelta(minutes=5, seconds=1))

        response = sign_in(client, email.upper())
        assert PAUSED not in shown_text(response)
        assert "window.location" in patched(response)
        assert signed_in_as(client) == "Alice"

    # /core/operations/sign-in/paused
    # /core/operations/sign-in/wrong
    def test_nine_wrong_passwords_do_not_pause(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)
        wrong_passwords(client, email, 9)
        clock.shift(timedelta(minutes=14))

        response = sign_in(client, email, PASSWORD)

        assert PAUSED not in shown_text(response)
        assert "window.location" in patched(response)
        assert signed_in_as(client) == "Alice"

    # /core/operations/sign-in/long-password
    # /core/ui/sign-in/wrong
    def test_a_password_of_129_characters_is_refused_and_counts_as_no_wrong_password(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)

        for index in range(12):
            response = sign_in(client, email, f"{index:03}" + "\U0001f600" * 126)
            assert WRONG in shown_text(response)
            assert PAUSED not in shown_text(response)
        response = sign_in(client, email, PASSWORD)

        assert PAUSED not in shown_text(response)
        assert "window.location" in patched(response)
        assert signed_in_as(client) == "Alice"

    # /core/operations/sign-in/wrong
    # /core/operations/sign-in/paused
    def test_wrong_passwords_of_128_characters_pause_sign_in(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)
        for index in range(10):
            assert WRONG in shown_text(sign_in(client, email, f"{index:03}" + "x" * 125))

        response = sign_in(client, email)

        assert PAUSED in shown_text(response)
        assert signed_in_as(client) is None

    # /core/operations/sign-in/wrong
    # /core/operations/sign-in/paused
    def test_an_email_without_a_password_never_pauses(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        manager = new_client()
        sign_up(manager, "Alice")
        association = create_association(manager)
        chloe = unique_email("Chloe")
        add_member(manager, association["slug"], "Chloé", chloe)

        for email in (unique_email("Nobody"), chloe):
            wrong_passwords(client, email, 11)

    # /core/operations/sign-in/paused
    # /core/operations/sign-in/wrong
    def test_wrong_passwords_typed_at_the_same_time_do_not_get_past_the_pause(
        self, server: Any, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)
        wrong_passwords(client, email, 9)

        responses = sign_in_together(server, email, [f"guess {index}" for index in range(8)])

        shown = [shown_text(response) for response in responses]
        assert sum(WRONG in text for text in shown) == 1
        assert sum(PAUSED in text for text in shown) == 7
