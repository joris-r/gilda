"""The statements that hold for every action of the screens, each checked by one test over a table
of these actions. The table is compared with the routes of the application, so that a new
action cannot miss its row."""

import html
import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from functools import cached_property
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from gilda.app import create_app
from tests.conftest import VIEWER, browser_of, clock
from tests.core.conftest import (
    email_count,
    email_of_length,
    latest_email,
    leaves,
    new_code,
    redirect_of,
    signed_in_as,
    signs_in_by_code,
    unique_slug,
)
from tests.core.test_session_in_flight import hold, stored
from tests.page import dialog_opened_by, parse, text_of
from tests.planning.conftest import (
    GENERIC,
    add_absence_of,
    add_closure,
    add_member,
    add_slot,
    added_id,
    create_association,
    create_share_link,
    day_of_week,
    opened_weeks,
    propose,
    save_note,
    set_period,
    share_link_shown,
    shown_text,
    sign_up,
    unique_email,
)


class World:
    """Alice and Bruno manage an association, each signed in on their own client; Chloé
    volunteers there, without an account. It has a Thursday slot, a closure, a planning period,
    two absences and a note of Alice's, a registration of Alice's, one proposed to her by Bruno,
    which her second absence covers, and a share link. Yann, who has no account, has asked for a
    sign-in code."""

    def __init__(self, client: Any, new_client: Callable[[], Any]) -> None:
        self.new_client = new_client
        self.alice = client
        alice = sign_up(client, "Alice")
        self.alice_email, self.alice_id = alice["email"], alice["id"]
        self.alice_codes = 1
        """How many codes Alice was sent: the one she signed up with."""
        association = create_association(client)
        self.slug = association["slug"]
        self.bruno = new_client()
        self.bruno_email = unique_email("Bruno")
        self.bruno_id = sign_up(self.bruno, "Bruno", self.bruno_email)["id"]
        add_member(client, self.slug, "Bruno", self.bruno_email, "manager")
        self.chloe_email = unique_email("Chloe")
        self.chloe_id = add_member(client, self.slug, "Chloé", self.chloe_email)["user_id"]
        self.slot = add_slot(client, association, "thursday", "10:00", "13:00")
        self.closure = add_closure(
            client, association, day_of_week("saturday", 6), day_of_week("sunday", 6)
        )
        period = (day_of_week("monday", 0), day_of_week("sunday", 5))
        assert GENERIC not in shown_text(set_period(client, self.slug, *period))
        self.absence = add_absence_of(
            client, association, day_of_week("monday", 5), day_of_week("tuesday", 5)
        )
        add_absence_of(client, association, day_of_week("thursday", 2), day_of_week("thursday", 2))
        assert GENERIC not in shown_text(save_note(client, self.slug, "Mornings"))
        self.own = self._registered(client, association, day_of_week("thursday", 1))
        self.proposed = self._registered(self.bruno, association, day_of_week("thursday", 2))
        assert GENERIC not in shown_text(create_share_link(client, self.slug))
        token = share_link_shown(client, self.slug)
        assert token
        self.share_token = token

    def _registered(self, as_client: Any, association: dict[str, Any], day: str) -> dict[str, Any]:
        """Registers Alice on the Thursday of `day` by her name in its menu, signed in on
        `as_client`."""

        def register() -> None:
            response = propose(
                as_client, self.slug, self.alice_id, day, "10:00", "13:00", {"from": day, "to": day}
            )
            assert GENERIC not in shown_text(response)

        return {"id": added_id("registration", association["id"], register)}

    @cached_property
    def last(self) -> dict[str, Any]:
        """The snapshot as last taken."""
        return self.snapshot()

    @cached_property
    def yann_email(self) -> str:
        """The email of Yann, who has no account: no screen of the snapshot shows him."""
        return unique_email("Yann")

    @cached_property
    def yann_code(self) -> str:
        """The sign-in code Yann asks for, which no screen shows."""
        return new_code(self.new_client(), self.yann_email)

    def snapshot(self) -> dict[str, Any]:
        """The state as the screens show it: the pages of the association to Alice, as their HTML
        holds them, closed dialogs and selected options included, the share link among them; who is
        signed in on Bruno's client; how many emails Chloé was sent."""
        slug = self.slug
        pages = {
            "alice /": (self.alice, "/"),
            "alice schedule": (self.alice, f"/association/{slug}"),
            "alice association": (self.alice, f"/association/{slug}/association"),
            "alice slots": (self.alice, f"/association/{slug}/slots"),
            "alice availability": (self.alice, f"/association/{slug}/availability"),
        }
        state: dict[str, Any] = {}
        for name, (as_client, path) in pages.items():
            response = as_client.get(path)
            assert response.status_code == 200, path
            state[name] = _main(response.text)
        state["bruno signed in"] = signed_in_as(self.bruno)
        state["emails to Chloé"] = email_count(self.chloe_email)
        return state

    def unchanged(self) -> bool:
        """Whether the snapshot is the same as when last taken; takes it again."""
        now = self.snapshot()
        same = now == self.last
        self.last = now
        return same


def _main(page: str) -> str:
    """The HTML of the page's main, with every element, shown or not, and of the dialogs that
    its edit icons open."""
    root = parse(page)
    main = next(root.elements("main", hidden=True))
    dialogs = [
        dialog_opened_by(page, button).html
        for button in root.elements("button", hidden=True)
        if button.get("command") == "show-modal"
        and (button.get("aria-label") or "").startswith("Edit ")
    ]
    return "\n".join([_all_html(main), *dialogs])


def _all_html(element: Any) -> str:
    attributes = "".join(
        f" {name}" if value is None else f' {name}="{value}"'
        for name, value in element.attrs.items()
    )
    inner = "".join(
        child if isinstance(child, str) else _all_html(child) for child in element.children
    )
    return f"<{element.tag}{attributes}>{inner}</{element.tag}>"


@dataclass(frozen=True)
class Action:
    """An action of the screens: its route, as the application declares it, the signals its
    screen sends, and which inputs of its operation it takes."""

    route: str
    signals: Callable[[World], dict[str, Any]] = lambda _: {}
    params: Callable[[World], dict[str, str]] = lambda _: {}
    method: str = "POST"
    user: bool = True
    """Its operation has an input `user`."""
    association: bool = True
    """Its operation has an input `association`, from the slug of the route."""
    wrong: dict[str, list[Any]] = field(default_factory=dict)
    """Each signal that is an input of its operation, or of its trigger, with values not of its
    type; each is also left out."""
    optional: dict[str, list[Any]] = field(default_factory=dict)
    """Each signal that is an optional input of its operation, with values not of its type."""
    ids: tuple[str, ...] = ()
    """The route's parameters, besides the slug and `member`, that are inputs of its operation."""
    member: str | None = None
    """The route's parameter or the signal that is the input `member` of its operation."""
    by_bruno: bool = False
    """Run by Bruno rather than Alice, when signed in."""
    kept_nothing: Callable[[World, dict[str, Any]], None] | None = None
    """Checks, once the action was refused with these signals, what the snapshot does not
    show."""
    names: dict[str, Callable[[World, dict[str, Any]], str]] = field(default_factory=dict)
    """Each signal that is a name or a display name, with how a screen shows it, ends included,
    once the action succeeded with these signals."""

    def path(self, world: World, slug: str | None = None, **changed: str) -> str:
        values = {"slug": world.slug if slug is None else slug, **self.params(world), **changed}
        path = self.route
        for name, value in values.items():
            for kind in ("str", "uuid"):
                path = path.replace(f"{{{name}:{kind}}}", value)
        return path

    def run(
        self,
        as_client: Any,
        world: World,
        signals: dict[str, Any] | None = None,
        slug: str | None = None,
        viewer: str | None = None,
        **changed: str,
    ) -> Any:
        """Runs the action on `as_client`; `viewer`, the id of the user its page was loaded for,
        when it matters."""
        path = self.path(world, slug, **changed)
        headers = {} if viewer is None else {VIEWER: viewer}
        sent = self.signals(world) if signals is None else signals
        if self.method == "GET":
            return as_client.get(path, params=sent, headers=headers)
        return as_client.post(path, json=sent, headers=headers)


_BROKEN = ["Fête\nNoël", "Fête\n", "\nFête", "\r\n"]
LINE_BREAKS = ["\n", "\r", "\r\n", "\x0b", "\x0c", "\x85", "\u2028", "\u2029"]
DATE = ["not a date"]
LABEL = [12, "x" * 201, "\U0001f600" * 201, *_BROKEN]
TIME = ["25:00"]
TEXT = [12]
EMAIL = ["not an email", 12, email_of_length(321)]
NAME = [
    "",
    " \t\n ",
    "\u00a0\u2003",
    "\u200b",
    "\u200c\u200d\u2060\ufeff",
    12,
    "a" * 101,
    "\U0001f600" * 101,
    f" \t{'a' * 100}b\n ",
    "Jane\nDoe",
    f" \t{'a' * 90}\n{'b' * 5}\n ",
]
ROLE = ["owner"]
VALUE = ["sometimes"]
WEEKDAY = ["someday"]
BOOLEAN = ["yes", 1]
UNKNOWN_ID = "00000000-0000-4000-8000-000000000000"


def _password_kept(w: World) -> None:
    """Alice still signs in with her password, on a browser of its own."""
    response = w.new_client().post(
        "/sign-in", json={"email": w.alice_email, "password": "correct horse", "shared": False}
    )
    assert leaves(response)


def _no_password_code(w: World) -> None:
    """Alice was sent no email but the ones known."""
    assert email_count(w.alice_email) == w.alice_codes


def _code_kept(w: World, signals: dict[str, Any]) -> None:
    """Yann's code, after a refused Sign in by code, still takes four wrong tries, then signs him
    in; Yann then asks for a code with another email, for the next test."""
    email, code = w.yann_email, w.yann_code
    browser = w.new_client()
    wrong = "000000" if code != "000000" else "111111"
    sent = {"email": email, "displayName": "Yann", "shared": False}
    for _ in range(4):
        response = browser.post("/sign-in/code", json={**sent, "code": wrong})
        assert "Wrong code." in shown_text(response)
    response = browser.post("/sign-in/code", json={**sent, "code": code})
    assert leaves(response)
    del w.__dict__["yann_email"]
    del w.__dict__["yann_code"]


def _member_label(w: World, email: str) -> str:
    """The display name of the member with `email`, as the label of their edit icon on Alice's
    Association screen shows it."""
    page = parse(w.alice.get(f"/association/{w.slug}/association").text)
    for item in page.elements("li"):
        if email in item.text:
            label = next(
                label
                for b in item.elements("button", hidden=True)
                if (label := b.get("aria-label")) and label.startswith("Edit ")
            )
            return label.removeprefix("Edit ")
    raise AssertionError(f"no member {email}")


def _own_member_name(w: World) -> str:
    """Alice's member name, as the label of her edit icon on her Association screen shows it."""
    return _member_label(w, w.alice_email)


def _signed_in_name(w: World, signals: dict[str, Any]) -> str:
    """The display name of who signed in with `signals`, as the header shows it once they sign in
    again on a browser of their own."""
    browser = w.new_client()
    signs_in_by_code(browser, signals["email"])
    # Raw: the parser collapses the spaces inside a name, as a browser does; it is read as sent.
    found = re.search(r'class="user-button"[^>]*>(.*?) ▾</button>', browser.get("/").text, re.S)
    assert found, "not signed in"
    return html.unescape(found.group(1))


def _association_name(w: World, slug: str) -> str:
    """The name of the association `slug`, as the rename dialog of its Association screen fills
    Name with it."""
    page = parse(w.alice.get(f"/association/{slug}/association").text)
    field_ = next(i for i in page.elements("input", hidden=True) if i.has("data-bind:name"))
    value = field_.get("value")
    assert value is not None
    return value


def _slug_is_free(w: World, signals: dict[str, Any]) -> None:
    """The slug of a refused Create association can still be taken, by Bruno."""
    slug = signals.get("slug")
    if isinstance(slug, str):
        response = w.bruno.post("/association/new", json={"name": "Les Lilas", "slug": slug})
        assert redirect_of(response) == f"/association/{slug}"


def _menu_signals(w: World) -> dict[str, Any]:
    return {"date": day_of_week("thursday", 1), "start": "10:00", "end": "13:00", **opened_weeks()}


def _register_signals(weeks_ahead: int) -> Callable[[World], dict[str, Any]]:
    def signals(w: World) -> dict[str, Any]:
        day = day_of_week("thursday", weeks_ahead)
        return {"date": day, "start": "10:00", "end": "13:00", **opened_weeks()}

    return signals


A = "/association/{slug:str}"

ACTIONS: dict[str, Action] = {
    # Account and session
    "sign in": Action(
        "/sign-in",
        lambda w: {"email": w.alice_email, "password": "correct horse", "shared": False},
        user=False,
        association=False,
        wrong={"email": EMAIL, "password": TEXT, "shared": BOOLEAN},
    ),
    "sign out": Action("/sign-out", user=False, association=False),
    "delete account": Action("/delete-account", association=False),
    "set password": Action(
        "/set-password",
        lambda w: {"password": "another long one", "currentPassword": "correct horse"},
        association=False,
        wrong={"password": TEXT},
        optional={"currentPassword": TEXT, "code": TEXT},
        kept_nothing=lambda w, signals: _password_kept(w),
    ),
    "change display name": Action(
        "/display-name",
        lambda w: {"displayName": "Alicia"},
        association=False,
        wrong={"displayName": NAME},
        names={"displayName": lambda w, signals: _signed_in_name(w, {"email": w.alice_email})},
    ),
    "send password code": Action(
        "/set-password/send-code",
        lambda w: {"again": False},
        association=False,
        wrong={"again": BOOLEAN},
        kept_nothing=lambda w, signals: _no_password_code(w),
    ),
    "look up email": Action(
        "/sign-in/email",
        lambda w: {"email": w.alice_email},
        user=False,
        association=False,
        wrong={"email": EMAIL},
    ),
    "request sign-in code": Action(
        "/sign-in/send-code",
        lambda w: {"email": unique_email("Yann")},
        user=False,
        association=False,
        wrong={"email": EMAIL},
    ),
    "sign in by code": Action(
        "/sign-in/code",
        lambda w: {
            "email": w.yann_email,
            "code": w.yann_code,
            "displayName": "Yann",
            "shared": False,
        },
        user=False,
        association=False,
        wrong={"email": EMAIL, "code": TEXT, "displayName": NAME, "shared": BOOLEAN},
        kept_nothing=_code_kept,
        names={"displayName": _signed_in_name},
    ),
    "language": Action("/language", lambda w: {"language": "fr"}, user=False, association=False),
    # Associations and members
    "create association": Action(
        "/association/new",
        lambda w: {"name": "Les Lilas", "slug": unique_slug()},
        association=False,
        wrong={"name": NAME, "slug": TEXT},
        kept_nothing=lambda w, signals: _slug_is_free(w, signals),
        names={"name": lambda w, signals: _association_name(w, signals["slug"])},
    ),
    "add member": Action(
        A + "/association/members",
        lambda w: {"displayName": "Yann", "email": unique_email("Yann"), "role": "volunteer"},
        wrong={"displayName": NAME, "email": EMAIL, "role": ROLE},
        names={"displayName": lambda w, signals: _member_label(w, signals["email"])},
    ),
    "change role": Action(
        A + "/association/members/{user_id:uuid}/role",
        lambda w: {"role": "manager"},
        lambda w: {"user_id": w.chloe_id},
        wrong={"role": ROLE},
        member="user_id",
    ),
    "remove member": Action(
        A + "/association/members/{user_id:uuid}/remove",
        params=lambda w: {"user_id": w.chloe_id},
        member="user_id",
    ),
    "send invitation": Action(
        A + "/association/members/{user_id:uuid}/invite",
        params=lambda w: {"user_id": w.chloe_id},
        member="user_id",
    ),
    "set local name": Action(
        A + "/local-name",
        lambda w: {"localName": "Alicia"},
        optional={"localName": NAME},
        names={"localName": lambda w, signals: _own_member_name(w)},
    ),
    "rename association": Action(
        A + "/rename",
        lambda w: {"name": "Les Lilas"},
        wrong={"name": NAME},
        names={"name": lambda w, signals: _association_name(w, w.slug)},
    ),
    "change identifier": Action(
        A + "/identifier", lambda w: {"slug": unique_slug()}, wrong={"slug": TEXT}
    ),
    "delete association": Action(A + "/delete"),
    # Slots
    "add slot": Action(
        A + "/slots/slots",
        lambda w: {"weekday": "saturday", "start": "10:00", "end": "13:00"},
        wrong={"weekday": WEEKDAY, "start": TIME, "end": TIME},
    ),
    "edit slot": Action(
        A + "/slots/slots/{slot_id:str}/edit",
        lambda w: {"weekday": "friday", "start": "10:00", "end": "13:00"},
        lambda w: {"slot_id": w.slot["id"]},
        wrong={"weekday": WEEKDAY, "start": TIME, "end": TIME},
        ids=("slot_id",),
    ),
    "delete slot": Action(
        A + "/slots/slots/{slot_id:str}/delete",
        params=lambda w: {"slot_id": w.slot["id"]},
        ids=("slot_id",),
    ),
    "set planning period": Action(
        A + "/slots/period",
        lambda w: {"first": day_of_week("monday", 1), "last": day_of_week("sunday", 8)},
        wrong={"first": DATE, "last": DATE},
    ),
    "clear planning period": Action(A + "/slots/period/clear"),
    "add closure": Action(
        A + "/slots/closures",
        lambda w: {
            "first": day_of_week("monday", 7),
            "last": day_of_week("friday", 7),
            "label": "Été",
        },
        wrong={"first": DATE, "last": DATE, "label": LABEL},
    ),
    "edit closure": Action(
        A + "/slots/closures/{closure_id:str}/edit",
        lambda w: {
            "first": day_of_week("monday", 7),
            "last": day_of_week("friday", 7),
            "label": "Été",
        },
        lambda w: {"closure_id": w.closure["id"]},
        wrong={"first": DATE, "last": DATE, "label": LABEL},
        ids=("closure_id",),
    ),
    "delete closure": Action(
        A + "/slots/closures/{closure_id:str}/delete",
        params=lambda w: {"closure_id": w.closure["id"]},
        ids=("closure_id",),
    ),
    "set member preference": Action(
        A + "/slots/preferences/{slot_id:str}/{user_id:str}",
        lambda w: {"value": "preferred"},
        lambda w: {"slot_id": w.slot["id"], "user_id": w.chloe_id},
        wrong={"value": VALUE},
        ids=("slot_id",),
        member="user_id",
    ),
    "create share link": Action(A + "/slots/share-link"),
    "revoke share link": Action(A + "/slots/share-link/revoke"),
    # My availability
    "set my preference": Action(
        A + "/availability/preferences/{slot_id:str}",
        lambda w: {"value": "preferred"},
        lambda w: {"slot_id": w.slot["id"]},
        wrong={"value": VALUE},
        ids=("slot_id",),
    ),
    "add absence": Action(
        A + "/availability/absences",
        lambda w: {"first": day_of_week("monday", 7), "last": day_of_week("friday", 7)},
        wrong={"first": DATE, "last": DATE},
    ),
    "edit absence": Action(
        A + "/availability/absences/{absence_id:str}/edit",
        lambda w: {"first": day_of_week("monday", 7), "last": day_of_week("friday", 7)},
        lambda w: {"absence_id": w.absence["id"]},
        wrong={"first": DATE, "last": DATE},
        ids=("absence_id",),
    ),
    "delete absence": Action(
        A + "/availability/absences/{absence_id:str}/delete",
        params=lambda w: {"absence_id": w.absence["id"]},
        ids=("absence_id",),
    ),
    "cancel registrations": Action(
        A + "/availability/cancel-registrations",
        lambda w: {"registrations": [w.proposed["id"]]},
        wrong={"registrations": ["not a list"]},
    ),
    "set note": Action(
        A + "/availability/note", lambda w: {"text": "Evenings"}, wrong={"text": TEXT}
    ),
    "delete note": Action(A + "/availability/note/delete"),
    # Schedule
    "more weeks": Action(
        A + "/weeks",
        lambda w: {"from": opened_weeks()["from"], "to": opened_weeks()["to"]},
        wrong={"from": DATE, "to": DATE},
    ),
    "weeks again": Action(
        A + "/weeks-again",
        lambda w: {"from": opened_weeks()["from"], "to": opened_weeks()["to"]},
        method="GET",
        wrong={"from": DATE, "to": DATE},
    ),
    "open menu": Action(
        A + "/menu", _menu_signals, wrong={"date": DATE, "start": TIME, "end": TIME}
    ),
    "sign up": Action(
        A + "/sign-up", _register_signals(4), wrong={"date": DATE, "start": TIME, "end": TIME}
    ),
    "propose": Action(
        A + "/propose",
        lambda w: {"user_id": w.chloe_id, **_register_signals(3)(w)},
        wrong={"user_id": [], "date": DATE, "start": TIME, "end": TIME},
        member="user_id",
    ),
    "confirm registration": Action(
        A + "/registrations/{registration_id:str}/confirm",
        lambda w: opened_weeks(),
        lambda w: {"registration_id": w.proposed["id"]},
        ids=("registration_id",),
    ),
    "cancel registration": Action(
        A + "/registrations/{registration_id:str}/cancel",
        lambda w: opened_weeks(),
        lambda w: {"registration_id": w.own["id"]},
        ids=("registration_id",),
    ),
    # My associations
    "ok on my associations": Action(
        A + "/summary/{registration_id:str}/cancel",
        params=lambda w: {"registration_id": w.own["id"]},
        ids=("registration_id",),
    ),
    # Shared schedule
    "shared more weeks": Action(
        "/shared/{token:str}/weeks",
        lambda w: {"from": opened_weeks()["from"], "to": opened_weeks()["to"]},
        lambda w: {"token": w.share_token},
        user=False,
        association=False,
        wrong={"from": DATE, "to": DATE},
    ),
    "shared weeks again": Action(
        "/shared/{token:str}/weeks-again",
        lambda w: {"from": opened_weeks()["from"], "to": opened_weeks()["to"]},
        lambda w: {"token": w.share_token},
        method="GET",
        user=False,
        association=False,
        wrong={"from": DATE, "to": DATE},
    ),
}

UNSEEN = {
    "sign in",
    "sign out",
    "set password",
    "send password code",
    "look up email",
    "request sign-in code",
    "sign in by code",
    "language",
    "more weeks",
    "weeks again",
    "open menu",
    "shared more weeks",
    "shared weeks again",
}
"""The actions whose success the snapshot of the world does not show: they change no state, or
none of its screens show."""

PAGES = {
    "/",
    "/association/new",
    A,
    A + "/association",
    A + "/slots",
    A + "/availability",
    "/shared/{token:str}",
    "/access",
}
"""The routes that answer a full page."""

NOT_SCREENS = {"/static/{file_path:path}"}
"""The routes that serve no screen: the static files and the schema Litestar adds."""


def _rows(keep: Callable[[Action], bool]) -> list[Any]:
    return [pytest.param(action, id=name) for name, action in ACTIONS.items() if keep(action)]


@pytest.fixture
def world(client: Any, new_client: Callable[[], Any]) -> World:
    """A world of its own, for a test whose action succeeds, its snapshot taken."""
    built = World(client, new_client)
    assert built.last
    return built


@pytest.fixture
def bare_world(client: Any, new_client: Callable[[], Any]) -> World:
    """A world of its own, for a test that looks at no snapshot."""
    return World(client, new_client)


@pytest.fixture(scope="module")
def refusing(server: Any) -> World:
    """A world shared by the tests whose action is refused: each checks that it is unchanged."""

    def open_client() -> Any:
        return browser_of(server)

    built = World(open_client(), open_client)
    assert built.last
    return built


def test_every_route_is_an_action_of_the_table_or_a_page() -> None:
    declared = set()
    for route in create_app().routes:
        if route.path in NOT_SCREENS:
            continue
        for method in getattr(route, "methods", set()) - {"OPTIONS", "HEAD"}:
            declared.add((method, route.path))
    actions = {(action.method, action.route) for action in ACTIONS.values()}
    pages = {("GET", path) for path in PAGES}

    assert actions.isdisjoint(pages)
    assert declared == actions | pages


READS = {
    "more weeks",
    "weeks again",
    "open menu",
    "shared more weeks",
    "shared weeks again",
}
"""The actions that only read: their refusal shows in their answer, not in the state."""


def assert_read_refused(action: Action, response: Any) -> None:
    """A refused read answers no content: a plain fragment URL fails, an action shows the
    generic error."""
    if next(name for name, row in ACTIONS.items() if row is action) not in READS:
        return
    if action.method == "GET":
        assert response.status_code >= 400, response.text
    else:
        assert GENERIC in shown_text(response), response.text


def _signed_in(action: Action, world: World) -> Any:
    """The client that runs `action` signed in: Alice's or Bruno's; a client of its own for an
    action without an input `user`."""
    if not action.user:
        return world.new_client()
    return world.bruno if action.by_bruno else world.alice


# The rows themselves: each succeeds with what its screen sends, and the snapshot of the world,
# which the other tests compare, shows its success.
@pytest.mark.parametrize("action", _rows(lambda a: True))
def test_each_action_succeeds_with_what_its_screen_sends(action: Action, world: World) -> None:
    response = action.run(_signed_in(action, world), world)

    assert response.status_code in (200, 204), response.text
    assert GENERIC not in text_of(response.text)
    name = next(name for name, row in ACTIONS.items() if row is action)
    assert world.unchanged() == (name in UNSEEN)


# /common/ui/general/signed-out
# /core/operations/delete-account/signed-out
# /core/operations/set-password/signed-out
# /core/operations/change-display-name/signed-out
# /core/operations/create-association/signed-out
# /core/operations/update-association/signed-out
# /core/operations/delete-association/signed-out
# /core/operations/add-member/signed-out
# /core/operations/change-role/signed-out
# /core/operations/remove-member/signed-out
# /core/operations/send-invitation/signed-out
# /core/operations/set-local-name/signed-out
# /planning/operations/add-slot/signed-out
# /planning/operations/edit-slot/signed-out
# /planning/operations/delete-slot/signed-out
# /planning/operations/add-closure/signed-out
# /planning/operations/edit-closure/signed-out
# /planning/operations/delete-closure/signed-out
# /planning/operations/set-planning-period/signed-out
# /planning/operations/clear-planning-period/signed-out
# /planning/operations/set-preference/signed-out
# /planning/operations/create-share-link/signed-out
# /planning/operations/revoke-share-link/signed-out
# /planning/operations/add-absence/signed-out
# /planning/operations/edit-absence/signed-out
# /planning/operations/delete-absence/signed-out
# /planning/operations/cancel-registrations/signed-out
# /planning/operations/set-note/signed-out
# /planning/operations/delete-note/signed-out
# /planning/operations/get-schedule/signed-out
# /planning/operations/show-occurrence/signed-out
# /planning/operations/register/signed-out
# /planning/operations/change-registration/signed-out
# /planning/operations/remove-member/signed-out
# /planning/operations/delete-account/signed-out
# /planning/operations/delete-association/signed-out
@pytest.mark.parametrize("action", _rows(lambda a: a.user))
def test_signed_out_an_action_leads_to_sign_in_and_changes_nothing(
    action: Action, refusing: World
) -> None:
    signals = action.signals(refusing)

    response = action.run(refusing.new_client(), refusing, signals)

    if action.method == "GET":
        assert response.status_code == 401
    else:
        assert redirect_of(response) == "/"
    assert refusing.unchanged()
    if action.kept_nothing:
        action.kept_nothing(refusing, signals)


# /core/api-server/general/viewer
# /core/api-server/use-session/other-user
# /core/operations/use-session/other-user
# /common/ui/general/signed-out
# /planning/ui/page-schedule/new-day
@pytest.mark.parametrize("action", _rows(lambda a: a.user))
def test_an_action_of_a_page_loaded_for_another_user_leads_to_slash_and_changes_nothing(
    action: Action, world: World
) -> None:
    """The page was loaded for Bruno; Alice has signed in since, in the same browser."""
    as_client = _signed_in(action, world)
    session_id = as_client.cookies["session"]
    signals = action.signals(world)

    response = action.run(as_client, world, signals, viewer=world.bruno_id)

    if action.method == "GET":
        assert response.status_code == 401
    else:
        assert redirect_of(response) == "/"
    assert as_client.cookies.get("session") == session_id
    assert signed_in_as(as_client) == "Alice"
    assert world.unchanged()
    if action.kept_nothing:
        action.kept_nothing(world, signals)


# /core/api-server/use-session/other-user
# /core/operations/use-session/other-user
@pytest.mark.parametrize("key", ["sign out", "sign in", "sign in by code"])
def test_sign_out_and_the_sign_ins_act_on_the_session_whatever_the_user_of_the_page(
    key: str, bare_world: World
) -> None:
    session_id = bare_world.alice.cookies["session"]

    response = ACTIONS[key].run(bare_world.alice, bare_world, viewer=bare_world.bruno_id)

    assert leaves(response)
    assert not stored(session_id)


def _brief(value: Any) -> str:
    """`value` for a test's name, a long text cut short."""
    if isinstance(value, str) and len(value) > 30:
        return f"{value[:3]!r}... of {len(value)} characters"
    return repr(value)


def _malformed(action: Action) -> list[tuple[str, dict[str, Any]]]:
    """Each way to send `action` an input missing, empty where it must not be, or not of its
    type."""
    return [
        (f"{name}={_brief(value)}", {name: value})
        for name, values in [*action.wrong.items(), *action.optional.items()]
        for value in values
    ] + [(f"no {name}", {name: None}) for name in action.wrong]


def _malformed_rows() -> list[Any]:
    return [
        pytest.param(
            action,
            changes,
            id=f"{name}: {variant}",
        )
        for name, action in ACTIONS.items()
        for variant, changes in _malformed(action)
    ]


# /common/api-server/general/malformed
# /core/model/name/long
# /core/model/name/line
# /core/model/email/long
# /planning/model/label/long
# /planning/model/label/line
@pytest.mark.parametrize(("action", "changes"), _malformed_rows())
def test_an_input_missing_or_not_of_its_type_is_refused_and_changes_nothing(
    action: Action, changes: dict[str, Any], refusing: World
) -> None:
    _assert_refused(action, changes, refusing)


# /common/api-server/general/malformed
# /core/model/name/line
# /planning/model/label/line
# /core/model/name/line-break
@pytest.mark.parametrize("line_break", LINE_BREAKS)
@pytest.mark.parametrize(
    ("key", "signal", "value"),
    [
        ("create association", "name", "Les{}Lilas"),
        ("add closure", "label", "Fête{}Noël"),
        ("edit closure", "label", "Fête{}Noël"),
    ],
)
def test_every_kind_of_line_break_inside_is_refused_and_changes_nothing(
    key: str, signal: str, value: str, line_break: str, refusing: World
) -> None:
    _assert_refused(ACTIONS[key], {signal: value.format(line_break)}, refusing)


def _assert_refused(action: Action, changes: dict[str, Any], refusing: World) -> None:
    as_client = _signed_in(action, refusing)
    signals = action.signals(refusing)
    for name, value in changes.items():
        if value is None:
            del signals[name]
        else:
            signals[name] = value
    response = action.run(as_client, refusing, signals)

    assert response.status_code < 500, response.text
    assert refusing.unchanged()
    if None not in changes.values():
        assert_read_refused(action, response)
    if action.user:
        streamed = response.headers.get("content-type", "").startswith("text/event-stream")
        assert not streamed or redirect_of(response) != "/"
    else:
        assert signed_in_as(as_client) is None
    if action.kept_nothing:
        action.kept_nothing(refusing, signals)


def _name_rows() -> list[Any]:
    return [
        pytest.param(action, signal, id=f"{key}: {signal}")
        for key, action in ACTIONS.items()
        for signal in action.names
    ]


def test_every_name_signal_says_how_a_screen_shows_it() -> None:
    for key, action in ACTIONS.items():
        named = {
            signal
            for signal, values in [*action.wrong.items(), *action.optional.items()]
            if values is NAME
        }
        assert set(action.names) == named, key
    assert _name_rows()


# /core/model/name/trimmed
# /core/api-server/general/trimmed
@pytest.mark.parametrize(("action", "signal"), _name_rows())
def test_a_name_given_is_stored_as_its_trimmed_form(
    action: Action, signal: str, bare_world: World
) -> None:
    signals = action.signals(bare_world)
    name = f"{signals[signal]}  à"
    signals[signal] = f" \t{name}\n "

    response = action.run(_signed_in(action, bare_world), bare_world, signals)

    assert response.status_code in (200, 204), response.text
    assert GENERIC not in text_of(response.text)
    assert action.names[signal](bare_world, signals) == name


# /core/model/name/trimmed
# /core/model/name/blank
# /core/model/name/trim
@pytest.mark.parametrize(("action", "signal"), _name_rows())
def test_a_name_given_is_stored_without_the_invisible_characters_at_its_ends(
    action: Action, signal: str, bare_world: World
) -> None:
    signals = action.signals(bare_world)
    name = f"{signals[signal]}\u200b à"
    signals[signal] = f"\u00a0\u200b{name}\u2060\ufeff\u3000"

    response = action.run(_signed_in(action, bare_world), bare_world, signals)

    assert response.status_code in (200, 204), response.text
    assert GENERIC not in text_of(response.text)
    assert action.names[signal](bare_world, signals) == name


# /core/model/name/trimmed
# /core/model/name/blank
@pytest.mark.parametrize(("action", "signal"), _name_rows())
def test_a_character_that_is_not_blank_is_kept_at_the_ends_of_a_name(
    action: Action, signal: str, bare_world: World
) -> None:
    signals = action.signals(bare_world)
    name = f"\u001f{signals[signal]}\u180e"
    signals[signal] = name

    response = action.run(_signed_in(action, bare_world), bare_world, signals)

    assert response.status_code in (200, 204), response.text
    assert GENERIC not in text_of(response.text)
    assert action.names[signal](bare_world, signals) == name


# /core/model/name/trimmed
# /core/model/name/long
@pytest.mark.parametrize("character", ["a", "\U0001f600"])
@pytest.mark.parametrize(("action", "signal"), _name_rows())
def test_a_name_of_100_characters_is_stored_in_full(
    action: Action, signal: str, character: str, bare_world: World
) -> None:
    signals = action.signals(bare_world)
    name = character * 100
    signals[signal] = f" \t{name}\n "

    response = action.run(_signed_in(action, bare_world), bare_world, signals)

    assert response.status_code in (200, 204), response.text
    assert GENERIC not in text_of(response.text)
    assert action.names[signal](bare_world, signals) == name


def _id_rows() -> list[Any]:
    return [
        pytest.param(action, name, id=f"{key}: {name}")
        for key, action in ACTIONS.items()
        for name in action.ids
    ]


# /planning/operations/edit-slot/unknown
# /planning/operations/delete-slot/unknown
# /planning/operations/edit-closure/unknown
# /planning/operations/delete-closure/unknown
# /planning/operations/set-preference/unknown
# /planning/operations/edit-absence/unknown
# /planning/operations/delete-absence/unknown
# /planning/operations/change-registration/unknown
# /planning/ui/general/unknown
# /planning/api-server/general/ids
@pytest.mark.parametrize(("action", "name"), _id_rows())
def test_an_id_that_is_no_id_is_refused_and_changes_nothing(
    action: Action, name: str, refusing: World
) -> None:
    response = action.run(_signed_in(action, refusing), refusing, **{name: "not-an-id"})

    assert response.status_code < 500, response.text
    assert GENERIC in shown_text(response)
    assert refusing.unchanged()


# /planning/operations/set-preference/unknown
# /planning/ui/component-preference/choice-change/unknown
@pytest.mark.parametrize("key", ["set member preference", "set my preference"])
def test_deleting_the_preference_of_a_slot_id_that_is_no_id_is_refused(
    key: str, refusing: World
) -> None:
    action = ACTIONS[key]
    as_client = _signed_in(action, refusing)

    response = action.run(as_client, refusing, {"value": ""}, slot_id="not-an-id")

    assert response.status_code < 500, response.text
    assert GENERIC in shown_text(response)
    assert refusing.unchanged()


def _no_user(action: Action) -> list[Any]:
    """Values of `member` that name no user: in the route, strings; in the signals, also a
    number."""
    in_route = f"{{{action.member}:" in action.route
    return [UNKNOWN_ID, "not-an-id"] + ([] if in_route else [12])


def _member_rows() -> list[Any]:
    return [
        pytest.param(action, value, id=f"{key}: {_brief(value)}")
        for key, action in ACTIONS.items()
        if action.member
        for value in _no_user(action)
    ]


# /core/operations/change-role/not-member
# /core/operations/remove-member/not-member
# /core/operations/send-invitation/not-member
# /planning/operations/set-preference/not-member
# /planning/operations/register/not-member
# /core/api-server/general/ids
@pytest.mark.parametrize(("action", "value"), _member_rows())
def test_a_member_given_that_is_no_user_is_refused_and_changes_nothing(
    action: Action, value: Any, refusing: World
) -> None:
    assert action.member
    as_client = _signed_in(action, refusing)
    if f"{{{action.member}:" in action.route:
        response = action.run(as_client, refusing, **{action.member: value})
    else:
        signals = {**action.signals(refusing), action.member: value}
        response = action.run(as_client, refusing, signals)

    assert response.status_code < 500, response.text
    assert refusing.unchanged()
    assert_read_refused(action, response)


# /planning/operations/cancel-registrations/not-own
# /planning/ui/general/not-own
@pytest.mark.parametrize("value", ["not an id", 12])
def test_a_registration_given_that_is_no_id_is_refused_and_changes_nothing(
    value: Any, refusing: World
) -> None:
    action = ACTIONS["cancel registrations"]
    signals = {"registrations": [refusing.proposed["id"], value]}

    response = action.run(_signed_in(action, refusing), refusing, signals)

    assert response.status_code < 500, response.text
    assert GENERIC in shown_text(response)
    assert refusing.unchanged()


# /core/operations/delete-association/manager
# /core/operations/set-local-name/member
# /core/operations/update-association/manager
# /planning/operations/set-preference/member
# /planning/operations/add-absence/member
# /planning/operations/edit-absence/member
# /planning/operations/delete-absence/member
# /planning/operations/cancel-registrations/member
# /planning/operations/set-note/member
# /planning/operations/delete-note/member
# /planning/operations/get-schedule/member
# /planning/operations/show-occurrence/member
# /planning/operations/register/member
# /planning/operations/change-registration/member
# /planning/operations/add-slot/manager
# /planning/operations/edit-slot/manager
# /planning/operations/delete-slot/manager
# /planning/operations/add-closure/manager
# /planning/operations/edit-closure/manager
# /planning/operations/delete-closure/manager
# /planning/operations/set-planning-period/manager
# /planning/operations/clear-planning-period/manager
# /planning/operations/create-share-link/manager
# /planning/operations/revoke-share-link/manager
@pytest.mark.parametrize("action", _rows(lambda a: a.association))
def test_an_association_that_does_not_exist_is_refused_and_changes_nothing(
    action: Action, refusing: World
) -> None:
    response = action.run(_signed_in(action, refusing), refusing, slug=unique_slug())

    assert response.status_code < 500, response.text
    assert refusing.unchanged()
    assert_read_refused(action, response)


# /core/operations/sign-out/signed-out
@pytest.mark.parametrize("action", _rows(lambda a: a.user and a.method == "POST"))
def test_a_session_signed_out_while_an_action_of_it_runs_stays_deleted(
    action: Action, bare_world: World, server: Any
) -> None:
    as_client = _signed_in(action, bare_world)
    session_id = as_client.cookies["session"]
    finish = hold(server, as_client, action.path(bare_world), action.signals(bare_world))
    assert redirect_of(as_client.post("/sign-out", json={})) == "/"

    finish()

    assert not stored(session_id)
    assert signed_in_as(as_client) is None


@pytest.fixture
def noon_world(client: Any, new_client: Callable[[], Any]) -> World:
    """A world of its own, built at noon in Paris, so that 6 hours later is the same Paris date."""
    paris = ZoneInfo("Europe/Paris")
    clock.move_to(datetime.combine(clock.today("Europe/Paris"), time(12), paris))
    return World(client, new_client)


# /core/api-server/use-session/request
# /core/api-server/use-session/ended
# /core/operations/use-session/ended
# /common/ui/general/signed-out
@pytest.mark.parametrize("action", _rows(lambda a: a.user))
def test_a_shared_session_6_hours_old_is_signed_out_and_its_action_changes_nothing(
    action: Action, noon_world: World
) -> None:
    shared = noon_world.new_client()
    email = noon_world.bruno_email if action.by_bruno else noon_world.alice_email
    signals = {"email": email, "password": "correct horse", "shared": True}
    assert leaves(shared.post("/sign-in", json=signals))
    session_id = shared.cookies["session"]
    clock.shift(timedelta(hours=6, minutes=1))
    noon_world.unchanged()  # The snapshot, taken again 6 hours later.
    sent = action.signals(noon_world)

    response = action.run(shared, noon_world, sent)

    if action.method == "GET":
        assert response.status_code == 401
    else:
        assert redirect_of(response) == "/"
    assert noon_world.unchanged()
    assert not stored(session_id)
    if action.kept_nothing:
        action.kept_nothing(noon_world, sent)


def _answered(response: Any) -> str:
    """What a response gives the page to show: the HTML its `datastar-patch-elements` events
    patch in, or its body as a fragment; nothing when it fails."""
    if response.status_code != 200:
        return ""
    if not response.headers.get("content-type", "").startswith("text/event-stream"):
        return text_of(response.text)
    prefix = "data: elements "
    lines = response.text.split("\n")
    elements = [line.removeprefix(prefix) for line in lines if line.startswith(prefix)]
    return text_of("\n".join(elements))


def _no_code_sent(w: World, signals: dict[str, Any]) -> None:
    """No code was sent to the email of a refused Request sign-in code: once one is asked for,
    it is the only email it has."""
    email = signals["email"]
    assert GENERIC not in shown_text(w.new_client().post("/sign-in/send-code", json=signals))
    assert latest_email(email)
    assert email_count(email) == 1


CROSS_SITE_KEPT: dict[str, Callable[[World, dict[str, Any]], None]] = {
    "request sign-in code": _no_code_sent,
}
"""Checks, for the actions whose refusal neither the snapshot nor their row's `kept_nothing`
shows, that a request from another site changed nothing."""

ANSWERS = READS | {"look up email"}
"""The actions whose answer, not the state, shows their success."""


def _cross_site_rows() -> list[Any]:
    rows = []
    for name, action in ACTIONS.items():
        browsers = ["signed in"] if action.user else ["signed out", "signed in"]
        rows += [pytest.param(action, b, id=f"{name}: {b}") for b in browsers]
    return rows


# /common/api-server/general/action
# /common/api-server/general/cross-site
@pytest.mark.parametrize(("action", "browser"), _cross_site_rows())
def test_an_action_requested_from_another_site_is_refused_and_changes_nothing(
    action: Action, browser: str, refusing: World, server: Any
) -> None:
    """Another site's page runs the action in the user's browser, with its cookies, as a form it
    submits or a script it runs can send it: its signals as a plain-text body, or in the query
    string."""
    name = next(key for key, row in ACTIONS.items() if row is action)
    user = refusing.bruno if action.by_bruno or not action.user else refusing.alice
    own = user if browser == "signed in" else refusing.new_client()
    other_site = browser_of(server)
    del other_site.headers["Datastar-Request"]
    for cookie in own.cookies.jar:
        other_site.cookies.jar.set_cookie(cookie)
    who = signed_in_as(other_site)
    cookies = sorted((cookie.name, cookie.value) for cookie in other_site.cookies.jar)
    signals = action.signals(refusing)
    expected = _answered(action.run(own, refusing, signals)) if name in ANSWERS else ""
    if name in ANSWERS:
        assert expected

    path = action.path(refusing)
    if action.method == "GET":
        response = other_site.get(path, params=signals)
    else:
        body = json.dumps(signals)
        response = other_site.post(path, content=body, headers={"content-type": "text/plain"})

    assert response.status_code < 500, response.text
    assert refusing.unchanged()
    assert signed_in_as(other_site) == who
    assert sorted((cookie.name, cookie.value) for cookie in other_site.cookies.jar) == cookies
    if expected:
        assert expected not in _answered(response)
    if action.kept_nothing:
        action.kept_nothing(refusing, signals)
    if name in CROSS_SITE_KEPT:
        CROSS_SITE_KEPT[name](refusing, signals)
