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
    redirect_of,
    run_sql,
    shown_text,
    sign_in,
    sign_up,
    signed_in_as,
    unique_email,
    unique_slug,
)

HELD_HEADER = "x-test-held"


def hold(
    server: Any,
    client: Any,
    path: str,
    signals: dict[str, Any],
    headers: dict[str, str] | None = None,
) -> Callable[[], httpx.Response]:
    """Sends a POST of `client`'s browser that has loaded its session once this returns, and is
    held there. The function returned lets it finish, gives the browser the cookies its
    response sets, and returns that response."""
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
            return await browser.post(
                path,
                content=json.dumps(signals).encode(),
                headers={
                    "content-type": "application/json",
                    HELD_HEADER: "1",
                    **DATASTAR,
                    **(headers or {}),
                },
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
        # /core/operations/sign-in/wrong
        assert "Wrong password." in shown_text(response)

    return finished


def hold_changing(server: Any, client: Any) -> Callable[[], None]:
    """Holds a request that changes its session: Change identifier, which keeps a notice for
    its tab, on an association the signed-in user creates first. The function returned lets it
    finish, and checks that it succeeded."""
    association = create_association(client)
    new_slug = unique_slug()
    finish = hold(
        server,
        client,
        f"/association/{association['slug']}/identifier",
        {"slug": new_slug},
        headers={"X-Tab": "tab-1"},
    )

    def finished() -> None:
        assert redirect_of(finish()) == f"/association/{new_slug}/association"

    return finished


HOLDERS = pytest.mark.parametrize("holder", [hold_unchanging, hold_changing])


def stored(session_id: str) -> bool:
    """Whether a session with this id is stored."""
    count = run_sql("SELECT count(*) FROM user_session WHERE session_id = :id", id=session_id)
    return bool(count)


def claim(client: Any, tab: str) -> str:
    """What GET /notice gives the tab `tab`, as the page asks it; empty when it patches
    nothing."""
    response = client.get("/notice", headers={"X-Tab": tab})
    assert response.status_code in (200, 204), response.text
    return shown_text(response) if response.status_code == 200 else ""


class TestStaysDeleted:
    # /core/operations/general/stays-deleted
    # /core/operations/sign-out/signed-out
    @HOLDERS
    def test_sign_out_holds_while_a_request_of_the_session_is_in_flight(
        self, server: Any, client: Any, holder: Callable[[Any, Any], Callable[[], None]]
    ) -> None:
        sign_up(client, "Alice")
        session_id = client.cookies["session"]
        finish = holder(server, client)

        assert client.post("/sign-out").status_code == 200
        finish()

        assert not stored(session_id)
        assert signed_in_as(client) is None

    # /core/operations/general/stays-deleted
    # /core/operations/sign-in/new-session
    @HOLDERS
    def test_signing_in_holds_while_a_request_of_the_former_session_is_in_flight(
        self,
        server: Any,
        client: Any,
        new_client: Callable[[], Any],
        holder: Callable[[Any, Any], Callable[[], None]],
    ) -> None:
        bob = sign_up(new_client(), "Bob")
        sign_up(client, "Alice")
        former = client.cookies["session"]
        finish = holder(server, client)

        assert leaves(sign_in(client, bob["email"]))
        finish()

        assert not stored(former)
        assert signed_in_as(client) == "Bob"

    # /core/operations/general/stays-deleted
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


class TestNoticeWithRequestsInFlight:
    # /ui/notices/led
    def test_a_claimed_notice_stays_claimed_after_a_request_loaded_before_the_claim(
        self, server: Any, client: Any
    ) -> None:
        sign_up(client, "Alice")
        association = create_association(client)
        new_slug = unique_slug()
        response = client.post(
            f"/association/{association['slug']}/identifier",
            json={"slug": new_slug},
            headers={"X-Tab": "tab-1"},
        )
        assert redirect_of(response) == f"/association/{new_slug}/association"
        finish = hold_unchanging(server, client)

        assert new_slug in claim(client, "tab-1")
        finish()

        # Every screen of the tab, once it opens, claims the tab's notice so.
        assert new_slug not in claim(client, "tab-1")

    # /ui/notices/led
    def test_a_notice_stays_kept_after_a_request_loaded_before_the_action(
        self, server: Any, client: Any
    ) -> None:
        sign_up(client, "Alice")
        association = create_association(client)
        new_slug = unique_slug()
        finish = hold_unchanging(server, client)

        response = client.post(
            f"/association/{association['slug']}/identifier",
            json={"slug": new_slug},
            headers={"X-Tab": "tab-1"},
        )
        assert redirect_of(response) == f"/association/{new_slug}/association"
        finish()

        assert new_slug in claim(client, "tab-1")
