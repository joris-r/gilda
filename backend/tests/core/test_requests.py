"""What holds for every request, whatever its operation, and the work the server runs by itself."""

import asyncio
import logging
from collections.abc import Callable
from datetime import datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx
import pytest
from litestar.testing import TestClient

from gilda.app import create_served_app
from gilda.core.services import AccountService
from tests.conftest import BASE_URL, DATASTAR, browser_of, clock
from tests.core.conftest import (
    SIGN_IN_TITLE,
    change_display_name,
    create_association,
    heading,
    leaves,
    look_up_email,
    redirect_of,
    send_code,
    shown_text,
    sign_in,
    sign_up,
    signed_in_as,
    signs_in_by_code,
    unique_email,
)
from tests.core.test_emails import tracebacks
from tests.core.test_session_in_flight import stored
from tests.page import heading_of, parse

PARIS = ZoneInfo("Europe/Paris")
YEAR = 365 * 24 * 60 * 60
DAY = 24 * 60 * 60


def session_cookies(response: Any) -> list[str]:
    """The `Set-Cookie` headers of an answer that set the `session` cookie."""
    return [c for c in response.headers.get_list("set-cookie") if c.startswith("session=")]


def cookie_parts(cookie: str) -> tuple[str, dict[str, str]]:
    """The value of the cookie a `Set-Cookie` header sets, then its attributes, their names in
    lower case."""
    pair, *attributes = cookie.split("; ")
    named = (attribute.partition("=") for attribute in attributes)
    return pair.partition("=")[2], {name.lower(): value for name, _, value in named}


class TestAction:
    # /common/api-server/general/action
    @pytest.mark.parametrize("path", ["/", "/association/new", "/static/style.css"])
    def test_a_page_and_a_static_file_open_from_another_site(self, server: Any, path: str) -> None:
        browser = browser_of(server)
        sign_up(browser, "Alice")
        del browser.headers["Datastar-Request"]

        response = browser.get(path)

        assert response.status_code == 200
        assert not response.headers["content-type"].startswith("text/event-stream")


class TestSessionCookie:
    # /core/api-server/general/cookie
    # /core/api-browser/keep-session/set
    # /core/api-browser/keep-session/kept
    # /core/operations/keep-session/kept
    @pytest.mark.parametrize("by_code", [False, True])
    @pytest.mark.parametrize("shared", [False, True])
    def test_holds_only_the_id_of_the_session_and_lasts_as_it_says(
        self, client: Any, new_client: Callable[[], Any], shared: bool, by_code: bool
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)

        response = (
            signs_in_by_code(client, email, shared=shared)
            if by_code
            else sign_in(client, email, shared=shared)
        )

        assert leaves(response)
        assert len(response.headers.get_list("set-cookie")) == 1
        [cookie] = session_cookies(response)
        value, attributes = cookie_parts(cookie)
        assert stored(value)
        assert "httponly" in attributes
        assert "secure" in attributes
        assert attributes["samesite"].lower() == "lax"
        if shared:
            assert "max-age" not in attributes
            assert "expires" not in attributes
        else:
            assert attributes["max-age"] == str(YEAR)

    # /core/api-server/general/cookie-set
    def test_is_set_by_no_answer_that_leaves_the_session_unchanged(self, client: Any) -> None:
        email = unique_email("Alice")
        sign_up(client, "Alice", email)
        client.get("/")
        slug = create_association(client)["slug"]

        answers = [
            client.get("/"),
            client.get(f"/association/{slug}"),
            client.get("/nothing-here"),
            look_up_email(client, email),
            send_code(client, email),
            sign_in(client, email, "not the password"),
            change_display_name(client, "Alicia"),
            client.post(f"/association/{slug}/rename", json={"name": "Les Lilas"}),
        ]

        assert [session_cookies(answer) for answer in answers] == [[] for _ in answers]
        assert signed_in_as(client) == "Alicia"

    # /core/api-server/general/cookie-set
    # /core/api-server/use-session/unknown
    def test_is_not_set_for_a_session_that_does_not_exist(self, client: Any) -> None:
        client.cookies.set("session", "0123456789abcdef" * 4)

        response = client.get("/")

        assert heading(response) == SIGN_IN_TITLE
        assert session_cookies(response) == []

    # /core/api-server/general/cookie-set
    # /core/api-server/use-session/ended
    def test_is_not_set_for_a_session_that_has_ended(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        clock.move_to(datetime.combine(clock.today("Europe/Paris"), time(12), PARIS))
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)
        assert leaves(sign_in(client, email, shared=True))
        session_id = client.cookies["session"]
        clock.shift(timedelta(hours=6, minutes=1))

        response = client.get("/")

        assert heading(response) == SIGN_IN_TITLE
        assert not stored(session_id)
        assert session_cookies(response) == []

    # /core/api-server/general/cookie-set
    # /core/api-browser/forget-session/cleared
    # /core/api-browser/forget-session/forgotten
    # /core/operations/forget-session/forgotten
    @pytest.mark.parametrize("path", ["/sign-out", "/delete-account"])
    def test_is_cleared_by_sign_out_and_by_the_deletion_of_the_account(
        self, client: Any, path: str
    ) -> None:
        sign_up(client, "Alice")
        assert "session" in client.cookies

        client.post(path, json={})

        assert "session" not in client.cookies

    # /core/api-server/general/cookie-set
    # /core/operations/delete-account/signed-out
    def test_is_not_cleared_by_delete_my_account_signed_out(self, client: Any) -> None:
        client.cookies.set("session", "0123456789abcdef" * 4)

        response = client.post("/delete-account", json={})

        assert redirect_of(response) == "/"
        assert session_cookies(response) == []


class TestCompression:
    # /common/api-server/general/compressed
    @pytest.mark.parametrize(
        "ask",
        [
            lambda c: c.get("/"),
            lambda c: c.get("/static/style.css"),
            lambda c: look_up_email(c, unique_email("Bruno")),
        ],
        ids=["page", "static file", "action"],
    )
    def test_an_answer_is_compressed_when_the_browser_accepts_gzip(
        self, client: Any, ask: Callable[[Any], Any]
    ) -> None:
        client.headers["Accept-Encoding"] = "gzip"
        compressed = ask(client)
        client.headers["Accept-Encoding"] = "identity"
        plain = ask(client)

        assert compressed.headers.get("content-encoding") == "gzip"
        assert "content-encoding" not in plain.headers
        assert compressed.status_code == plain.status_code
        assert compressed.text

    # /common/api-server/general/compressed
    def test_the_page_of_a_path_that_leads_nowhere_is_not(self, client: Any) -> None:
        response = client.get("/nothing-here", headers={"Accept-Encoding": "gzip"})

        assert response.status_code == 404
        assert heading(response) == "Page not found"
        assert "content-encoding" not in response.headers


def errors_logged(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    return [record for record in caplog.records if record.levelno >= logging.ERROR]


class TestLog:
    # /common/api-server/general/logged
    def test_an_error_that_nothing_answers_is_logged_with_its_traceback(
        self, server: Any, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        failure = RuntimeError("the clock is broken")

        def broken() -> Any:
            raise failure

        browser: TestClient[Any] = TestClient(
            app=server.app, base_url=BASE_URL, raise_server_exceptions=False
        )
        browser.headers.update(DATASTAR)
        browser.blocking_portal = server.blocking_portal
        monkeypatch.setattr(clock, "now", broken)

        response = send_code(browser, unique_email("Bruno"))

        assert response.status_code == 500
        [record] = errors_logged(caplog)
        assert record.exc_info
        assert record.exc_info[1] is failure
        assert record.exc_info[2] is not None

    # /common/api-server/general/logged
    def test_a_refusal_and_a_page_not_found_log_none(
        self, client: Any, server: Any, caplog: pytest.LogCaptureFixture
    ) -> None:
        email = unique_email("Alice")
        sign_up(client, "Alice", email)
        slug = create_association(client)["slug"]
        other_site = browser_of(server)
        del other_site.headers["Datastar-Request"]
        caplog.clear()

        assert "Wrong password." in shown_text(sign_in(client, email, "not the password"))
        assert "Something went wrong." in shown_text(change_display_name(client, ""))
        refused = client.post(f"/association/{slug}x/rename", json={"name": "Les Lilas"})
        assert "Something went wrong." in shown_text(refused)
        assert heading_of(client.get("/nothing-here").text) == "Page not found"
        assert other_site.post("/sign-out").status_code == 403

        assert errors_logged(caplog) == []


class TestPurge:
    # /core/api-server/purge/daily
    # /core/api-server/purge/purged
    # /common/api-server/general/logged
    def test_runs_when_the_server_starts_then_every_24_hours_even_after_a_failure(
        self, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The purge is only counted: a real one would delete what other tests, whose clock is
        earlier, still use."""
        failure = RuntimeError("the database is down")
        events: list[str] = []
        third_wait = asyncio.Event()
        sleep = asyncio.sleep

        async def purge(service: AccountService) -> None:
            events.append("purge")
            if events.count("purge") == 1:
                raise failure

        async def wait(seconds: float, *args: Any) -> None:
            """Records a long wait, which then ends at once; the third one never ends."""
            if seconds < 60:
                return await sleep(seconds, *args)
            events.append(f"wait {seconds:g}")
            if events.count(events[-1]) == 3:
                third_wait.set()
                await asyncio.Event().wait()

        async def migrated() -> None:
            """The run has migrated the database already."""

        monkeypatch.setattr("gilda.app.apply_migrations", migrated)
        # The server sets the root logger's handlers when it starts.
        gilda = logging.getLogger("gilda")
        monkeypatch.setattr(gilda, "handlers", [*gilda.handlers, caplog.handler])
        monkeypatch.setattr(AccountService, "purge", purge)
        monkeypatch.setattr(asyncio, "sleep", wait)

        async def serve() -> int:
            app = create_served_app()
            async with app.lifespan():
                await asyncio.wait_for(third_wait.wait(), 20)
                async with httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app), base_url=BASE_URL
                ) as browser:
                    return (await browser.get("/")).status_code

        status = asyncio.run(serve())

        assert events == ["purge", f"wait {DAY}"] * 3
        assert status == 200
        assert failure in tracebacks(caplog)


class TestIcon:
    # /common/ui/general/icon
    @pytest.mark.parametrize(
        ("path", "status"), [("/", 200), ("/association/new", 200), ("/nothing-here", 404)]
    )
    def test_every_page_has_an_icon(self, client: Any, path: str, status: int) -> None:
        sign_up(client, "Alice")

        response = client.get(path)

        assert response.status_code == status
        page = parse(response.text)
        [link] = [e for e in page.elements("link", hidden=True) if e.get("rel") == "icon"]
        icon = client.get(link.get("href"))
        assert icon.status_code == 200
        assert icon.headers["content-type"].startswith("image/svg+xml")
        assert "<svg" in icon.text
