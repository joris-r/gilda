from collections.abc import Callable
from datetime import timedelta
from typing import Any

from tests.conftest import clock
from tests.core.conftest import my_associations_listed, remove_member
from tests.page import dialogs_named
from tests.planning.conftest import (
    Planning,
    add_member,
    day_of_week,
    day_shown,
    names_offered,
    open_menu,
    patched,
    preferences_grid,
    set_member_preference,
    sign_up,
    unique_email,
)

THURSDAY = ("10:00", "13:00")


def two_brunos(client: Any, new_client: Callable[[], Any]) -> tuple[Planning, dict[str, Any], Any]:
    """Alice, Bruno, Chloé, and a second user named Bruno, on his own client, added after the
    first: the members are Bruno and Bruno-2. The planning has a Thursday slot."""
    planning = Planning(client, new_client)
    planning.add_slot("thursday", *THURSDAY)
    bruno_client = new_client()
    email = unique_email("Bruno")
    user = sign_up(bruno_client, "Bruno", email)
    add_member(client, planning.slug, "Bruno", email)
    return planning, user, bruno_client


def renamed_zed(client: Any, new_client: Callable[[], Any], planning: Planning) -> dict[str, Any]:
    """Zed, a user, added by Alice as Aaron: his member name sorts before his display name's."""
    email = unique_email("Zed")
    user = sign_up(new_client(), "Zed", email)
    add_member(client, planning.slug, "Aaron", email)
    return user


def texts_offered(as_client: Any, slug: str, day: str) -> list[str]:
    return [text for text, _ in names_offered(as_client, slug, day)]


# /planning/ui/component-weeks/occurrence
# /planning/model/registration/registration-name
def test_an_occurrence_shows_the_member_name_of_its_registration(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning, bruno2, _ = two_brunos(client, new_client)
    first, second = day_of_week("thursday"), day_of_week("thursday", 2)
    planning.registered(client, planning.bruno, first, *THURSDAY)
    planning.registered(client, bruno2, second, *THURSDAY)

    assert day_shown(client, planning.slug, first) == "[Bruno ?]"
    assert day_shown(client, planning.slug, second) == "[Bruno-2 ?]"


# /planning/ui/component-weeks/occurrence
# /planning/model/registration/registration-name
def test_a_cancelled_registration_shows_the_member_name_struck(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning, bruno2, bruno_client = two_brunos(client, new_client)
    day = day_of_week("thursday")
    registration = planning.registered(bruno_client, bruno2, day, *THURSDAY)

    planning.cancel(bruno_client, registration)

    assert day_shown(client, planning.slug, day) == "[~~Bruno-2~~]"


# /planning/model/registration/registration-name
# /planning/ui/component-weeks/occurrence
# /planning/operations/remove-member/removed
def test_a_former_members_registration_shows_their_display_name(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning, bruno2, bruno_client = two_brunos(client, new_client)
    day = day_of_week("thursday")
    planning.registered(bruno_client, bruno2, day, *THURSDAY)
    assert day_shown(client, planning.slug, day) == "[Bruno-2]"

    assert remove_member(client, planning.slug, bruno2["id"]).status_code == 200

    assert day_shown(client, planning.slug, day) == "[~~Bruno~~]"
    assert day_shown(planning.chloe_client, planning.slug, day) == "[~~Bruno~~]"


# /planning/operations/remove-member/removed
# /planning/model/registration/registration-name
def test_the_other_registrations_of_a_removed_member_stay_with_their_display_name(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning, bruno2, bruno_client = two_brunos(client, new_client)
    past = day_of_week("thursday")
    planning.registered(bruno_client, bruno2, past, *THURSDAY)
    clock.shift(timedelta(weeks=2))

    assert remove_member(client, planning.slug, bruno2["id"]).status_code == 200

    assert day_shown(client, planning.slug, past) == "[Bruno]"


# /planning/ui/dialog-occurrence-menu/names
def test_a_free_occurrence_offers_the_member_names(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning, _, _ = two_brunos(client, new_client)

    offered = texts_offered(client, planning.slug, day_of_week("thursday", 2))

    assert offered == ["Alice", "Bruno", "Bruno-2", "Chloé"]


# /planning/ui/dialog-occurrence-menu/order
# /planning/ui/dialog-occurrence-menu/name
def test_equal_members_are_ordered_by_member_name(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning, _, _ = two_brunos(client, new_client)
    renamed_zed(client, new_client, planning)
    planning.set_period(day_of_week("monday", 1), day_of_week("sunday", 3))
    planning.registered(client, planning.chloe, day_of_week("thursday", 1), *THURSDAY)

    offered = texts_offered(client, planning.slug, day_of_week("thursday", 2))

    assert offered == [
        "Aaron (0)",
        "Alice (0)",
        "Bruno (0)",
        "Bruno-2 (0)",
        "Chloé (1)",
    ]


# /planning/ui/dialog-occurrence-menu/names
def test_a_taken_occurrence_offers_the_member_names_but_the_registered_one(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning, bruno2, _ = two_brunos(client, new_client)
    day = day_of_week("thursday")
    planning.registered(client, bruno2, day, *THURSDAY)

    offered = texts_offered(client, planning.slug, day)

    assert offered == ["Alice", "Bruno", "Chloé"]


# /planning/ui/dialog-replace-the-registration/question
def test_the_move_question_names_the_members_by_member_name(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning, bruno2, _ = two_brunos(client, new_client)
    day = day_of_week("thursday")
    planning.registered(client, bruno2, day, *THURSDAY)

    menu = patched(open_menu(client, planning.slug, day, *THURSDAY))

    assert dialogs_named(menu, "Give this slot to Bruno instead of Bruno-2?")


# /planning/ui/component-members-preferences/grid
def test_preference_rows_are_labelled_with_the_member_name_in_the_members_order(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning, _, _ = two_brunos(client, new_client)
    renamed_zed(client, new_client, planning)
    slot = planning.slots[0]
    set_member_preference(client, planning.slug, slot["id"], planning.bruno["id"], "preferred")

    columns, rows = preferences_grid(client, planning.slug)

    assert [name for name, _ in rows] == ["Alice", "Aaron", "Bruno", "Bruno-2", "Chloé"]
    assert dict(rows)["Bruno"] == ["Preferred"]
    assert dict(rows)["Bruno-2"] == ["—"]
    assert len(columns) == 1


# /home/ui/page-my-associations/registration
# /planning/model/registration/registration-name
def test_my_associations_shows_the_member_name_of_each_registration(
    client: Any, new_client: Callable[[], Any]
) -> None:
    planning, bruno2, bruno_client = two_brunos(client, new_client)
    planning.registered(bruno_client, bruno2, day_of_week("thursday"), *THURSDAY)
    planning.registered(
        planning.bruno_client, planning.bruno, day_of_week("thursday", 2), *THURSDAY
    )

    [second] = [
        a for a in my_associations_listed(bruno_client) if a.name == planning.association["name"]
    ]
    [first] = [
        a
        for a in my_associations_listed(planning.bruno_client)
        if a.name == planning.association["name"]
    ]

    assert len(second.lines) == len(first.lines) == 1
    assert second.lines[0].endswith(" Bruno-2 ›")  # noqa: RUF001
    assert first.lines[0].endswith(" Bruno ›")  # noqa: RUF001
