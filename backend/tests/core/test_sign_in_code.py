import html
import re
import uuid
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest

from tests.conftest import clock
from tests.core.conftest import (
    PASSWORD,
    SIGN_IN_TITLE,
    add_member,
    break_the_mailer,
    create_association,
    email_count,
    email_of_length,
    emails_to,
    heading,
    latest_code,
    latest_email,
    leaves,
    look_up_email,
    mailpit_email,
    member_line,
    my_associations_listed,
    new_code,
    patched,
    run_sql,
    send_code,
    shown_text,
    sign_in,
    sign_in_by_code,
    sign_up,
    signed_in_as,
    signs_in_by_code,
    unique_email,
)
from tests.page import (
    Element,
    field_limits,
    parse,
    part,
    signals_of,
    text_of,
    user_menu_entries,
)

NOT_JOINED = "not joined yet"
FORGOT = "Forgot your password? Get a code by email."
GENERIC = "Something went wrong. Try again."
NO_NAME = "Give your display name."
WRONG_CODE = "Wrong code."
INVALID = "This code is no longer valid. Send a new code."
SHARED = "Shared computer (temporary sign-in)"


def code_sent(email: str) -> str:
    return f"We are sending a 6-digit code to {email}. It is valid for 30 minutes."


def open_to(email: str) -> str:
    return f"No account uses {email} yet. We will send a code to create one."


def not_invited(email: str) -> str:
    return (
        f"No account uses {email}. This site is by invitation only: ask a manager of your "
        "association to add you as a member, then sign in again."
    )


def too_many(email: str) -> str:
    return f"Too many codes were sent to {email}. Try again in an hour."


def field_types(fragment: str) -> dict[str, str]:
    """The fields a piece of HTML shows, by the text of their label, with their input's type."""
    fields = {}
    for label in parse(fragment).elements("label"):
        inputs = list(label.elements("input"))
        if inputs:
            fields[label.text] = inputs[0].get("type") or "text"
    return fields


def submit_names(fragment: str) -> list[str]:
    return [b.text for b in parse(fragment).elements("button") if b.get("type") == "submit"]


def named(fragment: str, name: str) -> list[Element]:
    """The links and buttons a piece of HTML shows whose text is `name`."""
    root = parse(fragment)
    return [e for e in [*root.elements("a"), *root.elements("button")] if e.text == name]


def manager_with_member(client: Any) -> tuple[dict[str, Any], str]:
    """Alice manages an association where she added Chloé, a user without a password; returns
    the association and Chloé's email."""
    sign_up(client, "Alice")
    association = create_association(client)
    chloe_email = unique_email("Chloe")
    add_member(client, association["slug"], "Chloé", chloe_email)
    return association, chloe_email


def stored_code(email: str) -> str:
    """The sign-in code of `email`, read from the database: its email failed, and no screen shows
    it."""
    return str(run_sql("SELECT code FROM sign_in_code WHERE email = :email", email=email))


def invitation_only(monkeypatch: pytest.MonkeyPatch, superuser: str | None = None) -> None:
    monkeypatch.setenv("INVITATION_ONLY", "true")
    if superuser is None:
        monkeypatch.delenv("SUPERUSER_EMAIL", raising=False)
    else:
        monkeypatch.setenv("SUPERUSER_EMAIL", superuser)


class TestEmailStep:
    # /core/ui/page-sign-in/email-step
    # /core/ui/page-sign-in
    # /core/ui/page-sign-in/step
    # /core/ui/page-sign-in/email
    # /core/ui/page-sign-in/shared
    # /core/ui/page-sign-in/continue
    def test_signed_out_slash_shows_the_email_step(self, client: Any) -> None:
        response = client.get("/")

        assert response.status_code == 200
        assert heading(response) == SIGN_IN_TITLE
        main = part(response.text, "main")
        assert field_types(main) == {"Email": "email", SHARED: "checkbox"}
        assert submit_names(main) == ["Continue"]

    # /common/ui/general/limits
    def test_the_email_step_limits_email_to_320_characters(self, client: Any) -> None:
        main = part(client.get("/").text, "main")

        assert field_limits(main)["Email"] == 320

    # /core/ui/page-sign-in/email-step
    def test_the_email_step_offers_no_sign_in_link(self, client: Any) -> None:
        main = part(client.get("/").text, "main")

        assert submit_names(main) == ["Continue"]
        assert named(main, "Sign in with an email link") == []
        # Raw: no URL leads to it, in an attribute either.
        assert "/sign-in-link" not in main

    # /core/ui/page-sign-in/email-step
    # /core/ui/page-sign-in/email
    def test_the_urls_email_parameter_fills_email(self, client: Any) -> None:
        email = unique_email("Chloe")

        response = client.get("/association/jardin", params={"email": email})

        assert response.status_code == 200
        assert heading(response) == SIGN_IN_TITLE
        assert any(email in signals for signals in signals_of(part(response.text, "main")))

    # /core/ui/page-sign-in/email-step
    def test_the_urls_email_parameter_is_shown_safely(self, client: Any) -> None:
        response = client.get("/", params={"email": "'\"><script>alert(1)</script>"})

        assert response.status_code == 200
        assert heading(response) == SIGN_IN_TITLE
        # Raw: the escaping shows only in the markup.
        assert "<script>alert(1)</script>" not in html.unescape(response.text)

    # /core/ui/page-sign-in
    @pytest.mark.parametrize("path", ["/association/new", "/association/jardin/association"])
    def test_shows_at_the_url_of_any_page_signed_out(self, client: Any, path: str) -> None:
        response = client.get(path)

        assert response.status_code == 200
        assert response.url.path == path
        assert heading(response) == SIGN_IN_TITLE


class TestEmail:
    # /core/model/email/form
    # /core/model/email/long
    # /common/api-server/general/malformed
    # /core/ui/page-sign-in/error
    @pytest.mark.parametrize(
        "email",
        [
            "",
            "alice",
            "@example.org",
            "alice@",
            "alice@example@org",
            "ali ce@example.org",
            "alice@exam\u00a0ple.org",
            email_of_length(321),
        ],
    )
    def test_what_is_not_an_email_is_refused(self, client: Any, email: str) -> None:
        response = look_up_email(client, email)

        assert GENERIC in shown_text(response)
        assert GENERIC in shown_text(send_code(client, email))

    # /core/model/email/form
    # /core/model/email/long
    @pytest.mark.parametrize(
        "email", ["a@b", "chlo\u00e9@example.org", "a+b.c@example.org", None], ids=str
    )
    def test_an_email_of_any_other_form_is_accepted(self, client: Any, email: str | None) -> None:
        email = email or email_of_length(320, uuid.uuid4().hex)

        assert open_to(email) in shown_text(look_up_email(client, email))

    # /core/api-server/general/lower-case
    # /core/model/email/normal-email
    # /core/ui/page-sign-in/looked-up
    def test_the_email_shows_and_is_sent_to_in_lower_case(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Bruno")
        typed = email.upper()

        offered = shown_text(look_up_email(client, typed))
        assert open_to(email) in offered
        assert typed not in offered
        sent = shown_text(send_code(client, typed))
        assert code_sent(email) in sent
        assert typed not in sent
        assert [str(message["To"]) for message in emails_to(email)] == [email]

        sign_up(new_client(), "Alice", alice := unique_email("Alice"))
        password_step = shown_text(look_up_email(client, alice.upper()))
        assert alice in password_step
        assert alice.upper() not in password_step


class TestInitialState:
    # /core/operations/general/empty
    def test_an_email_never_used_has_no_account_and_no_code(self, client: Any) -> None:
        email = unique_email("Alice")

        assert open_to(email) in shown_text(look_up_email(client, email))
        assert INVALID in shown_text(sign_in_by_code(client, email, "123456", "Alice"))
        assert email_count(email) == 0


class TestLookUpEmail:
    # /core/operations/look-up-email/password
    # /core/ui/page-sign-in/email-submit
    # /core/ui/page-sign-in/email-submit/password
    # /core/ui/page-sign-in/password-step
    # /core/ui/page-sign-in/password-email
    # /core/ui/page-sign-in/password
    # /core/ui/page-sign-in/sign-in
    # /core/ui/page-sign-in/forgot
    def test_an_email_with_a_password_shows_the_password_step(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)

        response = look_up_email(client, email)

        fragment = patched(response)
        assert email in text_of(fragment)
        assert named(fragment, "Change")
        assert field_types(fragment) == {"Password": "password"}
        assert submit_names(fragment) == ["Sign in"]
        assert named(fragment, FORGOT)
        assert email_count(email) == 1

    # /core/operations/look-up-email/password
    # /core/model/email/normal-email
    def test_ignores_the_case_of_the_email(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)

        response = look_up_email(client, email.upper())

        assert field_types(patched(response)) == {"Password": "password"}

    # /core/operations/look-up-email/no-password
    # /core/ui/page-sign-in/email-submit/no-password
    # /core/ui/page-sign-in/code-step
    # /core/ui/page-sign-in/sent
    # /core/ui/page-sign-in/code-email
    # /core/ui/page-sign-in/code
    # /core/ui/page-sign-in/code-sign-in
    # /core/ui/page-sign-in/send-again
    def test_a_member_added_by_a_manager_is_sent_a_code(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        _, chloe_email = manager_with_member(client)

        response = look_up_email(new_client(), chloe_email)

        fragment = patched(response)
        assert code_sent(chloe_email) in text_of(fragment)
        assert named(fragment, "Change")
        assert set(field_types(fragment)) == {"Code"}
        assert submit_names(fragment) == ["Sign in"]
        assert named(fragment, "Send a new code")
        assert re.fullmatch(r"\d{6}", latest_code(chloe_email))

    # /core/operations/look-up-email/open
    # /core/ui/page-sign-in/email-submit/open
    # /core/ui/page-sign-in/open
    # /core/ui/page-sign-in/send
    def test_an_email_without_an_account_offers_to_send_a_code(self, client: Any) -> None:
        email = unique_email("Bruno")

        response = look_up_email(client, email)

        fragment = patched(response)
        assert open_to(email) in text_of(fragment)
        assert named(fragment, "Send me a code")
        assert email_count(email) == 0

    # /core/operations/look-up-email/not-invited
    # /core/ui/page-sign-in/email-submit/not-invited
    # /core/model/configuration/open-to
    def test_invitation_only_an_unknown_email_is_not_invited(
        self, client: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        email = unique_email("Mallory")
        invitation_only(monkeypatch, unique_email("Root"))

        response = look_up_email(client, email)

        assert not_invited(email) in shown_text(response)
        assert open_to(email) not in shown_text(response)
        assert email_count(email) == 0

    # /core/operations/look-up-email/not-invited
    # /core/ui/page-sign-in/email-submit/not-invited
    def test_invitation_only_without_a_superuser_an_unknown_email_is_not_invited(
        self, client: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        email = unique_email("Mallory")
        invitation_only(monkeypatch)

        assert not_invited(email) in shown_text(look_up_email(client, email))

    # /core/api-server/general/lower-case
    # /core/operations/look-up-email/open
    # /core/model/configuration/open-to
    def test_invitation_only_the_superuser_can_create_an_account(
        self, client: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        email = unique_email("Root")
        invitation_only(monkeypatch, email.upper())

        assert open_to(email) in shown_text(look_up_email(client, email))

    # /core/operations/look-up-email/no-password
    def test_invitation_only_an_added_member_is_sent_a_code(
        self, client: Any, new_client: Callable[[], Any], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _, chloe_email = manager_with_member(client)
        invitation_only(monkeypatch)

        assert code_sent(chloe_email) in shown_text(look_up_email(new_client(), chloe_email))

    # /core/operations/look-up-email/open
    # /core/model/configuration/open-to
    @pytest.mark.parametrize("value", [None, "", "false", "yes"])
    def test_sign_up_is_open_unless_invitation_only_is_true(
        self, value: str | None, client: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        if value is None:
            monkeypatch.delenv("INVITATION_ONLY", raising=False)
        else:
            monkeypatch.setenv("INVITATION_ONLY", value)
        email = unique_email("Alice")

        assert open_to(email) in shown_text(look_up_email(client, email))


class TestRequestSignInCode:
    # /core/operations/request-sign-in-code/sent
    # /core/ui/page-sign-in/send-code
    # /core/ui/page-sign-in/send-code/sent
    # /core/ui/page-sign-in/code-step
    # /core/ui/page-sign-in/sent
    # /core/ui/page-sign-in/display-name
    def test_an_unknown_email_gets_a_code_and_a_display_name_field(self, client: Any) -> None:
        email = unique_email("Bruno")

        response = send_code(client, email)

        fragment = patched(response)
        assert code_sent(email) in text_of(fragment)
        assert set(field_types(fragment)) == {"Display name", "Code"}
        assert submit_names(fragment) == ["Sign in"]
        assert named(fragment, "Send a new code")
        assert re.fullmatch(r"\d{6}", latest_code(email))

    # /common/ui/general/limits
    def test_the_code_step_limits_display_name_to_100_characters(self, client: Any) -> None:
        fragment = patched(send_code(client, unique_email("Bruno")))

        assert field_limits(fragment)["Display name"] == 100

    # /core/operations/request-sign-in-code/sent
    # /core/ui/page-sign-in/code-step
    def test_an_email_with_an_account_gets_no_display_name_field(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)

        response = send_code(client, email)

        assert code_sent(email) in shown_text(response)
        assert set(field_types(patched(response))) == {"Code"}

    # /core/operations/request-sign-in-code/sent
    # /core/outbound/sign-in-code/email
    # /core/outbound/sign-in-code/accepted
    @pytest.mark.usefixtures("real_smtp")
    def test_the_email_gives_the_code(self, client: Any) -> None:
        email = unique_email("Bruno")

        code = new_code(client, email)

        sent = mailpit_email(email)
        assert sent["Subject"] == f"Your Gilda code: {code}"
        assert re.search(rf"^\s*{code}\s*$", sent["Text"], re.MULTILINE)

    # /core/operations/request-sign-in-code/sent
    # /core/outbound/general/language
    # /core/outbound/sign-in-code/email
    def test_the_email_is_in_the_interfaces_language(self, client: Any) -> None:
        client.cookies.set("language", "fr")
        email = unique_email("Bruno")

        code = new_code(client, email, headers={"Accept-Language": "en"})

        assert latest_email(email)["Subject"] == f"Votre code Gilda : {code}"

    # /core/operations/request-sign-in-code/sent
    # /core/outbound/general/language
    def test_the_email_follows_the_browser_without_a_choice(self, client: Any) -> None:
        email = unique_email("Bruno")

        code = new_code(client, email, headers={"Accept-Language": "fr-FR,fr;q=0.9"})

        assert latest_email(email)["Subject"] == f"Votre code Gilda : {code}"

    # /core/operations/request-sign-in-code/sent
    # /core/operations/sign-in-by-code/invalid
    # /core/model/signincode/usable
    def test_the_code_lasts_30_minutes(self, client: Any, new_client: Callable[[], Any]) -> None:
        first, second = unique_email("Bruno"), unique_email("Chloe")
        first_code = new_code(client, first)
        second_code = new_code(client, second)

        clock.shift(timedelta(minutes=29))
        early = new_client()
        assert leaves(sign_in_by_code(early, first, first_code, "Bruno"))
        clock.shift(timedelta(minutes=2))
        late = new_client()
        response = sign_in_by_code(late, second, second_code, "Chloé")

        assert INVALID in shown_text(response)
        assert signed_in_as(late) is None

    # /core/operations/request-sign-in-code/sent
    # /core/model/core/code-single
    # /core/operations/sign-in-by-code/wrong
    def test_a_new_code_replaces_the_previous_one(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Bruno")
        first = new_code(client, email)
        second = new_code(client, email.upper())

        if first != second:
            response = sign_in_by_code(new_client(), email, first, "Bruno")
            assert WRONG_CODE in shown_text(response)
        assert leaves(sign_in_by_code(client, email, second, "Bruno"))

    # /core/operations/request-sign-in-code/sent
    # /core/model/core/code-single
    def test_a_new_code_starts_without_wrong_tries(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Bruno")
        first = new_code(client, email)
        wrong = "000000" if first != "000000" else "111111"
        for _ in range(4):
            assert WRONG_CODE in shown_text(sign_in_by_code(client, email, wrong, "Bruno"))
        code = new_code(client, email)
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(4):
            assert WRONG_CODE in shown_text(sign_in_by_code(client, email, wrong, "Bruno"))

        assert leaves(sign_in_by_code(client, email, code, "Bruno"))

    # /core/operations/request-sign-in-code/sent
    # /core/model/email/normal-email
    # /core/model/core/email
    def test_the_email_is_compared_ignoring_case(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)
        code = new_code(client, email.upper())

        response = sign_in_by_code(client, email, code)

        assert leaves(response)
        assert signed_in_as(client) == "Alice"

    # /core/operations/request-sign-in-code/too-many
    # /core/ui/page-sign-in/send-code/too-many
    def test_a_sixth_code_within_the_hour_is_refused(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Bruno")
        for index in range(5):
            new_code(client, email.upper() if index % 2 else email)
        last = latest_code(email)
        clock.shift(timedelta(minutes=29))

        response = send_code(new_client(), email)

        assert too_many(email) in shown_text(response)
        assert email_count(email) == 5
        assert leaves(sign_in_by_code(client, email, last, "Bruno"))

    # /core/operations/request-sign-in-code/too-many
    def test_codes_can_be_sent_again_an_hour_later(self, client: Any) -> None:
        email = unique_email("Bruno")
        for _ in range(5):
            new_code(client, email)
        clock.shift(timedelta(hours=1, seconds=1))

        response = send_code(client, email)

        assert code_sent(email) in shown_text(response)
        assert too_many(email) not in shown_text(response)

    # /core/operations/request-sign-in-code/too-many
    def test_the_codes_of_another_email_do_not_count(self, client: Any) -> None:
        for _ in range(5):
            new_code(client, unique_email("Bruno"))
        email = unique_email("Chloe")

        assert code_sent(email) in shown_text(send_code(client, email))

    # /core/operations/request-sign-in-code/sent
    # /core/ui/page-sign-in/send-code/sent
    def test_a_code_whose_email_fails_answers_as_sent_and_replaces_the_previous_one(
        self, client: Any, new_client: Callable[[], Any], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        email = unique_email("Bruno")
        code = new_code(client, email)
        break_the_mailer(monkeypatch)

        response = send_code(client, email)

        assert code_sent(email) in shown_text(response)
        assert set(field_types(patched(response))) == {"Display name", "Code"}
        assert email_count(email) == 1
        stored = stored_code(email)
        if stored != code:
            refused = sign_in_by_code(new_client(), email, code, "Bruno")
            assert WRONG_CODE in shown_text(refused)
        assert leaves(sign_in_by_code(client, email, stored, "Bruno"))

    # /core/operations/request-sign-in-code/sent
    # /core/operations/request-sign-in-code/too-many
    def test_a_code_whose_email_fails_counts(
        self, client: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        email = unique_email("Bruno")
        for _ in range(4):
            new_code(client, email)
        break_the_mailer(monkeypatch)
        assert code_sent(email) in shown_text(send_code(client, email))
        monkeypatch.undo()

        assert too_many(email) in shown_text(send_code(client, email))
        assert email_count(email) == 4

    # /core/operations/request-sign-in-code/not-invited
    # /core/ui/page-sign-in/send-code/not-invited
    def test_invitation_only_an_unknown_email_gets_no_code(
        self, client: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        email = unique_email("Mallory")
        invitation_only(monkeypatch)

        response = send_code(client, email)

        assert not_invited(email) in shown_text(response)
        assert email_count(email) == 0


class TestSignInByCode:
    # /core/operations/sign-in-by-code/created
    # /core/ui/page-sign-in/code-submit
    # /core/ui/page-sign-in/code-submit/created
    def test_an_unknown_email_creates_its_account(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Bruno")
        code = new_code(client, email)

        response = sign_in_by_code(client, email, code, "Bruno")

        assert leaves(response)
        assert signed_in_as(client) == "Bruno"
        assert user_menu_entries(client.get("/").text)[0] == "Set a password"
        assert my_associations_listed(client) == []

    # /core/operations/sign-in-by-code/created
    # /core/operations/add-member/existing-user
    def test_the_created_account_has_its_email_confirmed(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, _ = manager_with_member(client)
        email = unique_email("Bruno")
        bruno = new_client()
        assert leaves(signs_in_by_code(bruno, email, "Bruno"))

        add_member(client, association["slug"], "Someone", email)

        assert signed_in_as(bruno) == "Bruno"
        line = member_line(client, association["slug"], email)
        assert line.startswith(f"Someone {email} ")
        assert NOT_JOINED not in line

    # /core/operations/sign-in-by-code/existing
    # /core/ui/page-sign-in/code-submit/existing
    # /core/model/session/verified-user
    def test_a_member_added_by_a_manager_signs_in_and_joins(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        association, chloe_email = manager_with_member(client)
        chloe = new_client()
        code = new_code(chloe, chloe_email)

        response = sign_in_by_code(chloe, chloe_email, code, "Someone else")

        assert leaves(response)
        assert signed_in_as(chloe) == "Chloé"
        assert [a.name for a in my_associations_listed(chloe)] == [association["name"]]
        assert NOT_JOINED not in member_line(client, association["slug"], chloe_email)

    # /core/operations/sign-in-by-code/existing
    def test_a_user_with_a_password_signs_in_and_keeps_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        email = unique_email("Alice")
        sign_up(new_client(), "Alice", email)

        response = signs_in_by_code(client, email)

        assert leaves(response)
        assert signed_in_as(client) == "Alice"
        assert leaves(sign_in(new_client(), email, PASSWORD))

    # /core/operations/sign-in-by-code/created
    def test_the_code_signs_in_once(self, client: Any, new_client: Callable[[], Any]) -> None:
        email = unique_email("Bruno")
        code = new_code(client, email)
        assert leaves(sign_in_by_code(client, email, code, "Bruno"))
        other = new_client()

        response = sign_in_by_code(other, email, code)

        assert INVALID in shown_text(response)
        assert signed_in_as(other) is None

    # /core/operations/sign-in-by-code/created
    # /core/model/core/session-id
    def test_replaces_the_session_the_browser_came_with(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        sign_up(client, "Mallory")
        planted = client.cookies["session"]
        email = unique_email("Bruno")
        code = new_code(client, email)

        response = sign_in_by_code(client, email, code, "Bruno")

        assert response.cookies.get("session") not in (None, planted)
        assert signed_in_as(client) == "Bruno"
        stale = new_client()
        stale.cookies.set("session", planted)
        assert signed_in_as(stale) is None

    # /core/operations/sign-in-by-code/invalid
    # /core/ui/page-sign-in/code-submit/invalid
    def test_an_email_without_a_code_is_refused(self, client: Any) -> None:
        email = unique_email("Bruno")

        response = sign_in_by_code(client, email, "123456", "Bruno")

        assert INVALID in shown_text(response)
        assert signed_in_as(client) is None

    # /core/operations/sign-in-by-code/wrong
    # /core/ui/page-sign-in/code-submit/wrong
    def test_a_wrong_code_is_refused(self, client: Any) -> None:
        email = unique_email("Bruno")
        code = new_code(client, email)
        wrong = "000000" if code != "000000" else "111111"

        response = sign_in_by_code(client, email, wrong, "Bruno")

        assert WRONG_CODE in shown_text(response)
        assert signed_in_as(client) is None
        assert leaves(sign_in_by_code(client, email, code, "Bruno"))

    # /core/operations/sign-in-by-code/wrong
    # /core/operations/sign-in-by-code/invalid
    # /core/ui/page-sign-in/code-submit/invalid
    # /core/model/signincode/usable
    def test_after_five_wrong_codes_the_code_is_no_longer_valid(self, client: Any) -> None:
        email = unique_email("Bruno")
        code = new_code(client, email)
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            assert WRONG_CODE in shown_text(sign_in_by_code(client, email, wrong, "Bruno"))

        response = sign_in_by_code(client, email, code, "Bruno")

        assert INVALID in shown_text(response)
        assert signed_in_as(client) is None

    # /core/operations/sign-in-by-code/not-invited
    # /core/ui/page-sign-in/code-submit/not-invited
    def test_invitation_only_an_unknown_email_is_refused_and_not_created(
        self, client: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        email = unique_email("Mallory")
        code = new_code(client, email)
        invitation_only(monkeypatch)

        response = sign_in_by_code(client, email, code, "Mallory")

        assert not_invited(email) in shown_text(response)
        assert signed_in_as(client) is None
        monkeypatch.undo()
        assert open_to(email) in shown_text(look_up_email(client, email))

    # /core/operations/sign-in-by-code/wrong
    # /core/operations/sign-in-by-code/not-invited
    def test_invitation_only_a_wrong_code_is_still_a_wrong_try(
        self, client: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        email = unique_email("Mallory")
        code = new_code(client, email)
        wrong = "000000" if code != "000000" else "111111"
        invitation_only(monkeypatch)
        for _ in range(5):
            assert WRONG_CODE in shown_text(sign_in_by_code(client, email, wrong, "Mallory"))
        monkeypatch.undo()

        assert INVALID in shown_text(sign_in_by_code(client, email, code, "Mallory"))

    # /core/operations/sign-in-by-code/not-invited
    # /core/operations/sign-in-by-code/no-name
    def test_invitation_only_without_a_display_name_is_not_invited(
        self, client: Any, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        email = unique_email("Mallory")
        code = new_code(client, email)
        invitation_only(monkeypatch)

        response = sign_in_by_code(client, email, code)

        assert not_invited(email) in shown_text(response)
        assert NO_NAME not in shown_text(response)

    # /core/operations/sign-in-by-code/no-name
    # /core/ui/page-sign-in/code-submit/no-name
    # /core/model/name/trimmed
    # /core/ui/page-sign-in/code-submit/displayname
    @pytest.mark.parametrize("display_name", [None, "", " \t\n ", "x" * 101, "Bruno\nMartin"])
    def test_an_unknown_email_without_a_valid_display_name_is_refused(
        self, client: Any, display_name: str | None
    ) -> None:
        email = unique_email("Bruno")
        code = new_code(client, email)

        response = sign_in_by_code(client, email, code, display_name)

        assert NO_NAME in shown_text(response)
        assert signed_in_as(client) is None
        assert open_to(email) in shown_text(look_up_email(client, email))
        assert leaves(sign_in_by_code(client, email, code, "Bruno"))

    # /core/operations/sign-in-by-code/existing
    def test_an_existing_user_needs_no_display_name(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        _, chloe_email = manager_with_member(client)
        chloe = new_client()

        response = signs_in_by_code(chloe, chloe_email)

        assert leaves(response)
        assert signed_in_as(chloe) == "Chloé"
