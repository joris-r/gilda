import asyncio
import os
from collections.abc import Callable
from datetime import datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from tests.conftest import clock
from tests.core.conftest import (
    change_role,
    leaves,
    redirect_of,
    remove_member,
    shown_text,
    sign_in,
)
from tests.core.test_session_in_flight import hold
from tests.planning.conftest import (
    WEEKDAYS,
    Planning,
    add_absence,
    add_member,
    availability_lines,
    availability_section,
    day_of_week,
    day_shown,
    preferences_stored,
    set_my_preference,
    write_note,
)

THURSDAY = ("10:00", "13:00")


def preferences_held(user: dict[str, Any]) -> int:
    """Counts the stored preferences of a user, which no screen shows once they are gone."""
    return rows_held("preference", user)


def rows_held(table: str, user: dict[str, Any]) -> int:
    """Counts the rows of `table` (preference, absence or note) that a user holds, which no
    screen shows once they are gone."""

    async def run() -> int:
        engine = create_async_engine(os.environ["DATABASE_URL"])
        async with engine.begin() as connection:
            result = await connection.execute(
                text(f"SELECT count(*) FROM {table} WHERE user_id = :id"),
                {"id": user["id"]},
            )
            count: int = result.scalar_one()
        await engine.dispose()
        return count

    return asyncio.run(run())


def remove(planning: Planning, user: dict[str, Any]) -> None:
    slug = planning.association["slug"]
    assert "is removed." in shown_text(remove_member(planning.alice_client, slug, user["id"]))


def delete_account(client: Any) -> None:
    assert client.post("/delete-account").status_code == 200


def end_by_removal(planning: Planning) -> None:
    remove(planning, planning.bruno)


def end_by_account_deletion(planning: Planning) -> None:
    delete_account(planning.bruno_client)


ENDINGS = pytest.mark.parametrize(
    "end", [end_by_removal, end_by_account_deletion], ids=["removal", "account_deletion"]
)


def registration_on(planning: Planning, day: str) -> str:
    """What Alice's Schedule shows on `day`'s only occurrence."""
    return day_shown(planning.alice_client, planning.slug, day)


def rejoin(planning: Planning) -> None:
    """Adds Bruno back after his removal; he is the same user."""
    added = add_member(planning.alice_client, planning.slug, "Bruno", planning.bruno["email"])
    assert added["user_id"] == planning.bruno["id"]


# /planning/operations/remove-member/removed
# /planning/operations/delete-account/deleted
@ENDINGS
def test_upcoming_registrations_become_cancelled(
    client: Any, new_client: Callable[[], Any], end: Callable[[Planning], None]
) -> None:
    planning = Planning(client, new_client)
    planning.add_slot("thursday", *THURSDAY)
    planning.add_slot("saturday", *THURSDAY)
    confirmed_day = day_of_week("thursday")
    proposed_day = day_of_week("saturday", 3)
    planning.registered(planning.bruno_client, planning.bruno, confirmed_day, *THURSDAY)
    planning.registered(planning.alice_client, planning.bruno, proposed_day, *THURSDAY)

    end(planning)

    for day in (confirmed_day, proposed_day):
        assert registration_on(planning, day) == "[~~Bruno~~]"


# /planning/operations/remove-member/removed
# /planning/operations/delete-account/deleted
@ENDINGS
def test_a_registration_today_becomes_cancelled(
    client: Any, new_client: Callable[[], Any], end: Callable[[Planning], None]
) -> None:
    paris = ZoneInfo("Europe/Paris")
    today = clock.today("Europe/Paris")
    clock.move_to(datetime.combine(today, time(14), paris))
    planning = Planning(client, new_client)
    planning.add_slot(WEEKDAYS[today.weekday()], *THURSDAY)
    planning.registered(planning.bruno_client, planning.bruno, today.isoformat(), *THURSDAY)
    assert registration_on(planning, today.isoformat()) == "[Bruno]"

    end(planning)

    assert registration_on(planning, today.isoformat()) == "[~~Bruno~~]"


# /planning/operations/remove-member/removed
# /planning/operations/register/self
def test_the_freed_occurrence_can_be_registered_again(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning = Planning(client, new_client)
    planning.add_slot("thursday", *THURSDAY)
    day = day_of_week("thursday")
    planning.registered(planning.bruno_client, planning.bruno, day, *THURSDAY)

    remove(planning, planning.bruno)

    planning.registered(planning.chloe_client, planning.chloe, day, *THURSDAY)


# /planning/operations/remove-member/removed
# /planning/operations/delete-account/deleted
@ENDINGS
def test_past_registrations_stay_with_the_display_name(
    client: Any, new_client: Callable[[], Any], end: Callable[[Planning], None]
) -> None:
    planning = Planning(client, new_client)
    planning.add_slot("thursday", *THURSDAY)
    past_day = day_of_week("thursday")
    planning.registered(planning.bruno_client, planning.bruno, past_day, *THURSDAY)
    # Two weeks pass: the registration is now in the week before the current one.
    clock.shift(timedelta(weeks=2))

    end(planning)

    assert registration_on(planning, past_day) == "[Bruno]"


# /planning/operations/remove-member/removed
def test_registrations_of_other_members_and_associations_stay(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning = Planning(client, new_client)
    planning.add_slot("thursday", *THURSDAY)
    chloe_day = day_of_week("thursday")
    planning.registered(planning.chloe_client, planning.chloe, chloe_day, *THURSDAY)
    other = Planning(new_client(), new_client)
    other.add_slot("thursday", *THURSDAY)
    add_member(other.alice_client, other.slug, "Bruno", planning.bruno["email"])
    other.registered(other.alice_client, planning.bruno, chloe_day, *THURSDAY)

    remove(planning, planning.bruno)

    assert registration_on(planning, chloe_day) == "[Chloé]"
    assert registration_on(other, chloe_day) == "[Bruno-2 ?]"


def chosen(planning: Planning, as_client: Any, slot: dict[str, Any], value: str) -> None:
    """Chooses `value` for `slot` in the user's own My preferences."""
    text = shown_text(set_my_preference(as_client, planning.slug, slot["id"], value))
    assert "Something went wrong" not in text, text


# /planning/operations/remove-member/removed
def test_preferences_absences_and_note_are_deleted(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning = Planning(client, new_client)
    slot = planning.add_slot("thursday", *THURSDAY)
    bruno = planning.bruno_client
    chosen(planning, bruno, slot, "preferred")
    add_absence(bruno, planning, "2037-11-09", "2037-11-15")
    write_note(bruno, planning, "Pairs, please.")

    remove(planning, planning.bruno)

    manager = planning.alice_client
    assert preferences_stored(manager, planning.slug) == set()
    rejoin(planning)
    assert preferences_stored(manager, planning.slug) == set()
    assert availability_lines(bruno, planning.slug, "Absences") == []
    note = availability_section(bruno, planning.slug, "Note for the managers")
    assert note == "Note for the managers None"


# /planning/operations/delete-account/deleted
def test_account_deletion_deletes_preferences_absences_and_note(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning = Planning(client, new_client)
    slot = planning.add_slot("thursday", *THURSDAY)
    bruno = planning.bruno_client
    chosen(planning, bruno, slot, "preferred")
    add_absence(bruno, planning, "2037-11-09", "2037-11-15")
    write_note(bruno, planning, "Pairs, please.")
    assert preferences_held(planning.bruno) == 1

    delete_account(bruno)

    manager = planning.alice_client
    assert preferences_held(planning.bruno) == 0
    assert rows_held("absence", planning.bruno) == 0
    assert rows_held("note", planning.bruno) == 0
    assert preferences_stored(manager, planning.slug) == set()


# /planning/operations/remove-member/removed
def test_preferences_of_the_other_members_stay(client: Any, new_client: Callable[[], Any]) -> None:
    planning = Planning(client, new_client)
    slot = planning.add_slot("thursday", *THURSDAY)
    chosen(planning, planning.chloe_client, slot, "possible")

    remove(planning, planning.bruno)

    assert preferences_stored(planning.alice_client, planning.slug) == {
        ("Chloé", "Thu 10:00–13:00", "possible")  # noqa: RUF001
    }


def gives_all(planning: Planning, as_client: Any, user: dict[str, Any], day: str) -> None:
    """`user`, signed in on `as_client`, signs up for `day`, chooses a preference for its slot, and
    adds an absence and a note."""
    planning.registered(as_client, user, day, *THURSDAY)
    chosen(planning, as_client, planning.slots[0], "preferred")
    add_absence(as_client, planning, "2037-11-09", "2037-11-15")
    write_note(as_client, planning, "Pairs, please.")


def held_by(planning: Planning, user: dict[str, Any], day: str) -> tuple[str, list[int]]:
    """What the Schedule shows on `day`, and how many preferences, absences and notes `user`
    holds."""
    tables = ("preference", "absence", "note")
    return registration_on(planning, day), [rows_held(table, user) for table in tables]


# /planning/operations/remove-member/left
# /core/operations/remove-member/left
def test_a_manager_who_removes_themself_loses_what_they_hold_from_today_on(
    client: Any, new_client: Callable[[], Any]
) -> None:
    paris = ZoneInfo("Europe/Paris")
    clock.move_to(datetime.combine(clock.today("Europe/Paris"), time(12), paris))
    planning = Planning(client, new_client)
    planning.add_slot("thursday", *THURSDAY)
    change_role(planning.alice_client, planning.slug, planning.bruno["id"], "manager")
    past, upcoming, others = (day_of_week("thursday", weeks) for weeks in (1, 3, 4))
    planning.registered(planning.bruno_client, planning.bruno, past, *THURSDAY)
    gives_all(planning, planning.bruno_client, planning.bruno, upcoming)
    gives_all(planning, planning.chloe_client, planning.chloe, others)
    clock.shift(timedelta(weeks=2))

    response = remove_member(planning.bruno_client, planning.slug, planning.bruno["id"])

    assert redirect_of(response) == "/"
    assert held_by(planning, planning.bruno, upcoming) == ("[~~Bruno~~]", [0, 0, 0])
    assert registration_on(planning, past) == "[Bruno]"
    assert held_by(planning, planning.chloe, others) == ("[Chloé]", [1, 1, 1])


# /planning/operations/remove-member/manager
def test_a_volunteer_removing_a_member_leaves_what_that_member_holds(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning = Planning(client, new_client)
    planning.add_slot("thursday", *THURSDAY)
    day = day_of_week("thursday")
    gives_all(planning, planning.bruno_client, planning.bruno, day)

    remove_member(planning.chloe_client, planning.slug, planning.bruno["id"])

    assert held_by(planning, planning.bruno, day) == ("[Bruno]", [1, 1, 1])


# /planning/operations/remove-member/last-manager
def test_removing_the_last_manager_leaves_what_they_hold(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning = Planning(client, new_client)
    planning.add_slot("thursday", *THURSDAY)
    day = day_of_week("thursday")
    gives_all(planning, planning.alice_client, planning.alice, day)

    remove_member(planning.alice_client, planning.slug, planning.alice["id"])

    assert held_by(planning, planning.alice, day) == ("[Alice]", [1, 1, 1])


# /planning/operations/remove-member/not-member
def test_removing_a_user_who_is_not_a_member_leaves_what_they_hold_elsewhere(
    client: Any, new_client: Callable[[], Any]
) -> None:
    """Bruno, a member of the first association, is not one of the second."""
    planning = Planning(client, new_client)
    planning.add_slot("thursday", *THURSDAY)
    day = day_of_week("thursday")
    gives_all(planning, planning.bruno_client, planning.bruno, day)
    other = Planning(new_client(), new_client)

    remove_member(other.alice_client, other.slug, planning.bruno["id"])

    assert held_by(planning, planning.bruno, day) == ("[Bruno]", [1, 1, 1])


# /planning/operations/delete-account/signed-out
def test_deleting_an_account_already_deleted_meanwhile_leaves_the_registrations_as_they_are(
    client: Any, new_client: Callable[[], Any], server: Any
) -> None:
    """Bruno confirms "Delete my account" on two browsers; the second is answered once the first
    has deleted the account and Chloé has taken the slot it freed."""
    planning = Planning(client, new_client)
    planning.add_slot("thursday", *THURSDAY)
    freed, kept = day_of_week("thursday"), day_of_week("thursday", 2)
    for day in (freed, kept):
        planning.registered(planning.bruno_client, planning.bruno, day, *THURSDAY)
    second = new_client()
    assert leaves(sign_in(second, planning.bruno["email"]))
    finish = hold(server, second, "/delete-account", {})
    delete_account(planning.bruno_client)
    planning.registered(planning.chloe_client, planning.chloe, freed, *THURSDAY)

    finish()

    assert registration_on(planning, freed) == "[Chloé]"
    assert registration_on(planning, kept) == "[~~Bruno~~]"
