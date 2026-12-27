import json
from datetime import date, datetime
from pathlib import Path
from typing import Any, cast

from litestar import Request
from litestar.plugins.jinja import JinjaTemplateEngine
from litestar.response import Template
from litestar.template import TemplateProtocol

from gilda.clock import clock_of
from gilda.mailer import Language, preferred_language

LANGUAGE_COOKIE = "language"
LANGUAGES: tuple[Language, ...] = ("en", "fr")
OFFER_PASSWORD_KEY = "offer_password"
"""The key of a session's data that asks the next page of its user to offer the password dialog,
after a sign-in by code: "set" or "change"."""

CODE_GRANT_KEY = "code_grant_until"
"""The key of a session's data that holds until when it may set a password without proof, as an
ISO 8601 instant: 15 minutes after the sign-in by code that opened it."""

_LOCALES = Path(__file__).parent / "locales"
_TRANSLATIONS: dict[str, dict[str, Any]] = {
    language: json.loads((_LOCALES / f"{language}.json").read_text(encoding="utf-8"))
    for language in LANGUAGES
}


def js_literal(value: object) -> str:
    """A value as a JavaScript literal, for a Datastar expression; the template escapes it as any
    other value. A value JSON lacks (a date, a UUID) is written as its text. As Jinja's `tojson`,
    it writes the characters special to HTML as escapes, so that the literal holds none."""
    literal = json.dumps(value, default=str, ensure_ascii=False)
    for special in "<>&'":
        literal = literal.replace(special, f"\\u{ord(special):04x}")
    return literal


def add_filters(engine: JinjaTemplateEngine) -> None:
    """Registers the filters of the templates."""
    engine.engine.filters["js"] = js_literal


def interface_language(request: Request[Any, Any, Any]) -> Language:
    """The language cookie, then the browser's preference."""
    chosen = request.cookies.get(LANGUAGE_COOKIE)
    for language in LANGUAGES:
        if language == chosen:
            return language
    return preferred_language(request.headers.get("accept-language"))


def translate(language: Language, key: str, **values: object) -> str:
    """The text of a dotted key, e.g. "signIn.title", with its `{name}` values filled."""
    found: Any = _TRANSLATIONS[language]
    for part in key.split("."):
        found = found[part]
    text = cast("str", found)
    for name, value in values.items():
        text = text.replace(f"{{{name}}}", str(value))
    return text


_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def format_day(language: Language, value: date) -> str:
    """A date as the screens show it, e.g. "Mon 2 Nov 2026"."""
    return translate(
        language,
        "dates.day",
        weekday=translate(language, f"dates.weekdays.{_WEEKDAYS[value.weekday()]}"),
        day=value.day,
        month=translate(language, f"dates.months.{value.month}"),
        year=value.year,
    )


def format_short_day(language: Language, value: date) -> str:
    """A date without its year, as the Schedule heads its days, e.g. "Thu 29 Oct"."""
    return translate(
        language,
        "dates.short",
        weekday=translate(language, f"dates.weekdays.{_WEEKDAYS[value.weekday()]}"),
        day=value.day,
        month=translate(language, f"dates.months.{value.month}"),
    )


def format_long_day(language: Language, value: date) -> str:
    """A date in full, as the Schedule's lines show it, e.g. "Wednesday 28 October 2026"."""
    return translate(
        language,
        "dates.long",
        weekday=translate(language, f"dates.longWeekdays.{_WEEKDAYS[value.weekday()]}"),
        day=value.day,
        month=translate(language, f"dates.longMonths.{value.month}"),
        year=value.year,
    )


def format_days(language: Language, first: date, last: date) -> str:
    """Dates from `first` to `last`, joined by an en dash, or one date when they are the same."""
    if first == last:
        return format_day(language, first)
    return f"{format_day(language, first)} – {format_day(language, last)}"  # noqa: RUF001


def format_period(language: Language, first: date, last: date) -> str:
    """Days from `first` to `last` without their weekdays, joined by an en dash, with a year or a
    month they share written once, as My associations' reminder shows them."""

    def day_month(value: date) -> str:
        return f"{value.day} {translate(language, f'dates.months.{value.month}')}"

    if first.year != last.year:
        return f"{day_month(first)} {first.year} – {day_month(last)} {last.year}"  # noqa: RUF001
    if first.month != last.month:
        return f"{day_month(first)} – {day_month(last)} {last.year}"  # noqa: RUF001
    if first.day != last.day:
        return f"{first.day}–{day_month(last)} {last.year}"  # noqa: RUF001
    return f"{day_month(last)} {last.year}"


def _context(request: Request[Any, Any, Any], context: dict[str, Any]) -> dict[str, Any]:
    language = interface_language(request)

    def t(key: str, **values: object) -> str:
        return translate(language, key, **values)

    def days(first: date, last: date) -> str:
        return format_days(language, first, last)

    def day(value: date) -> str:
        return format_day(language, value)

    def short_day(value: date) -> str:
        return format_short_day(language, value)

    def period_days(first: date, last: date) -> str:
        return format_period(language, first, last)

    def long_day(value: date) -> str:
        return format_long_day(language, value)

    return {
        "language": language,
        "t": t,
        "days": days,
        "full_day": day,
        "short_day": short_day,
        "period_days": period_days,
        "long_day": long_day,
        **context,
    }


def password_granted(request: Request[Any, Any, Any]) -> bool:
    """Whether the request's session may set a password without proof: its grant is still to
    come."""
    until = (request.session or {}).get(CODE_GRANT_KEY)
    return until is not None and datetime.fromisoformat(str(until)) > clock_of(request).now()


def page(request: Request[Any, Any, Any], template: str, **context: Any) -> Template:
    """A full page."""
    offer = None
    session = request.session or {}
    if context.get("user") is not None and session.get(OFFER_PASSWORD_KEY):
        offer = session[OFFER_PASSWORD_KEY]
        request.set_session({k: v for k, v in session.items() if k != OFFER_PASSWORD_KEY})
    context = {
        "offer_password": offer,
        "password_granted": password_granted(request),
        # The email a signed-out page's Sign in starts with, from the URL.
        "sign_in_email": request.query_params.get("email", ""),
        **context,
    }
    return Template(template, context=_context(request, context))


def fragment(request: Request[Any, Any, Any], template: str, **context: Any) -> str:
    """The HTML of a template, for a patch of the page."""
    engine = cast("Any", request.app.template_engine)
    found: TemplateProtocol = engine.get_template(template)
    return found.render(**_context(request, context))


async def read_signals_dict(request: Request[Any, Any, Any]) -> dict[str, Any]:
    """The Datastar signals of an action; none when its body is not a JSON object."""
    try:
        signals = json.loads(await request.body())
    except ValueError:
        return {}
    return signals if isinstance(signals, dict) else {}
