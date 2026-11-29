from collections.abc import Callable, Iterator
from datetime import UTC, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from tests.conftest import clock
from tests.core.conftest import (
    PASSWORD,
    create_association,
    shown,
    sign_in,
    sign_up,
    signed_in_as,
    signs_in_by_code,
    unique_email,
    unique_slug,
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
    # /core/operations/sign-in/new-session
    # /core/operations/general/shared-expiry
    # /core/ui/sign-in/sign-in
    def test_a_shared_sign_in_ends_6_hours_after_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert "window.location" in shown(sign_in(client, email, shared=True))
        session_id = client.cookies["session"]

        clock.shift(timedelta(hours=5, minutes=59))
        assert signed_in_as(client) == "Alice"
        clock.shift(timedelta(minutes=2))

        assert signed_in_as(client) is None
        assert not stored(session_id)

    # /core/operations/sign-in/new-session
    # /core/ui/sign-in/sign-in
    def test_a_sign_in_not_shared_lasts_past_6_hours(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert "window.location" in shown(sign_in(client, email, shared=False))

        clock.shift(timedelta(hours=7))

        assert signed_in_as(client) == "Alice"

    # /core/operations/sign-in-by-code/signed-in
    # /core/operations/sign-in/new-session
    # /core/operations/general/shared-expiry
    # /core/ui/sign-in/code-sign-in
    def test_a_shared_sign_in_by_code_ends_6_hours_after_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert "window.location" in shown(signs_in_by_code(client, email, shared=True))
        session_id = client.cookies["session"]

        clock.shift(timedelta(hours=5, minutes=59))
        assert signed_in_as(client) == "Alice"
        clock.shift(timedelta(minutes=2))

        assert signed_in_as(client) is None
        assert not stored(session_id)

    # /core/operations/sign-in-by-code/signed-in
    # /core/operations/sign-in/new-session
    # /core/ui/sign-in/code-sign-in
    def test_a_sign_in_by_code_not_shared_lasts_past_6_hours(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert "window.location" in shown(signs_in_by_code(client, email, shared=False))

        clock.shift(timedelta(hours=7))

        assert signed_in_as(client) == "Alice"

    # /core/operations/sign-in/new-session
    # /core/operations/general/shared-expiry
    def test_a_new_shared_sign_in_counts_its_6_hours_from_itself(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert "window.location" in shown(sign_in(client, email, shared=True))
        clock.shift(timedelta(hours=3))
        assert "window.location" in shown(sign_in(client, email, shared=True))

        clock.shift(timedelta(hours=3, minutes=1))
        assert signed_in_as(client) == "Alice"
        clock.shift(timedelta(hours=3))

        assert signed_in_as(client) is None

    # /core/operations/sign-in/new-session
    # /core/operations/general/shared-expiry
    def test_a_sign_in_not_shared_replaces_a_shared_session(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert "window.location" in shown(sign_in(client, email, shared=True))
        clock.shift(timedelta(hours=1))
        assert "window.location" in shown(sign_in(client, email, shared=False))

        clock.shift(timedelta(hours=7))

        assert signed_in_as(client) == "Alice"


class TestSharedExpiry:
    # /core/operations/general/shared-expiry
    def test_a_change_of_the_session_keeps_its_end(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = account(new_client)
        assert "window.location" in shown(sign_in(client, email, shared=True))
        association = create_association(client)
        clock.shift(timedelta(hours=3))
        new_slug = unique_slug()
        response = client.post(
            f"/association/{association['slug']}/identifier",
            json={"slug": new_slug},
            headers={"X-Tab": "tab-1"},
        )
        assert f"/association/{new_slug}" in shown(response)

        clock.shift(timedelta(hours=3, minutes=1))

        assert signed_in_as(client) is None

    # /core/operations/general/shared-expiry
    def test_ends_only_the_shared_session(self, client: Any, new_client: Callable[[], Any]) -> None:
        email = unique_email("Alice")
        kept = new_client()
        sign_up(kept, "Alice", email)
        assert "window.location" in shown(sign_in(client, email, PASSWORD, shared=True))
        bruno = new_client()
        assert "window.location" in shown(sign_in(bruno, account(new_client, "Bruno")))

        clock.shift(timedelta(hours=6, minutes=1))

        assert signed_in_as(client) is None
        assert signed_in_as(kept) == "Alice"
        assert signed_in_as(bruno) == "Bruno"
