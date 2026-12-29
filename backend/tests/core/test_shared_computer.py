from collections.abc import Callable, Iterator
from datetime import UTC, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from tests.conftest import clock
from tests.core.conftest import (
    PASSWORD,
    leaves,
    redirect_of,
    shown_text,
    sign_in,
    sign_up,
    signed_in_as,
    signs_in_by_code,
    unique_email,
)
from tests.core.test_session_in_flight import stored

PARIS = ZoneInfo("Europe/Paris")


@pytest.fixture(autouse=True)
def noon_in_paris() -> Iterator[None]:
    """Each test starts at noon in Paris, so that its hours stay within one Paris date."""
    clock.move_to(datetime.combine(clock.today("Europe/Paris"), time(12), PARIS))
    yield
    clock.move_to(datetime.now(UTC))


def account(new_client: Callable[[], Any], name: str = "Alice") -> str:
    """Creates the account of `name`, with PASSWORD, on a browser of its own; returns its
    email."""
    email = unique_email(name)
    sign_up(new_client(), name, email)
    return email


class TestSharedSignIn:
    # /core/api-server/use-session/request
    # /core/api-server/use-session/used
    # /core/api-server/use-session/ended
    # /core/operations/sign-in/signed-in
    # /core/operations/use-session/ended
    # /core/ui/page-sign-in/password-submit
    # /core/model/session/ended
    # /core/operations/use-session/used
    def test_a_shared_sign_in_ends_6_hours_after_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert leaves(sign_in(client, email, shared=True))
        session_id = client.cookies["session"]

        clock.shift(timedelta(hours=5, minutes=59))
        assert signed_in_as(client) == "Alice"
        clock.shift(timedelta(minutes=2))

        assert signed_in_as(client) is None
        assert not stored(session_id)

    # /core/api-server/use-session/request
    def test_a_path_that_leads_nowhere_leaves_an_ended_session_stored(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert leaves(sign_in(client, email, shared=True))
        session_id = client.cookies["session"]
        clock.shift(timedelta(hours=6, minutes=1))

        assert client.get("/nothing-here").status_code == 404
        assert stored(session_id)

        assert signed_in_as(client) is None
        assert not stored(session_id)

    # /core/operations/sign-in/signed-in
    # /core/ui/page-sign-in/password-submit
    # /core/model/session/ended
    def test_a_sign_in_not_shared_lasts_past_6_hours(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert leaves(sign_in(client, email, shared=False))

        clock.shift(timedelta(hours=7))

        assert signed_in_as(client) == "Alice"

    # /core/operations/sign-in-by-code/existing
    # /core/model/session/ended
    # /core/operations/use-session/ended
    # /core/ui/page-sign-in/code-submit
    def test_a_shared_sign_in_by_code_ends_6_hours_after_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert leaves(signs_in_by_code(client, email, shared=True))
        session_id = client.cookies["session"]

        clock.shift(timedelta(hours=5, minutes=59))
        assert signed_in_as(client) == "Alice"
        clock.shift(timedelta(minutes=2))

        assert signed_in_as(client) is None
        assert not stored(session_id)

    # /core/operations/sign-in-by-code/existing
    # /core/ui/page-sign-in/code-submit
    def test_a_sign_in_by_code_not_shared_lasts_past_6_hours(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert leaves(signs_in_by_code(client, email, shared=False))

        clock.shift(timedelta(hours=7))

        assert signed_in_as(client) == "Alice"

    # /core/operations/sign-in/signed-in
    # /core/operations/use-session/ended
    def test_a_new_shared_sign_in_counts_its_6_hours_from_itself(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert leaves(sign_in(client, email, shared=True))
        clock.shift(timedelta(hours=3))
        assert leaves(sign_in(client, email, shared=True))

        clock.shift(timedelta(hours=3, minutes=1))
        assert signed_in_as(client) == "Alice"
        clock.shift(timedelta(hours=3))

        assert signed_in_as(client) is None

    # /core/operations/sign-in/signed-in
    # /core/operations/use-session/ended
    def test_a_sign_in_not_shared_replaces_a_shared_session(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert leaves(sign_in(client, email, shared=True))
        clock.shift(timedelta(hours=1))
        assert leaves(sign_in(client, email, shared=False))

        clock.shift(timedelta(hours=7))

        assert signed_in_as(client) == "Alice"


class TestSharedExpiry:
    # /core/operations/use-session/ended
    def test_a_change_of_the_session_keeps_its_end(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert leaves(signs_in_by_code(client, email, shared=True))
        clock.shift(timedelta(minutes=10))
        # It ends the session's grant.
        response = client.post("/set-password", json={"password": "battery staple"})
        assert "Your password is set." in shown_text(response)
        clock.shift(timedelta(hours=5, minutes=49))
        assert signed_in_as(client) == "Alice"

        clock.shift(timedelta(minutes=1))

        assert signed_in_as(client) is None

    # /core/operations/use-session/ended
    # /core/operations/use-session/used
    def test_ends_only_the_shared_session(self, client: Any, new_client: Callable[[], Any]) -> None:
        email = unique_email("Alice")
        kept = new_client()
        sign_up(kept, "Alice", email)
        assert leaves(sign_in(client, email, PASSWORD, shared=True))
        bruno = new_client()
        assert leaves(sign_in(bruno, account(new_client, "Bruno")))

        clock.shift(timedelta(hours=6, minutes=1))

        assert signed_in_as(client) is None
        assert signed_in_as(kept) == "Alice"
        assert signed_in_as(bruno) == "Bruno"


class TestUnknownSession:
    # /core/operations/use-session/unknown
    # /core/api-server/use-session/unknown
    def test_a_session_id_that_no_session_has_is_signed_out(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        sign_up(new_client(), "Alice")
        client.cookies.set("session", "0123456789abcdef" * 4)

        assert signed_in_as(client) is None
        assert redirect_of(client.post("/display-name", json={"displayName": "Alicia"})) == "/"
