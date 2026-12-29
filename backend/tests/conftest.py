import asyncio
import logging
import os
import subprocess
import sys
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path
from typing import Any

import httpx
import pytest
from anyio.from_thread import start_blocking_portal
from argon2 import PasswordHasher
from litestar.logging.config import BaseLoggingConfig
from litestar.testing import TestClient
from litestar.types import Scope
from sqlalchemy import make_url, text
from sqlalchemy.ext.asyncio import create_async_engine

from gilda import mailer
from gilda.app import create_app
from gilda.clock import Clock

DEFAULT_DATABASE_URL = "postgresql+asyncpg://gilda:gilda@localhost:15432/gilda_test"

os.environ.setdefault("DATABASE_URL", DEFAULT_DATABASE_URL)

# The host clock is not in the associations' timezone, as on the hosting provider.
os.environ["TZ"] = "UTC"
time.tzset()

BACKEND_DIR = Path(__file__).resolve().parent.parent


async def _recreate_test_database() -> None:
    """Drops and creates again the database of `DATABASE_URL`, which must be a test one."""
    url = make_url(os.environ["DATABASE_URL"])
    name = url.database or ""
    if not name.endswith("_test"):
        pytest.exit(f"DATABASE_URL names {name!r}, not a test database (*_test)", returncode=4)
    engine = create_async_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        async with engine.connect() as connection:
            quoted = connection.dialect.identifier_preparer.quote(name)
            await connection.execute(text(f"DROP DATABASE IF EXISTS {quoted} WITH (FORCE)"))
            await connection.execute(text(f"CREATE DATABASE {quoted}"))
    finally:
        await engine.dispose()


def pytest_configure(config: pytest.Config) -> None:
    # Under pytest-xdist, only the controller resets and migrates, before the workers start.
    if hasattr(config, "workerinput"):
        return
    # The tests' queries scan what earlier runs left: each run starts from an empty database.
    asyncio.run(_recreate_test_database())
    subprocess.run(
        [
            sys.executable,
            "-m",
            "litestar",
            "--app",
            "gilda.app:create_app",
            "database",
            "upgrade",
            "--no-prompt",
        ],
        cwd=BACKEND_DIR,
        check=True,
        capture_output=True,
    )
    # Mailpit keeps every email (no cap to prune), so each run starts it empty.
    mailpit_url = os.environ.get("MAILPIT_URL", "http://localhost:18025")
    httpx.delete(f"{mailpit_url}/api/v1/messages").raise_for_status()


@pytest.fixture(scope="session", autouse=True)
def cheap_password_hashing() -> Iterator[None]:
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(
            "gilda.core.services._hasher",
            PasswordHasher(time_cost=1, memory_cost=8, parallelism=1),
        )
        yield


sent_emails: list[EmailMessage] = []
"""The emails this worker's application sent, in the order it sent them."""

smtp_send = mailer._send
"""The application's own transport, which hands an email to SMTP."""


def record_email(message: EmailMessage) -> None:
    sent_emails.append(message)


def send_and_record_email(message: EmailMessage) -> None:
    """Hands `message` to SMTP, and records it once sent."""
    smtp_send(message)
    record_email(message)


@pytest.fixture(scope="session", autouse=True)
def recorded_emails() -> Iterator[None]:
    """The application records its emails instead of sending them."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(mailer, "_send", record_email)
        yield


@pytest.fixture
def real_smtp(monkeypatch: pytest.MonkeyPatch) -> None:
    """The application sends its emails through SMTP during the test, and records each one
    sent."""
    monkeypatch.setattr(mailer, "_send", send_and_record_email)


class StoppedClock(Clock):
    """A clock that stands still, at the time a test moves it to."""

    def __init__(self) -> None:
        self.instant = datetime.now(UTC)

    def now(self) -> datetime:
        return self.instant

    def move_to(self, instant: datetime) -> None:
        self.instant = instant.astimezone(UTC)

    def shift(self, delta: timedelta) -> None:
        self.instant += delta


# The clock of this worker's application; each test starts and leaves it at the system's time.
clock = StoppedClock()


@pytest.fixture(autouse=True)
def clock_at_the_system_time() -> Iterator[None]:
    clock.move_to(datetime.now(UTC))
    yield
    # A fixture of a wider scope is set up before this one, at the clock the last test left.
    clock.move_to(datetime.now(UTC))


BASE_URL = "https://testserver.local"
"""Where the browsers of the tests reach the application: over HTTPS, as in production."""

DATASTAR = {"Datastar-Request": "true"}
"""The header Datastar sends with each action of a page of the application."""

VIEWER = "Gilda-Viewer"
"""The header by which each action of a page gives the id of the user the page was loaded for; a
page loaded signed out sends none."""


def browser_of(server: Any) -> TestClient[Any]:
    """A browser with cookies of its own on the application `server`, whose actions are sent as
    a page of the application sends them."""
    browser: TestClient[Any] = TestClient(app=server.app, base_url=BASE_URL)
    browser.headers.update(DATASTAR)
    # Requests run on the worker's event loop, where the database connections live.
    browser.blocking_portal = server.blocking_portal
    return browser


def _log_under_the_test(config: BaseLoggingConfig) -> None:
    """Has the application's exception logging write where pytest shows it, under the test that
    ran when the exception was raised: its own logger writes from a thread of its own."""
    log = config.exception_logging_handler
    assert log is not None

    def log_to_the_test(_logger: Any, scope: Scope, traceback: list[str]) -> None:
        log(logging.getLogger("gilda.tests"), scope, traceback)

    config.exception_logging_handler = log_to_the_test


@pytest.fixture(scope="session")
def server() -> Iterator[Any]:
    """The application of this worker, started once, with its event loop."""
    app = create_app(clock=clock)
    assert isinstance(app.logging_config, BaseLoggingConfig)
    _log_under_the_test(app.logging_config)
    # The fixture owns the event loop, to stop it once the application has shut down even if
    # a test failed while one of its requests was held: the loop would wait for it forever.
    with start_blocking_portal() as portal:
        client = TestClient(app=app, base_url=BASE_URL)
        client.blocking_portal = portal
        try:
            with client as started:
                yield started
        finally:
            portal.call(portal.stop, True)
