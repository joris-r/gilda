import asyncio
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest

from gilda.core.repositories import MembershipRepository
from tests.core.conftest import (
    add_member,
    change_display_name,
    create_association,
    set_local_name,
    shown_text,
    sign_up,
    unique_email,
    unique_slug,
)
from tests.core.test_member_names import assert_distinct_names, managed, names_shown

PAUSE = 0.5


@pytest.fixture
def slow_reads(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Lets a request that has read the members of an association wait a moment before it goes
    on, so that a request made at the same time reaches its own read if nothing stops it."""

    original = MembershipRepository.list

    async def list_then_wait(self: Any, *args: Any, **kwargs: Any) -> Any:

        members = await original(self, *args, **kwargs)
        await asyncio.sleep(PAUSE)
        return members

    monkeypatch.setattr(MembershipRepository, "list", list_then_wait)
    yield


def adding(client: Any, slug: str, name: str, email: str) -> Callable[[], Any]:
    """Add a member, sent from a thread: no read of the database."""
    return lambda: client.post(
        f"/association/{slug}/association/members",
        json={"displayName": name, "email": email, "role": "volunteer"},
    )


def at_the_same_time(*requests: Callable[[], Any]) -> list[Any]:
    with ThreadPoolExecutor(len(requests)) as pool:
        futures = [pool.submit(request) for request in requests]
        return [future.result(timeout=30) for future in futures]


class TestOneAtATime:
    # /core/operations/general/one-at-a-time
    # /core/operations/add-member/suffixes
    def test_two_members_added_at_the_same_time_with_one_name_are_told_apart(
        self, client: Any, slow_reads: None
    ) -> None:
        association = managed(client)

        answers = at_the_same_time(
            adding(client, association["slug"], "Dana", unique_email("Dana1")),
            adding(client, association["slug"], "Dana", unique_email("Dana2")),
        )

        assert all(" added." in shown_text(answer) for answer in answers)
        # @dev43:unsure
        assert set(names_shown(client, association)) == {"Alice", "Dana", "Dana-1"}
        assert_distinct_names(association)

    # /core/operations/general/one-at-a-time
    # /core/operations/set-local-name/taken
    def test_one_free_local_name_chosen_at_the_same_time_goes_to_one_member_only(
        self, client: Any, new_client: Callable[[], Any], slow_reads: None
    ) -> None:
        association = managed(client)
        bruno, chloe = new_client(), new_client()
        for member, name in ((bruno, "Bruno"), (chloe, "Chloé")):
            email = unique_email(name)
            sign_up(member, name, email)
            add_member(client, association["slug"], name, email)

        answers = at_the_same_time(
            lambda: set_local_name(bruno, association["slug"], "Dana"),
            lambda: set_local_name(chloe, association["slug"], "Dana"),
        )

        assert_distinct_names(association)
        texts = [shown_text(answer) for answer in answers]
        assert sum("You are Dana here." in text for text in texts) == 1

    # /core/operations/general/one-at-a-time
    # /core/operations/change-display-name/taken
    def test_a_display_name_changed_while_the_user_is_added_elsewhere_keeps_names_distinct(
        self, client: Any, new_client: Callable[[], Any], slow_reads: None
    ) -> None:
        association = managed(client)
        add_member(client, association["slug"], "Carol", unique_email("Carol"))
        other = create_association(client, "Repair Café", unique_slug())
        bob, bob_email = new_client(), unique_email("Bob")
        sign_up(bob, "Bob", bob_email)
        add_member(client, other["slug"], "Bob", bob_email)

        at_the_same_time(
            lambda: change_display_name(bob, "Carol"),
            adding(client, association["slug"], "Bob", bob_email),
        )

        assert_distinct_names(association)
        assert_distinct_names(other)
        assert "Bob" in names_shown(client, association)
