import logging
import os
import smtplib
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from email.message import EmailMessage
from typing import Literal
from urllib.parse import urlencode

Language = Literal["en", "fr"]
SEND_TIMEOUT_SECONDS = 30

_logger = logging.getLogger(__name__)

_CODE_TEXTS: dict[Language, tuple[str, str, str]] = {
    "en": (
        "Your Gilda code: {code}",
        "Type this code on Gilda. It is valid for 30 minutes.",
        "If you did not ask for it, ignore this email.",
    ),
    "fr": (
        "Votre code Gilda : {code}",
        "Saisissez ce code sur Gilda. Il est valable 30 minutes.",
        "Si vous ne l'avez pas demandé, ignorez cet e-mail.",
    ),
}

_INVITATION_TEXTS: dict[Language, tuple[str, str, str]] = {
    "en": (
        "{association}: your volunteer schedule",
        "You are invited to the volunteer schedule of {association}:",
        "Sign in with this email: a code will be sent to it, or use your password if you have"
        " chosen one.",
    ),
    "fr": (
        "{association} : votre planning de bénévoles",
        "Vous êtes invité·e au planning des bénévoles de {association} :",
        "Connectez-vous avec cet e-mail : un code vous y sera envoyé, ou utilisez votre mot de"
        " passe si vous en avez choisi un.",
    ),
}


def preferred_language(accept_language: str | None) -> Language:
    """French when the Accept-Language header prefers it over English, English otherwise."""
    weights: dict[str, float] = {}
    for item in (accept_language or "").split(","):
        tag, _, parameters = item.partition(";")
        code = tag.strip().lower().split("-")[0]
        quality = 1.0
        for parameter in parameters.split(";"):
            name, _, value = parameter.partition("=")
            if name.strip() == "q":
                try:
                    quality = float(value)
                except ValueError:
                    quality = 0.0
        if code in ("en", "fr"):
            weights[code] = max(weights.get(code, 0.0), quality)
    return "fr" if weights.get("fr", 0.0) > weights.get("en", 0.0) else "en"


def send_sign_in_code_email(to_email: str, code: str, language: Language) -> None:
    """Sends `to_email` its sign-in code; a failure is only logged."""
    subject, validity, ignore = _CODE_TEXTS[language]
    with _failure_logged():
        message = _message(to_email, subject.replace("{code}", code))
        message.set_content(f"{code}\n\n{validity}\n\n{ignore}")
        _send(message)


def send_invitation_email(to_email: str, association: str, slug: str, language: Language) -> None:
    """Invites `to_email` to the schedule of the association `association`, at `slug`; a failure
    is only logged."""
    subject, invited, sign_in = _INVITATION_TEXTS[language]
    # The member's email travels in the link, as the invitation fills Sign in with it.
    link = site_url(f"/association/{slug}?{urlencode({'email': to_email}, safe='@')}")
    with _failure_logged():
        # A header holds one line, and Python ends one at more characters than a name forbids.
        line = " ".join(association.splitlines())
        message = _message(to_email, subject.replace("{association}", line))
        message.set_content(
            f"{invited.replace('{association}', association)}\n\n{link}\n\n{sign_in}"
        )
        _send(message)


def site_url(path: str) -> str:
    """The absolute URL of `path`, which starts with a slash, as links sent out give it."""
    return f"{os.environ.get('FRONTEND_URL', 'http://localhost:8000')}{path}"


def _message(to_email: str, subject: str) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = os.environ.get("SMTP_FROM", "no-reply@gilda.example")
    message["To"] = to_email
    return message


@contextmanager
def _failure_logged() -> Iterator[None]:
    try:
        yield
    except Exception:
        _logger.exception("An email could not be sent")


def _send(message: EmailMessage) -> None:
    host = os.environ.get("SMTP_HOST")
    if host is None:
        subprocess.run(
            ["/usr/sbin/sendmail", "-t"],
            input=message.as_bytes(),
            check=True,
            timeout=SEND_TIMEOUT_SECONDS,
        )
        return

    port = int(os.environ.get("SMTP_PORT", "25"))
    with smtplib.SMTP(host, port, timeout=SEND_TIMEOUT_SECONDS) as smtp:
        smtp.send_message(message)
