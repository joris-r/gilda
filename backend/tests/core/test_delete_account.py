from collections.abc import Callable
from typing import Any

from tests.core.conftest import (
    add_member,
    create_association,
    leaves,
    member_line,
    members_roles,
    names_listed,
    new_code,
    redirect_of,
    run_sql,
    send_code,
    shown_text,
    sign_in,
    sign_in_by_code,
    sign_up,
    signed_in_as,
    signs_in_by_code,
    unique_email,
    user_id_of,
)
from tests.page import buttons_named, part, text_of

UNKNOWN = "This association does not exist or you are not a member."


def delete_account(client: Any) -> Any:
    """Confirms "Delete my account", as the dialog does."""
    return client.post("/delete-account")


# Delete my account


# /core/operations/delete-account/deleted
# /core/ui/dialog-delete-my-account/confirm-click
# /core/ui/dialog-delete-my-account/confirm-click/deleted
def test_delete_my_account_leads_to_sign_in(client: Any) -> None:
    sign_up(client, "Alice")

    response = delete_account(client)

    assert leaves(response)
    assert signed_in_as(client) is None


# /core/operations/delete-account/signed-out
# /common/ui/general/signed-out
def test_delete_my_account_when_already_signed_out_leads_to_sign_in(client: Any) -> None:
    response = delete_account(client)

    assert leaves(response)
    assert signed_in_as(client) is None


# /core/ui/dialog-password/send-code/email
def test_asking_for_a_code_once_the_account_was_deleted_elsewhere_leads_to_sign_in(
    client: Any, new_client: Callable[[], Any]
) -> None:
    email = unique_email("Alice")
    sign_up(client, "Alice", email)
    other = new_client()
    assert leaves(sign_in(other, email))
    delete_account(client)

    response = other.post("/set-password/send-code", json={"again": False})

    assert redirect_of(response) == "/"
    assert signed_in_as(other) is None


# /core/operations/delete-account/deleted
# /core/model/core/live-account
def test_signs_out_every_session_of_the_user(client: Any, new_client: Callable[[], Any]) -> None:
    email = unique_email("Alice")
    sign_up(client, "Alice", email)
    other = new_client()
    assert leaves(sign_in(other, email))

    delete_account(client)

    assert signed_in_as(client) is None
    assert signed_in_as(other) is None


# /core/operations/delete-account/deleted
# /core/operations/sign-in/no-account
def test_the_password_no_longer_signs_in(client: Any, new_client: Callable[[], Any]) -> None:
    email = unique_email("Alice")
    sign_up(client, "Alice", email)

    delete_account(client)

    browser = new_client()
    assert "Wrong password." in shown_text(sign_in(browser, email))
    assert signed_in_as(browser) is None


def password_failures_of(user_id: str) -> int:
    """How many PasswordFailures the user with `user_id` has, read from the database: no screen
    shows them."""
    count: int = run_sql(
        "SELECT count(*) FROM password_failure WHERE user_id = CAST(:user_id AS uuid)",
        user_id=user_id,
    )
    return count


# /core/operations/delete-account/deleted
def test_the_password_failures_of_the_user_are_deleted(
    client: Any, new_client: Callable[[], Any]
) -> None:
    email = unique_email("Alice")
    alice = sign_up(client, "Alice", email)
    bruno_email = unique_email("Bruno")
    bruno = sign_up(new_client(), "Bruno", bruno_email)
    browser = new_client()
    for index in range(3):
        assert "Wrong password." in shown_text(sign_in(browser, email, f"not the password {index}"))
    assert "Wrong password." in shown_text(sign_in(browser, bruno_email, "not the password"))
    assert password_failures_of(alice["id"]) == 3

    delete_account(client)

    assert password_failures_of(alice["id"]) == 0
    assert password_failures_of(bruno["id"]) == 1


# /core/operations/delete-account/deleted
# /core/operations/sign-in-by-code/invalid
def test_a_pending_sign_in_code_no_longer_works(client: Any, new_client: Callable[[], Any]) -> None:
    email = unique_email("Alice")
    sign_up(client, "Alice", email)
    code = new_code(new_client(), email)

    delete_account(client)

    browser = new_client()
    response = sign_in_by_code(browser, email, code, "Alice")
    assert "This code is no longer valid. Send a new code." in shown_text(response)
    assert signed_in_as(browser) is None


# /core/operations/delete-account/deleted
# /core/operations/request-sign-in-code/too-many
def test_the_codes_sent_to_the_email_no_longer_count(
    client: Any, new_client: Callable[[], Any]
) -> None:
    email = unique_email("Alice")
    sign_up(client, "Alice", email)
    other = new_client()
    for _ in range(4):
        new_code(other, email)

    delete_account(client)

    response = send_code(other, email)
    assert f"We are sending a 6-digit code to {email}." in shown_text(response)
    assert "Too many codes" not in shown_text(response)


# /core/operations/delete-account/deleted
# /core/operations/sign-in-by-code/created
# /core/model/user/deleted
def test_the_email_can_be_used_by_a_new_account(client: Any, new_client: Callable[[], Any]) -> None:
    email = unique_email("Alice")
    old = sign_up(client, "Alice", email)
    delete_account(client)

    again = new_client()
    assert leaves(signs_in_by_code(again, email, "Alice B."))

    assert signed_in_as(again) == "Alice B."
    assert user_id_of(email) != old["id"]


# /core/operations/delete-account/deleted
# /core/operations/add-member/new-user
# /core/ui/page-association/not-joined
def test_the_email_can_be_added_as_a_new_member(client: Any, new_client: Callable[[], Any]) -> None:
    email = unique_email("Bruno")
    bruno = new_client()
    old = sign_up(bruno, "Bruno", email)
    delete_account(bruno)
    sign_up(client, "Alice")
    association = create_association(client)

    added = add_member(client, association["slug"], "Bruno B.", email)

    assert added["user_id"] != old["id"]
    assert member_line(client, association["slug"], email).startswith(
        f"Bruno B. not joined yet {email} "
    )


# /core/operations/delete-account/deleted
# /core/model/core/live-account
def test_ends_every_membership(client: Any, new_client: Callable[[], Any]) -> None:
    sign_up(client, "Alice")
    first = create_association(client, "Jardin partagé des Lilas")
    second = create_association(client, "Repair Café Belleville")
    bruno = new_client()
    email = unique_email("Bruno")
    sign_up(bruno, "Bruno", email)
    add_member(client, first["slug"], "Bruno", email)
    add_member(client, second["slug"], "Bruno", email, "manager")

    delete_account(bruno)

    assert members_roles(client, first["slug"]) == {"Alice": "manager"}
    assert members_roles(client, second["slug"]) == {"Alice": "manager"}


# /core/operations/delete-account/last-manager
# /core/ui/page-association/add
# /core/model/core/manager
def test_the_remaining_members_become_managers_when_the_only_manager_leaves(
    client: Any, new_client: Callable[[], Any]
) -> None:
    sign_up(client, "Alice")
    association = create_association(client)
    bruno = new_client()
    bruno_email = unique_email("Bruno")
    sign_up(bruno, "Bruno", bruno_email)
    add_member(client, association["slug"], "Bruno", bruno_email)
    add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

    assert delete_account(client).status_code == 200

    assert members_roles(bruno, association["slug"]) == {"Bruno": "manager", "Chloé": "manager"}
    page = bruno.get(f"/association/{association['slug']}/association").text
    assert buttons_named(page, "+ Add a member")


# /core/operations/delete-account/last-manager
def test_roles_are_kept_when_another_manager_remains(
    client: Any, new_client: Callable[[], Any]
) -> None:
    sign_up(client, "Alice")
    association = create_association(client)
    zoe = new_client()
    zoe_email = unique_email("Zoe")
    sign_up(zoe, "Zoé", zoe_email)
    add_member(client, association["slug"], "Zoé", zoe_email, "manager")
    add_member(client, association["slug"], "Chloé", unique_email("Chloe"))

    delete_account(client)

    assert members_roles(zoe, association["slug"]) == {"Zoé": "manager", "Chloé": "volunteer"}


# /core/operations/delete-account/deleted
# /core/ui/dialog-delete-my-account/confirm-click/deleted
def test_the_only_member_of_an_association_can_delete_their_account(
    client: Any, new_client: Callable[[], Any]
) -> None:
    email = unique_email("Alice")
    sign_up(client, "Alice", email)
    association = create_association(client)

    response = delete_account(client)

    assert redirect_of(response) == "/"
    assert signed_in_as(client) is None
    assert "Wrong password." in shown_text(sign_in(new_client(), email))
    again = new_client()
    sign_up(again, "Alice", email)
    assert names_listed(again) == []
    members = again.get(f"/association/{association['slug']}/association")
    assert members.status_code == 200
    assert UNKNOWN in text_of(part(members.text, "main"))
