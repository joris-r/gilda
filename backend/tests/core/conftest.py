import asyncio
import os
import re
import time
import uuid
from collections.abc import Callable
from datetime import datetime
from email.message import EmailMessage
from typing import Any, NamedTuple

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from gilda import mailer
from tests.conftest import browser_of, send_and_record_email, sent_emails
from tests.page import Element, collapsed, heading_of, lines_of, parse, part

PASSWORD = "correct horse"
SIGN_IN_TITLE = "Sign in or create an account"
MAILPIT_URL = os.environ.get("MAILPIT_URL", "http://localhost:18025")


def unique_email(name: str) -> str:
    """Each test uses fresh emails, so tests never see each other's users."""
    return f"{name.lower()}-{uuid.uuid4().hex[:12]}@example.org"


def emails_to(email: str) -> list[EmailMessage]:
    """The emails the application sent to `email`, in the order it sent them."""
    return [m for m in sent_emails if str(m["To"]).lower() == email.lower()]


def latest_email(email: str) -> dict[str, str]:
    """The latest email the application sent to `email`, as its Subject and Text."""
    emails = emails_to(email)
    assert emails, f"no email was sent to {email}"
    latest = emails[-1]
    return {"Subject": str(latest["Subject"]), "Text": latest.get_content()}


def latest_invitation_link(email: str) -> str:
    """The link of the latest email the application sent to `email`: its first `https?://`
    URL."""
    return link_in(latest_email(email)["Text"])


def link_in(text: str) -> str:
    """The first `https?://` URL of the email text `text`."""
    match = re.search(r"https?://\S+", text)
    assert match, f"no link in the email: {text}"
    return match.group(0)


def email_count(email: str) -> int:
    """How many emails the application sent to `email`."""
    return len(emails_to(email))


def mailpit_email(email: str) -> dict[str, str]:
    """The latest email Mailpit caught for `email`, as its Subject and Text: one sent through
    SMTP, under `real_smtp`."""
    deadline = time.monotonic() + 5
    while True:
        response = httpx.get(f"{MAILPIT_URL}/api/v1/search", params={"query": f"to:{email}"})
        messages = response.json()["messages"]
        if messages:
            # Mailpit IDs are not ordered by time; Created has millisecond precision.
            latest = max(messages, key=lambda m: datetime.fromisoformat(m["Created"]))
            message = httpx.get(f"{MAILPIT_URL}/api/v1/message/{latest['ID']}").json()
            return {"Subject": message["Subject"], "Text": message["Text"]}
        if time.monotonic() > deadline:
            raise AssertionError(f"Mailpit caught no email for {email}")
        time.sleep(0.2)


@pytest.fixture
def new_client(server: Any) -> Callable[[], Any]:
    """Opens extra clients, each with its own cookies (its own browser)."""

    def open_client() -> Any:
        return browser_of(server)

    return open_client


@pytest.fixture
def client(new_client: Callable[[], Any]) -> Any:
    return new_client()


def legacy_access_link(email: str) -> str:
    """Stores an AccessLink for the user with `email`, as one sent before sign-in codes, and
    returns its token: no operation creates one any more."""
    token = uuid.uuid4().hex + uuid.uuid4().hex
    run_sql(
        "INSERT INTO access_link (id, user_id, token)"
        " VALUES (CAST(:id AS uuid), CAST(:user_id AS uuid), :token)",
        id=str(uuid.uuid4()),
        user_id=user_id_of(email),
        token=token,
    )
    return token


def patched(response: Any) -> str:
    """The events of an action's response, each `datastar-patch-elements` one with the HTML it
    patches in, rebuilt from its `data: elements` lines as the browser does, after its other
    lines."""
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    events = []
    for event in response.text.split("\n\n"):
        lines = event.split("\n")
        if "event: datastar-patch-elements" not in lines:
            events.append(event)
            continue
        prefix = "data: elements "
        elements = [line.removeprefix(prefix) for line in lines if line.startswith(prefix)]
        others = [line for line in lines if not line.startswith(prefix)]
        events.append("\n".join([*others, "\n".join(elements)]))
    return "\n\n".join(events)


class Patch(NamedTuple):
    """A `datastar-patch-elements` event of an action's response: where it patches and the HTML
    it patches in, parsed."""

    selector: str | None
    mode: str
    root: Element


def patches(response: Any) -> list[Patch]:
    """The `datastar-patch-elements` events of an action's response, in order, each with the
    HTML its `data: elements` lines rebuild, as the browser does."""
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    found = []
    for event in response.text.split("\n\n"):
        lines = event.split("\n")
        if "event: datastar-patch-elements" not in lines:
            continue
        data = dict(
            line.removeprefix("data: ").split(" ", 1)
            for line in lines
            if line.startswith("data: ") and " " in line.removeprefix("data: ")
        )
        prefix = "data: elements "
        elements = "\n".join(line.removeprefix(prefix) for line in lines if line.startswith(prefix))
        found.append(Patch(data.get("selector"), data.get("mode", "outer"), parse(elements)))
    return found


def shown_text(response: Any) -> str:
    """What the patches of an action's response show, their spaces collapsed, one patch apart
    from the next: neither its scripts nor its signals."""
    return collapsed(" ".join(patch.root.text for patch in patches(response)))


def scripts_of(response: Any) -> list[str]:
    """The scripts that the patches of an action's response run, in order."""
    return [
        "".join(child for child in script.children if isinstance(child, str))
        for patch in patches(response)
        for script in patch.root.elements("script", hidden=True)
    ]


_REDIRECT = re.compile(r"window\.location = '([^']*)'")


def redirect_of(response: Any) -> str | None:
    """Where an action's response leads the page, by `window.location = '…'`; None when it
    leads nowhere."""
    found = [m for script in scripts_of(response) for m in _REDIRECT.findall(script)]
    assert len(found) <= 1, found
    return found[0] if found else None


def reloads(response: Any) -> bool:
    """Whether an action's response loads the page again."""
    return any("window.location.reload()" in script for script in scripts_of(response))


def leaves(response: Any) -> bool:
    """Whether an action's response leads the page elsewhere, or loads it again: a script of it
    sets or uses `window.location`."""
    return any("window.location" in script for script in scripts_of(response))


def heading(response: Any) -> str:
    """The text of the first heading the page shows."""
    return heading_of(response.text)


def break_the_mailer(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sends through SMTP, to a port where nothing listens, so sending fails."""
    monkeypatch.setattr(mailer, "_send", send_and_record_email)
    monkeypatch.setenv("SMTP_HOST", "localhost")
    monkeypatch.setenv("SMTP_PORT", "1")


def sign_in(
    client: Any, email: str, password: str = PASSWORD, shared: bool = False, **kwargs: Any
) -> Any:
    """Submits Sign in, as the screen does; `shared` as "Shared computer (temporary sign-in)"."""
    signals = {"email": email, "password": password, "shared": shared}
    return client.post("/sign-in", json=signals, **kwargs)


def look_up_email(client: Any, email: str, **kwargs: Any) -> Any:
    """Submits the email step of Sign in with [Continue], as the screen does."""
    return client.post("/sign-in/email", json={"email": email}, **kwargs)


def send_code(client: Any, email: str, **kwargs: Any) -> Any:
    """Asks for a sign-in code on Sign in, as [Send me a code], "Forgot your password? Get a
    code by email." and "Send a new code" do."""
    return client.post("/sign-in/send-code", json={"email": email}, **kwargs)


def sign_in_by_code(
    client: Any,
    email: str,
    code: str,
    display_name: str | None = None,
    shared: bool = False,
    **kwargs: Any,
) -> Any:
    """Submits the code step of Sign in; Display name only when given, as the screen sends it
    only when it shows it; `shared` as "Shared computer (temporary sign-in)"."""
    signals: dict[str, Any] = {"email": email, "code": code, "shared": shared}
    if display_name is not None:
        signals["displayName"] = display_name
    return client.post("/sign-in/code", json=signals, **kwargs)


def latest_code(email: str) -> str:
    """The code of the latest sign-in code email the application sent to `email`: the line that
    holds six digits alone."""
    text = latest_email(email)["Text"]
    match = re.search(r"^\s*(\d{6})\s*$", text, re.MULTILINE)
    assert match, f"no code in the email sent to {email}"
    return match.group(1)


def new_code(client: Any, email: str, **kwargs: Any) -> str:
    """Asks for a sign-in code for `email` on `client`'s Sign in, and returns the code of the
    email it sends."""
    before = email_count(email)
    response = send_code(client, email, **kwargs)
    assert response.status_code == 200, response.text
    assert email_count(email) > before, f"no code was sent to {email}: {response.text}"
    return latest_code(email)


def signs_in_by_code(
    client: Any, email: str, display_name: str | None = None, shared: bool = False
) -> Any:
    """Asks for a code for `email` and signs in with it on `client`; returns the response of the
    code step."""
    code = new_code(client, email)
    return sign_in_by_code(client, email, code, display_name, shared)


def sign_up(client: Any, display_name: str, email: str | None = None) -> dict[str, Any]:
    """Creates the account of `display_name` with a code, signed in on `client`, and sets its
    password to PASSWORD from the header."""
    email = email or unique_email(display_name)
    assert leaves(signs_in_by_code(client, email, display_name))
    response = client.post("/set-password", json={"password": PASSWORD})
    assert "Your password is set." in shown_text(response), response.text
    return {"id": user_id_of(email), "display_name": display_name, "email": email}


def run_sql(sql: str, token: str = "", **params: Any) -> Any:
    """Runs `sql` with `token` and `params` as its parameters, and returns its first value, if
    any."""
    rows = run_sql_rows(sql, token=token, **params)
    return rows[0][0] if rows and rows[0] else None


_database: dict[str, Any] = {}


def run_sql_rows(sql: str, **params: Any) -> list[tuple[Any, ...]]:
    """Runs `sql` with `params` as its parameters, and returns its rows, if any. The tests of a
    process share one event loop and one connection for it."""
    if not _database:
        _database["loop"] = asyncio.new_event_loop()
        _database["engine"] = create_async_engine(os.environ["DATABASE_URL"], pool_size=1)

    async def run() -> list[tuple[Any, ...]]:
        async with _database["engine"].begin() as connection:
            result = await connection.execute(text(sql), params)
            return [tuple(row) for row in result] if result.returns_rows else []

    rows: list[tuple[Any, ...]] = _database["loop"].run_until_complete(run())
    return rows


def user_id_of(email: str) -> str:
    """The id of the user who has `email`, read from the database: no screen shows it."""
    user_id = run_sql("SELECT id FROM user_account WHERE lower(email) = lower(:email)", email=email)
    assert user_id, f"no user has {email}"
    return str(user_id)


def signed_in_as(client: Any) -> str | None:
    """The display name the header of `/` shows the user signed in on `client`, or None when `/`
    shows Sign in."""
    response = client.get("/")
    assert response.status_code == 200
    buttons = [b for b in parse(response.text).elements("button") if "user-button" in b.classes]
    if not buttons:
        assert heading(response) == SIGN_IN_TITLE, response.text
        return None
    assert len(buttons) == 1, buttons
    return buttons[0].text.removesuffix(" ▾")


def unique_slug() -> str:
    """Slugs are unique across associations, so each test uses fresh ones."""
    return f"a-{uuid.uuid4().hex[:12]}"


def create_association(
    client: Any, name: str = "Jardin partagé des Lilas", slug: str | None = None
) -> dict[str, Any]:
    """Creates an association on New association; its id is read from the database."""
    slug = slug or unique_slug()
    response = client.post("/association/new", json={"name": name, "slug": slug})
    assert redirect_of(response) == f"/association/{slug}", response.text
    association_id = run_sql("SELECT id FROM association WHERE slug = :slug", slug=slug)
    return {"id": str(association_id), "name": name, "slug": slug}


def add_member(
    client: Any, slug: str, display_name: str, email: str, role: str = "volunteer"
) -> dict[str, Any]:
    """Adds a member with "Add a member" on Association; their user id is read from the database."""
    text = shown_text(
        client.post(
            f"/association/{slug}/association/members",
            json={"displayName": display_name, "email": email, "role": role},
        )
    )
    assert " added." in text, text
    return {"user_id": user_id_of(email), "email": email}


def member_line(client: Any, slug: str, email: str) -> str:
    """What the line of the member with `email` shows on Association, its spaces collapsed, e.g.
    "Chloé not joined yet chloe@example.org Volunteer"; Association shows the first five lines only,
    until "Show all"."""
    response = client.get(f"/association/{slug}/association")
    assert response.status_code == 200
    texts = lines_of(part(response.text, "main"))
    found = [text for text in texts if f" {email} " in f" {text} "]
    assert len(found) == 1, f"{email} in {texts}"
    return found[0]


def members_roles(client: Any, slug: str) -> dict[str, str]:
    """The role of each member that Association shows, by display name, e.g. {"Alice": "manager"}:
    the first five only, until "Show all"."""
    response = client.get(f"/association/{slug}/association")
    assert response.status_code == 200
    roles = {}
    for item in parse(response.text).first("main").outermost("li"):
        found = [e for e in item.elements("span") if "role" in e.classes]
        assert len(found) == 1, item
        [role] = [name for name in found[0].classes if name != "role"]
        name = item.first("div").text_with(lambda e: "" if e.tag in ("span", "div") else None)
        roles[name] = role
    return roles


def change_role(client: Any, slug: str, user_id: str, role: str) -> Any:
    """Saves the edit dialog of a member on Association, with `role`."""
    return client.post(
        f"/association/{slug}/association/members/{user_id}/role", json={"role": role}
    )


def remove_member(client: Any, slug: str, user_id: str) -> Any:
    """Confirms "Remove from the association" for a member on Association."""
    return client.post(f"/association/{slug}/association/members/{user_id}/remove", json={})


def send_invitation(client: Any, slug: str, user_id: str, **kwargs: Any) -> Any:
    """Confirms "Send an invitation" in the edit dialog of a member on Association."""
    return client.post(
        f"/association/{slug}/association/members/{user_id}/invite", json={}, **kwargs
    )


def rename_association(client: Any, slug: str, name: str) -> Any:
    """Saves "Rename the association" on Association, with `name`."""
    return client.post(f"/association/{slug}/rename", json={"name": name})


def change_identifier(client: Any, slug: str, new_slug: str) -> Any:
    """Saves "Change the association identifier" on Association, with `new_slug`."""
    return client.post(f"/association/{slug}/identifier", json={"slug": new_slug})


def delete_association(client: Any, slug: str) -> Any:
    """Confirms "Delete the association" on Association."""
    return client.post(f"/association/{slug}/delete", json={})


class Listed(NamedTuple):
    """An association as My associations lists it."""

    name: str
    """The text of its first link, its name."""
    text: str
    """What it shows outside its registrations, its spaces collapsed."""
    lines: list[str]
    """What each of its registrations shows, in order, its spaces collapsed."""
    rows: list[str]
    """Its lines, with the "Later" heading, in either language, where it shows among them."""


LATER = ("Later", "Plus tard")
"""The heading of the registrations after the next 7 days, in English and in French."""

_REGISTRATION = "\x00"


def listed(fragment: str) -> list[Listed]:
    """The associations that a piece of HTML lists, each an outermost `<li>` whose innermost
    nested `<li>` holding a link are its registrations."""
    associations = []
    for item in parse(fragment).outermost("li"):
        registrations = [
            li
            for li in item.elements("li")
            if next(li.elements("a"), None) and not next(li.elements("li"), None)
        ]
        links = [link for link in item.elements("a") if not _within(link, registrations)]
        name = links[0].text if links else ""
        text = item.text_with(lambda e, found=registrations: "" if _is_one_of(e, found) else None)
        lines = [line.text for line in registrations]
        associations.append(Listed(name, text, lines, _rows(item, registrations, lines)))
    return associations


def _rows(item: Element, registrations: list[Element], lines: list[str]) -> list[str]:
    """`lines`, with the "Later" heading inserted where the item shows it among them."""
    whole = item.text_with(lambda e: _REGISTRATION if _is_one_of(e, registrations) else None)
    rows = list(lines)
    for before, between in reversed(list(enumerate(whole.split(_REGISTRATION)))):
        for heading in LATER:
            if re.search(rf"(^| ){heading}( |$)", between):
                rows.insert(before, heading)
    return rows


def _is_one_of(element: Element, elements: list[Element]) -> bool:
    return any(element is other for other in elements)


def _within(element: Element, ancestors: list[Element]) -> bool:
    parent = element.parent
    while parent is not None:
        if any(parent is ancestor for ancestor in ancestors):
            return True
        parent = parent.parent
    return False


def my_associations_listed(client: Any) -> list[Listed]:
    """The associations that My associations lists to the signed-in user."""
    response = client.get("/")
    assert response.status_code == 200
    return listed(part(response.text, "main"))


def names_listed(client: Any) -> list[str]:
    """The names of the associations that My associations lists, in order."""
    return [association.name for association in my_associations_listed(client)]


def email_of_length(length: int) -> str:
    """A valid address of `length` characters: a one-letter local part, then a domain of labels of
    at most 60 letters."""
    domain = "".join("." if index % 61 == 60 else "b" for index in range(length - 2))
    return f"a@{domain}"


def change_display_name(client: Any, display_name: str) -> Any:
    """Saves the dialog "Change my name" of the header with `display_name`."""
    return client.post("/display-name", json={"displayName": display_name})


def set_local_name(client: Any, slug: str, local_name: str | None) -> Any:
    """Saves "My name in <association>" on Association with `local_name`; "Use my display name"
    sends none."""
    return client.post(f"/association/{slug}/local-name", json={"localName": local_name})
