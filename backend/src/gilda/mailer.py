import os
import smtplib
import subprocess
from email.message import EmailMessage
from typing import Literal


class EmailNotSentError(Exception):
    """The email could not be handed to the mail server."""


Language = Literal["en", "fr"]

_CODE_TEXTS: dict[Language, tuple[str, str, str]] = {
    "en": (
        "Your Gilda code: {code}",
        "Type this code on Gilda to sign in. It is valid for 30 minutes.",
        "If you did not ask for it, ignore this email.",
    ),
    "fr": (
        "Votre code Gilda : {code}",
        "Saisissez ce code sur Gilda pour vous connecter. Il est valable 30 minutes.",
        "Si vous ne l'avez pas demandé, ignorez cet e-mail.",
    ),
}

_ACCESS_LINK_TEXTS: dict[Language, tuple[str, str]] = {
    "en": (
        "Your sign-in link",
        "Sign in by opening this link. Keep this email: the link stays valid until you revoke it.",
    ),
    "fr": (
        "Votre lien de connexion",
        "Connectez-vous en ouvrant ce lien. Conservez cet e-mail : le lien"
        " reste valable jusqu'à ce que vous le révoquiez.",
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
    subject, validity, ignore = _CODE_TEXTS[language]
    message = _message(to_email, subject.replace("{code}", code))
    message.set_content(f"{code}\n\n{validity}\n\n{ignore}")
    _send_or_raise(message, to_email)


def send_access_link_email(to_email: str, token: str, language: Language) -> None:
    _send_link(to_email, "access", token, _ACCESS_LINK_TEXTS[language])


def site_url(path: str) -> str:
    """The absolute URL of `path`, which starts with a slash, as links sent out give it."""
    return f"{os.environ.get('FRONTEND_URL', 'http://localhost:8000')}{path}"


def _message(to_email: str, subject: str) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = os.environ.get("SMTP_FROM", "no-reply@gilda.example")
    message["To"] = to_email
    return message


def _send_link(to_email: str, page: str, token: str, texts: tuple[str, str]) -> None:
    link = site_url(f"/{page}?token={token}")
    subject, text = texts
    message = _message(to_email, subject)
    message.set_content(f"{text}\n\n{link}")
    _send_or_raise(message, to_email)


def _send_or_raise(message: EmailMessage, to_email: str) -> None:
    try:
        _send(message)
    except (OSError, subprocess.CalledProcessError) as error:
        raise EmailNotSentError(f"Could not send an email to {to_email}.") from error


def _send(message: EmailMessage) -> None:
    host = os.environ.get("SMTP_HOST")
    if host is None:
        subprocess.run(["/usr/sbin/sendmail", "-t"], input=message.as_bytes(), check=True)
        return

    port = int(os.environ.get("SMTP_PORT", "25"))
    with smtplib.SMTP(host, port) as smtp:
        smtp.send_message(message)
