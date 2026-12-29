import asyncio
import json
from collections.abc import Callable
from typing import Any
from unittest.mock import patch

import httpx
import pytest

from gilda.core.sessions import SessionBackend
from tests.conftest import DATASTAR
from tests.core.conftest import (
    create_association,
    leaves,
    names_listed,
    redirect_of,
    run_sql,
    shown_text,
    sign_in,
    sign_up,
    signed_in_as,
    signs_in_by_code,
    unique_email,
    unique_slug,
    user_id_of,
)

HELD_HEADER = "x-test-held"


def hold(
    server: Any, client: Any, path: str, signals: dict[str, Any] | None = None
) -> Callable[[], httpx.Response]:
    """Sends a request of `client`'s browser, the action `path` with `signals` or else the page
    `path`, that has loaded its session once this returns, and is held there. The function returned
    lets it finish, gives the browser the cookies its response sets, and returns that response."""
    loaded = asyncio.Event()
    release = asyncio.Event()

    load = SessionBackend.load_from_connection

    async def load_then_wait(backend: SessionBackend, connection: Any) -> Any:
        data = await load(backend, connection)
        if HELD_HEADER in connection.headers:
            loaded.set()
            await release.wait()
        return data

    async def send() -> httpx.Response:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=server.app),
            base_url=str(client.base_url),
            cookies=client.cookies,
        ) as browser:
            if signals is None:
                return await browser.get(path, headers={HELD_HEADER: "1"})
            return await browser.post(
                path,
                content=json.dumps(signals).encode(),
                headers={"content-type": "application/json", HELD_HEADER: "1", **DATASTAR},
            )

    async def until_loaded() -> None:
        await asyncio.wait_for(loaded.wait(), 10)

    portal = server.blocking_portal
    with patch.object(SessionBackend, "load_from_connection", load_then_wait):
        future = portal.start_task_soon(send)
        try:
            portal.call(until_loaded)
        except TimeoutError:
            portal.call(release.set)
            raise

    def finish() -> httpx.Response:
        portal.call(release.set)
        response: httpx.Response = future.result(timeout=10)
        client.cookies.extract_cookies(response)
        return response

    return finish


def hold_unchanging(server: Any, client: Any) -> Callable[[], None]:
    """Holds a request that changes nothing in its session: a Sign in refused. The function
    returned lets it finish, and checks that it was answered with its refusal."""
    signals = {"email": unique_email("Nobody"), "password": "x", "shared": False}
    finish = hold(server, client, "/sign-in", signals)

    def finished() -> None:
        response = finish()
        assert not leaves(response)
        # /core/operations/sign-in/no-account
        assert "Wrong password." in shown_text(response)

    return finished


def hold_changing(server: Any, client: Any) -> Callable[[], None]:
    """Holds a request that may change its session: the first page opened after a sign-in by
    code, which offers to set a password, once. The function returned lets it finish."""
    finish = hold(server, client, "/")

    def finished() -> None:
        assert finish().status_code == 200

    return finished


HOLDERS = pytest.mark.parametrize("holder", [hold_unchanging, hold_changing])


def opens_account(client: Any, name: str) -> str:
    """Creates the account of `name` with a code on `client`, which has opened no page since;
    returns its email."""
    email = unique_email(name)
    assert leaves(signs_in_by_code(client, email, name))
    return email


def stored(session_id: str) -> bool:
    """Whether a session with this id is stored."""
    count = run_sql("SELECT count(*) FROM user_session WHERE session_id = :id", id=session_id)
    return bool(count)


def deleted_user(user_id: str) -> str:
    """The display name of a user whose account is deleted, then when it was, read from the
    database: no screen shows them."""
    return str(
        run_sql(
            "SELECT display_name || ', ' || deleted_at FROM user_account WHERE id = :id",
            id=user_id,
        )
    )


class TestStaysDeleted:
    # /core/operations/sign-out/signed-out
    @HOLDERS
    def test_sign_out_holds_while_a_request_of_the_session_is_in_flight(
        self, server: Any, client: Any, holder: Callable[[Any, Any], Callable[[], None]]
    ) -> None:
        opens_account(client, "Alice")
        session_id = client.cookies["session"]
        finish = holder(server, client)

        assert client.post("/sign-out").status_code == 200
        finish()

        assert not stored(session_id)
        assert signed_in_as(client) is None

    # /core/operations/sign-in/signed-in
    @HOLDERS
    def test_signing_in_holds_while_a_request_of_the_former_session_is_in_flight(
        self,
        server: Any,
        client: Any,
        new_client: Callable[[], Any],
        holder: Callable[[Any, Any], Callable[[], None]],
    ) -> None:
        bob = sign_up(new_client(), "Bob")
        opens_account(client, "Alice")
        former = client.cookies["session"]
        finish = holder(server, client)

        assert leaves(sign_in(client, bob["email"]))
        finish()

        assert not stored(former)
        assert signed_in_as(client) == "Bob"

    # /core/operations/delete-account/deleted
    def test_deleting_the_account_holds_while_a_request_of_its_session_is_in_flight(
        self, server: Any, client: Any
    ) -> None:
        sign_up(client, "Alice")
        session_id = client.cookies["session"]
        finish = hold_unchanging(server, client)

        assert client.post("/delete-account").status_code == 200
        finish()

        assert not stored(session_id)
        assert signed_in_as(client) is None


class TestEndedMeanwhile:
    # /core/operations/set-password/signed-out
    # /common/ui/general/signed-out
    def test_a_password_set_by_a_session_signed_out_meanwhile_is_not_set(
        self, server: Any, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = opens_account(client, "Alice")
        finish = hold(server, client, "/set-password", {"password": "battery staple"})

        assert client.post("/sign-out").status_code == 200
        response = finish()

        assert not leaves(sign_in(new_client(), email, "battery staple"))
        assert redirect_of(response) == "/"
        assert signed_in_as(client) is None

    # /core/operations/delete-account/signed-out
    # /core/operations/change-display-name/signed-out
    # /core/operations/create-association/signed-out
    # /common/ui/general/signed-out
    @pytest.mark.parametrize(
        ("path", "signals"),
        [
            ("/delete-account", {}),
            ("/display-name", {"displayName": "Alicia"}),
            ("/association/new", {"name": "Jardin", "slug": None}),
        ],
        ids=["delete account", "change display name", "create association"],
    )
    def test_an_action_of_a_user_whose_account_was_deleted_meanwhile_changes_nothing(
        self,
        server: Any,
        client: Any,
        new_client: Callable[[], Any],
        path: str,
        signals: dict[str, Any],
    ) -> None:
        email = unique_email("Alice")
        sign_up(client, "Alice", email)
        other = new_client()
        assert leaves(sign_in(other, email))
        user_id = user_id_of(email)
        slug = unique_slug()
        if "slug" in signals:
            signals = signals | {"slug": slug}
        finish = hold(server, other, path, signals)

        assert client.post("/delete-account").status_code == 200
        deleted = deleted_user(user_id)
        response = finish()

        assert redirect_of(response) == "/"
        assert signed_in_as(other) is None
        assert deleted.startswith("Alice, ")
        assert deleted_user(user_id) == deleted
        sign_up(client, "Bruno")
        create_association(client, "Repair Café", slug)
        assert names_listed(client) == ["Repair Café"]
