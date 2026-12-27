import logging
import socket
import subprocess
from collections.abc import Callable
from email.message import EmailMessage
from typing import Any

import pytest

from gilda import mailer
from tests.conftest import smtp_send
from tests.core.conftest import (
    add_member,
    create_association,
    send_code,
    send_invitation,
    shown_text,
    sign_up,
    unique_email,
)

SEND_LIMIT = 30


def sends_a_code(client: Any) -> str:
    """Asks for a sign-in code on Sign in; returns what the answer shows."""
    return shown_text(send_code(client, unique_email("Bruno")))


def sends_an_invitation(client: Any) -> str:
    """Alice adds Chloé and sends them an invitation; returns what the answer shows."""
    sign_up(client, "Alice")
    slug = create_association(client)["slug"]
    chloe = add_member(client, slug, "Chloé", unique_email("Chloe"))
    return shown_text(send_invitation(client, slug, chloe["user_id"]))


SENDERS = pytest.mark.parametrize("sends", [sends_a_code, sends_an_invitation])


def tracebacks(caplog: pytest.LogCaptureFixture) -> list[BaseException]:
    """The errors logged with their traceback, each with those it comes from."""
    found: list[BaseException] = []
    for record in caplog.records:
        if record.levelno >= logging.ERROR and record.exc_info:
            error = record.exc_info[1]
            while error is not None:
                assert error.__traceback__ is not None
                found.append(error)
                error = error.__cause__ or error.__context__
    return found


class TestFailure:
    # /core/outbound/general/logged
    @SENDERS
    def test_an_email_the_mail_server_refuses_is_logged_and_not_sent_again(
        self,
        client: Any,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
        sends: Callable[[Any], str],
    ) -> None:
        failure = OSError("the mail server is down")
        tried: list[EmailMessage] = []
        record = mailer._send

        def refuse(message: EmailMessage) -> None:
            # Alice's own code, to sign up, is sent.
            if "alice" in str(message["To"]):
                return record(message)
            tried.append(message)
            raise failure

        monkeypatch.setattr(mailer, "_send", refuse)

        answer = sends(client)

        assert "We are sending" in answer
        assert len(tried) == 1
        assert failure in tracebacks(caplog)

    # /core/outbound/general/logged
    def test_a_mail_server_that_does_not_answer_is_given_up_after_30_seconds(
        self,
        client: Any,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        waits: list[float | None] = []
        connect = socket.create_connection

        def no_answer(address: Any, timeout: Any = None, *args: Any, **kwargs: Any) -> Any:
            if address[1] != 1:
                return connect(address, timeout, *args, **kwargs)
            waits.append(timeout if isinstance(timeout, int | float) else None)
            raise TimeoutError("no answer")

        monkeypatch.setattr(mailer, "_send", smtp_send)
        monkeypatch.setenv("SMTP_HOST", "localhost")
        monkeypatch.setenv("SMTP_PORT", "1")
        monkeypatch.setattr(socket, "create_connection", no_answer)

        assert "We are sending" in sends_a_code(client)

        assert waits == [SEND_LIMIT]
        assert any(isinstance(error, TimeoutError) for error in tracebacks(caplog))

    # /core/outbound/general/logged
    def test_a_local_sendmail_that_does_not_answer_is_given_up_after_30_seconds(
        self,
        client: Any,
        monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture,
    ) -> None:
        waits: list[float | None] = []

        def no_answer(command: Any, *args: Any, timeout: float | None = None, **kwargs: Any) -> Any:
            waits.append(timeout)
            if timeout is None:
                return subprocess.CompletedProcess(command, 0)
            raise subprocess.TimeoutExpired(command, timeout)

        monkeypatch.setattr(mailer, "_send", smtp_send)
        monkeypatch.delenv("SMTP_HOST", raising=False)
        monkeypatch.setattr(subprocess, "run", no_answer)

        answer = sends_a_code(client)

        assert waits == [SEND_LIMIT]
        assert "We are sending" in answer
        assert any(isinstance(error, subprocess.TimeoutExpired) for error in tracebacks(caplog))
