import html
import re
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import pytest

from tests.conftest import clock
from tests.page import (
    button_after_every,
    buttons_named,
    dialog_named,
    dialog_opened_by,
    header_links,
    header_path,
    header_tabs,
    links_named,
    parse,
)
from tests.planning.conftest import (
    GENERIC,
    Planning,
    add_closure_on_screen,
    create_share_link,
    day_in,
    day_of_week,
    headings_of,
    leaves,
    own_in,
    own_shown,
    part,
    patched,
    revoke_share_link,
    schedule_entries,
    schedule_shown,
    section_of,
    set_period,
    share_link_shown,
    shared_page,
    shared_token,
    shared_weeks,
    shared_weeks_again,
    shown_text,
    sign_up,
    slots_page,
    slots_section,
    text_of,
    unique_email,
)

NAME = "Jardin partagé des Lilas"
INVALID = "This link is no longer valid."
REPLACE = "Replace the share link? The current link no longer shows the Schedule."
REVOKE = "Revoke the share link? It no longer shows the Schedule."


def other_user(new_client: Callable[[], Any]) -> Any:
    """Zoé, signed in on her own client, who is not a member."""
    other = new_client()
    sign_up(other, "Zoé", unique_email("Zoe"))
    return other


def share_section(as_client: Any, slug: str) -> str:
    """The text of the Share link section of Slots, its title included."""
    return slots_section(as_client, slug, "Share link")


def shared(as_client: Any, token: str) -> str:
    """The page that the share link of `token` opens, which answers 200."""
    response = shared_page(as_client, token)
    assert response.status_code == 200
    return str(response.text)


def shows_the_schedule(token: str, as_client: Any) -> bool:
    """Whether the share link of `token` shows a Schedule, rather than "no longer valid"."""
    page = shared(as_client, token)
    if INVALID in text_of(part(page, "main")):
        assert "Week" not in text_of(part(page, "main")), page
        return False
    assert "More weeks" in text_of(part(page, "main")), page
    return True


# Slots: Share link


class TestShareLink:
    # /planning/ui/page-slots/share
    # /planning/ui/page-slots/link
    # /planning/ui/page-slots/create
    def test_without_a_link_shows_none_and_create_a_share_link(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        section = share_section(client, planning.slug)

        assert "None" in section
        assert "Create a share link" in section
        assert "/shared/" not in section
        assert share_link_shown(client, planning.slug) is None

    # /planning/ui/page-slots/link
    # /planning/ui/page-slots/copy
    # /planning/ui/page-slots/revoke
    # /planning/operations/show-slots/link
    def test_shows_the_link_with_copy_and_its_delete_icon(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        section = section_of(slots_page(client, planning.slug), "Share link")

        assert re.search(rf"https?://\S+/shared/{re.escape(token)}", text_of(section))
        assert "None" not in text_of(section)
        assert buttons_named(section, "Copy")
        assert buttons_named(section, "Revoke the share link")

    # /planning/ui/page-slots/link
    # /planning/ui/page-shared-schedule/show/schedule
    def test_the_link_shown_opens_the_shared_schedule(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        token = shared_token(planning)

        assert shows_the_schedule(token, new_client())

    # /planning/model/planning/link-token
    def test_the_links_of_two_associations_differ(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        other = Planning(new_client(), new_client)

        assert shared_token(planning) != shared_token(other)

    # /planning/ui/dialog-replace-the-share-link/question
    # /planning/ui/dialog-replace-the-share-link/confirm
    def test_with_a_link_create_asks_to_replace_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        shared_token(planning)

        dialog = dialog_named(slots_page(client, planning.slug), REPLACE)

        assert buttons_named(dialog.html, "Replace")

    # /planning/ui/page-slots/revoke
    # /planning/ui/page-slots/revoke-click
    # /planning/ui/page-slots/revoke-dialog
    # /planning/ui/dialog-revoke-the-share-link/question
    # /planning/ui/dialog-revoke-the-share-link/confirm
    def test_its_delete_icon_asks_to_revoke_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        shared_token(planning)

        page = slots_page(client, planning.slug)

        [icon] = buttons_named(part(page, "main"), "Revoke the share link")
        dialog = dialog_opened_by(page, icon)
        assert dialog_named(page, REVOKE).get("id") == dialog.get("id")
        assert buttons_named(dialog.html, "Revoke")

    # /planning/ui/page-slots/share
    # /planning/ui/page-slots/link
    # /planning/ui/page-slots/create
    # /core/ui/component-header/language-change
    def test_in_french_it_is_lien_de_partage(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        client.cookies.set("language", "fr")

        section = slots_section(client, planning.slug, "Lien de partage")

        assert "Aucun" in section
        assert "Créer un lien de partage" in section

    # /planning/ui/page-slots/share
    def test_comes_after_slots_and_before_members_preferences(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        main = parse(part(slots_page(client, planning.slug), "main"))
        headings = [heading.text for heading in main.elements("h2")]

        assert headings.index("Weekly slots") < headings.index("Share link")
        assert headings.index("Share link") < headings.index("Members' preferences")

    # /planning/ui/page-slots/share
    # /planning/operations/show-slots/link
    def test_a_volunteer_does_not_see_it(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        page = slots_page(planning.bruno_client, planning.slug)

        assert "Weekly slots" in text_of(part(page, "main"))
        assert "Share link" not in text_of(page, hidden=True)
        assert "Create a share link" not in text_of(page, hidden=True)
        # Raw: the token leaks nowhere, in an attribute either.
        assert token not in html.unescape(page)
        assert REVOKE not in text_of(page, hidden=True)


class TestCreatingAShareLink:
    # /planning/ui/page-slots/create-click
    # /planning/ui/page-slots/create-click/created
    # /planning/ui/page-slots/show
    # /planning/ui/page-slots/show/shown
    # /planning/operations/create-share-link/created
    def test_creates_it_and_the_screen_shows_it_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        text = shown_text(create_share_link(client, planning.slug))

        assert GENERIC not in text
        token = share_link_shown(client, planning.slug)
        assert token
        assert f"/shared/{token}" in text
        assert shows_the_schedule(token, new_client())

    # /planning/operations/create-share-link/created
    # /planning/ui/page-shared-schedule/invalid
    # /planning/model/planning/link-single
    def test_replaces_the_previous_link(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        previous = shared_token(planning)

        text = shown_text(create_share_link(client, planning.slug))

        token = share_link_shown(client, planning.slug)
        assert token and token != previous
        assert f"/shared/{token}" in text
        assert f"/shared/{previous}" not in text
        assert shows_the_schedule(token, new_client())
        assert not shows_the_schedule(previous, new_client())

    # /planning/operations/create-share-link/manager
    def test_a_volunteer_creates_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        response = create_share_link(planning.bruno_client, planning.slug)

        # Raw: no share link leaks, in an attribute either.
        assert "/shared/" not in response.text
        assert share_link_shown(client, planning.slug) is None
        assert "None" in share_section(client, planning.slug)

    # /planning/operations/create-share-link/manager
    def test_a_volunteer_replaces_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        create_share_link(planning.bruno_client, planning.slug)

        assert share_link_shown(client, planning.slug) == token
        assert shows_the_schedule(token, new_client())

    # /planning/operations/create-share-link/manager
    def test_a_non_member_creates_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)

        response = create_share_link(other_user(new_client), planning.slug)

        # Raw: no share link leaks, in an attribute either.
        assert "/shared/" not in response.text
        assert share_link_shown(client, planning.slug) is None
        assert "None" in share_section(client, planning.slug)

    # /planning/operations/create-share-link/signed-out
    # /common/ui/general/signed-out
    def test_signed_out_leads_to_sign_in_and_creates_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)

        response = create_share_link(new_client(), planning.slug)

        assert leaves(response)
        assert share_link_shown(client, planning.slug) is None


class TestRevokingTheShareLink:
    # /planning/ui/dialog-revoke-the-share-link/confirm-click
    # /planning/ui/dialog-revoke-the-share-link/confirm-click/revoked
    # /planning/ui/page-slots/show/shown
    # /planning/ui/page-slots/link
    # /planning/operations/revoke-share-link/revoked
    # /planning/ui/page-shared-schedule/invalid
    def test_revokes_it_and_the_screen_shows_none_at_once(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        text = shown_text(revoke_share_link(client, planning.slug))

        assert GENERIC not in text
        assert "None" in text
        assert token not in text
        assert share_link_shown(client, planning.slug) is None
        assert not shows_the_schedule(token, new_client())

    # /planning/operations/create-share-link/created
    def test_a_link_created_after_revoking_works(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        shared_token(planning)
        shown_text(revoke_share_link(client, planning.slug))

        token = shared_token(planning)

        assert shows_the_schedule(token, new_client())

    # /planning/operations/revoke-share-link/manager
    def test_a_volunteer_revokes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        revoke_share_link(planning.bruno_client, planning.slug)

        assert share_link_shown(client, planning.slug) == token
        assert shows_the_schedule(token, new_client())

    # /planning/operations/revoke-share-link/manager
    def test_a_non_member_revokes_nothing(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        revoke_share_link(other_user(new_client), planning.slug)

        assert shows_the_schedule(token, new_client())

    # /planning/operations/revoke-share-link/signed-out
    # /common/ui/general/signed-out
    def test_signed_out_leads_to_sign_in_and_revokes_nothing(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        response = revoke_share_link(new_client(), planning.slug)

        assert leaves(response)
        assert shows_the_schedule(token, new_client())


# Shared schedule


def filled(planning: Planning) -> None:
    """Thursday and Saturday slots, Bruno confirmed and Chloé proposed next week, a cancelled
    registration and a closure the week after, and a planning period."""
    planning.add_slot("thursday", "10:00", "13:00")
    planning.add_slot("saturday", "10:00", "13:00")
    planning.registered(
        planning.bruno_client, planning.bruno, day_of_week("thursday"), "10:00", "13:00"
    )
    planning.registered(
        planning.alice_client, planning.chloe, day_of_week("saturday"), "10:00", "13:00"
    )
    later = planning.registered(
        planning.chloe_client, planning.chloe, day_of_week("thursday", 2), "10:00", "13:00"
    )
    planning.cancel(planning.chloe_client, later)
    saturday = day_of_week("saturday", 2)
    text = shown_text(
        add_closure_on_screen(planning.alice_client, planning.slug, saturday, saturday)
    )
    assert GENERIC not in text, text
    monday, sunday = day_of_week("monday"), day_of_week("sunday")
    period = shown_text(set_period(planning.alice_client, planning.slug, monday, sunday))
    assert GENERIC not in period, period


def shared_entries(as_client: Any, token: str) -> Any:
    return schedule_entries(part(shared(as_client, token), "main"))


class TestSharedSchedule:
    # /planning/ui/page-shared-schedule/show
    # /planning/ui/page-shared-schedule/show/schedule
    # /planning/ui/page-shared-schedule/weeks
    # /planning/ui/page-shared-schedule/status
    # /planning/operations/get-shared-schedule/schedule
    # /planning/ui/page-shared-schedule/content
    def test_signed_out_shows_the_schedule_as_a_member_sees_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        filled(planning)
        token = shared_token(planning)

        entries = shared_entries(new_client(), token)

        assert entries == schedule_shown(planning.bruno_client, planning.slug)
        assert day_in(entries, day_of_week("thursday")) == "[Bruno]"
        assert day_in(entries, day_of_week("saturday")) == "[Chloé ?]"
        assert day_in(entries, day_of_week("thursday", 2)) == "[~~Chloé~~]"
        assert day_in(entries, day_of_week("saturday", 2)) == "Closed"

    # /planning/ui/page-shared-schedule/show/schedule
    # /planning/operations/get-shared-schedule/schedule
    def test_works_signed_in_as_a_non_member(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        filled(planning)
        token = shared_token(planning)

        entries = shared_entries(other_user(new_client), token)

        assert entries == schedule_shown(planning.bruno_client, planning.slug)

    # /planning/ui/page-shared-schedule/show/schedule
    # /planning/operations/get-shared-schedule/schedule
    def test_works_signed_in_as_a_member(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        filled(planning)
        token = shared_token(planning)

        entries = shared_entries(planning.bruno_client, token)

        assert entries == schedule_shown(planning.bruno_client, planning.slug)

    # /planning/ui/component-weeks/own
    def test_no_occurrence_stands_out_as_the_users(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        filled(planning)
        thursday = day_of_week("thursday")
        token = shared_token(planning)
        weeks = (day_of_week("monday", -1), day_of_week("sunday", 4))

        page = part(shared(planning.bruno_client, token), "main")
        response = shared_weeks(planning.bruno_client, token, *weeks)
        again = shared_weeks_again(planning.bruno_client, token, *weeks)

        assert own_shown(planning.bruno_client, planning.slug, thursday) == ["Bruno"]
        assert day_in(schedule_entries(page), thursday) == "[Bruno]"
        assert own_in(page, thursday) == []
        assert day_in(schedule_entries(patched(response)), thursday) == "[Bruno]"
        assert own_in(patched(response), thursday) == []
        assert again.status_code == 200
        assert day_in(schedule_entries(again.text), thursday) == "[Bruno]"
        assert own_in(again.text, thursday) == []

    # /planning/operations/get-shared-schedule/schedule
    # /planning/ui/component-weeks/empty
    def test_shows_only_its_association(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        other = Planning(new_client(), new_client)
        other.add_slot("thursday", "10:00", "13:00")
        token = shared_token(planning)

        main = text_of(part(shared(new_client(), token), "main"))

        assert "No openings in these weeks." in main

    # /planning/ui/page-shared-schedule/weeks
    # /core/ui/component-header/shared
    def test_without_the_links_to_the_other_screens_and_with_no_menu(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        filled(planning)
        token = shared_token(planning)

        for as_client in (new_client(), client):
            page = shared(as_client, token)
            # Raw: no URL of the association leaks, in an attribute either.
            assert f"/association/{planning.slug}" not in html.unescape(page)
            main = text_of(part(page, "main"))
            for screen in ("My availability", "Slots", "Association", "Sign up"):
                assert screen not in main

    # /planning/ui/page-shared-schedule/weeks
    # /planning/ui/component-weeks/more
    def test_more_weeks_is_at_the_end(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        token = shared_token(planning)

        main = part(shared(new_client(), token), "main")

        assert parse(main).first("section")
        assert button_after_every(main, "More weeks", "section")

    # /planning/ui/page-shared-schedule/show/schedule
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        token = shared_token(planning)
        visitor = new_client()
        visitor.cookies.set("language", "fr")

        page = shared(visitor, token)

        headings = headings_of(schedule_entries(page))
        assert headings and all(h.startswith("Semaine ") for h in headings)
        assert buttons_named(page, "Plus de semaines")


class TestSharedScheduleHeader:
    # /core/ui/component-header/shared
    def test_signed_in_or_not_it_shows_the_name_alone_without_tabs(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        for as_client in (new_client(), client):
            page = shared(as_client, token)
            assert header_tabs(page) == []
            assert header_path(page) == [NAME]

    # /core/ui/component-header/shared
    def test_shows_the_association_name_leading_nowhere_and_the_language_selector(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        header = part(shared(new_client(), token), "header")

        assert NAME in text_of(header)
        assert links_named(header, NAME) == []
        assert "English" in text_of(header)
        assert "Français" in text_of(header)

    # /core/ui/component-header/shared
    # /core/ui/component-header/show/signed-out
    # /core/operations/show-account/signed-out
    def test_signed_in_it_shows_the_same_without_the_users_menu(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        page = shared(client, token)
        header = part(page, "header")

        assert NAME in text_of(header)
        assert links_named(header, NAME) == []
        assert "English" in text_of(header)
        assert "Alice" not in text_of(header)
        assert "Sign out" not in text_of(page, hidden=True)
        assert "Delete my account" not in text_of(page, hidden=True)


class TestSharedScheduleHeaderName:
    # /core/ui/component-header/brand
    # /core/ui/component-header/shared
    # /planning/ui/page-shared-schedule/header
    def test_a_valid_link_shows_the_association_name_not_gilda(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        for as_client in (new_client(), client):
            page = shared(as_client, token)
            assert header_path(page) == [NAME]
            assert "Gilda" not in text_of(part(page, "header"))

    # /core/ui/component-header/brand
    # /planning/ui/page-shared-schedule/invalid
    # /planning/ui/page-shared-schedule/header
    def test_an_invalid_link_shows_gilda_signed_in_or_not(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        sign_up(client, "Alice")

        for as_client in (new_client(), client):
            page = shared(as_client, "unknown-token")
            assert INVALID in text_of(part(page, "main"))
            assert ("Gilda", "/") in header_links(page)


class TestSharedScheduleNoLongerValid:
    # /planning/ui/page-shared-schedule/invalid
    # /planning/ui/page-shared-schedule/show/unknown
    # /planning/ui/page-shared-schedule/status
    # /planning/operations/get-shared-schedule/unknown
    # /planning/ui/page-shared-schedule/content
    @pytest.mark.parametrize("token", ["unknown-token", "Hq3v"])
    def test_an_unknown_link_says_so(self, client: Any, token: str) -> None:
        page = shared(client, token)

        assert INVALID in text_of(part(page, "main"))
        assert "Page not found" not in text_of(page)
        assert "Week" not in text_of(page, hidden=True)

    # /planning/ui/page-shared-schedule/invalid
    # /planning/operations/create-share-link/created
    def test_a_replaced_link_says_so(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        previous = shared_token(planning)
        shared_token(planning)

        assert not shows_the_schedule(previous, new_client())

    # /planning/ui/page-shared-schedule/invalid
    # /planning/ui/page-shared-schedule/status
    # /planning/operations/revoke-share-link/revoked
    def test_a_revoked_link_says_so(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        token = shared_token(planning)
        shown_text(revoke_share_link(client, planning.slug))

        page = shared(new_client(), token)

        assert INVALID in text_of(page)
        # Raw: the association's name leaks nowhere, in an attribute either.
        assert NAME not in html.unescape(page)

    # /planning/ui/page-shared-schedule/invalid
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any) -> None:
        client.cookies.set("language", "fr")

        assert "Ce lien n'est plus valide." in text_of(shared(client, "unknown-token"))


class TestSharedMoreWeeks:
    # /planning/ui/page-shared-schedule/more-weeks
    # /planning/ui/page-shared-schedule/more-weeks/schedule
    # /planning/model/schedule/more-dates
    def test_adds_the_four_weeks_that_follow(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        late = day_of_week("thursday", 7)
        planning.registered(planning.bruno_client, planning.bruno, late, "10:00", "13:00")
        token = shared_token(planning)

        response = shared_weeks(
            new_client(), token, day_of_week("monday", -1), day_of_week("sunday", 4)
        )

        entries = schedule_entries(patched(response))
        assert len(headings_of(entries)) == 10
        assert day_in(entries, late) == "[Bruno]"
        assert len(buttons_named(patched(response), "More weeks")) == 1

    # /planning/ui/page-shared-schedule/more-weeks
    # /planning/ui/page-shared-schedule/more-weeks/schedule
    # /planning/model/schedule/more-dates
    # /planning/ui/component-weeks/more
    def test_adds_fewer_to_reach_24_weeks(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        token = shared_token(planning)

        response = shared_weeks(
            new_client(), token, day_of_week("monday", -1), day_of_week("sunday", 19)
        )

        assert len(headings_of(schedule_entries(patched(response)))) == 24
        assert not buttons_named(patched(response), "More weeks", hidden=True)

    # /planning/operations/get-shared-schedule/long
    def test_shown_weeks_holding_more_than_168_dates_are_refused(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        token = shared_token(planning)

        text = shown_text(
            shared_weeks(new_client(), token, day_of_week("monday", -1), day_of_week("sunday", 23))
        )

        assert GENERIC in text
        assert "Week" not in text

    # /planning/ui/page-shared-schedule/weeks
    def test_the_weeks_added_open_no_menu(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        token = shared_token(planning)

        response = shared_weeks(
            new_client(), token, day_of_week("monday", -1), day_of_week("sunday", 4)
        )

        assert headings_of(schedule_entries(patched(response)))
        # Raw: no URL of the association leaks into the weeks, in an attribute either.
        assert f"/association/{planning.slug}" not in html.unescape(patched(response))

    # /planning/ui/page-shared-schedule/more-weeks/schedule
    # /core/ui/component-header/language-change
    def test_follows_the_language(self, client: Any, new_client: Callable[[], Any]) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        token = shared_token(planning)
        visitor = new_client()
        visitor.cookies.set("language", "fr")

        response = shared_weeks(visitor, token, day_of_week("monday", -1), day_of_week("sunday", 4))
        text = shown_text(response)

        headings = headings_of(schedule_entries(patched(response)))
        assert headings and all(h.startswith("Semaine ") for h in headings)
        assert "Plus de semaines" in text

    # /common/api-server/general/malformed
    @pytest.mark.parametrize(
        "body",
        [
            {"to": "2026-12-13"},
            {"from": "2026-11-02"},
            {"from": "2026-11-02", "to": "13/12/2026"},
            {"from": "2026-12-13", "to": "2026-11-02"},
        ],
    )
    def test_a_missing_or_invalid_range_shows_the_generic_error(
        self, client: Any, new_client: Callable[[], Any], body: dict[str, Any]
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        text = shown_text(new_client().post(f"/shared/{token}/weeks", json=body))

        assert GENERIC in text
        assert "Week" not in text

    # /planning/operations/get-shared-schedule/unknown
    # /planning/operations/revoke-share-link/revoked
    # /planning/ui/page-shared-schedule/more-weeks/unknown
    def test_a_revoked_link_shows_none_of_the_weeks(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.registered(
            planning.bruno_client, planning.bruno, day_of_week("thursday"), "10:00", "13:00"
        )
        token = shared_token(planning)
        shown_text(revoke_share_link(client, planning.slug))

        response = shared_weeks(new_client(), token, day_of_week("monday"), day_of_week("sunday"))

        assert INVALID in shown_text(response)
        # Raw: no part of the schedule leaks, in an attribute either.
        assert "Bruno" not in response.text
        assert "Week" not in response.text

    # /planning/ui/page-shared-schedule/more-weeks/unknown
    # /planning/ui/page-shared-schedule/invalid
    @pytest.mark.parametrize("how", ["revoked", "replaced", "unknown"])
    def test_more_weeks_on_a_link_that_is_gone_shows_that_it_is_no_longer_valid(
        self, client: Any, new_client: Callable[[], Any], how: str
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        token = shared_token(planning)
        if how == "revoked":
            shown_text(revoke_share_link(client, planning.slug))
        elif how == "replaced":
            shared_token(planning)
        else:
            token = "unknown-token"

        response = shared_weeks(
            new_client(), token, day_of_week("monday", -1), day_of_week("sunday", 4)
        )
        text = shown_text(response)

        assert INVALID in text
        assert GENERIC not in text
        assert not headings_of(schedule_entries(patched(response)))

    # /planning/ui/page-shared-schedule/more-weeks/unknown
    # /core/ui/component-header/language-change
    def test_the_message_of_a_gone_link_follows_the_language(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)
        shown_text(revoke_share_link(client, planning.slug))
        visitor = new_client()
        visitor.cookies.set("language", "fr")

        text = shown_text(
            shared_weeks(visitor, token, day_of_week("monday", -1), day_of_week("sunday", 4))
        )

        assert "Ce lien n'est plus valide." in text


class TestSharedWeeksAgain:
    """The weeks shown again once today changes, on a Shared schedule that stays open."""

    NOW = datetime(2026, 11, 8, 23, 30, tzinfo=UTC)
    FIRST, LAST = "2026-11-02", "2026-12-13"

    # /planning/ui/page-shared-schedule/new-day
    # /planning/operations/get-shared-schedule/schedule
    # /planning/ui/page-shared-schedule/new-day/schedule
    def test_shows_the_same_weeks_as_they_now_are(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        token = shared_token(planning)
        clock.move_to(self.NOW)
        planning.registered(planning.chloe_client, planning.chloe, "2026-11-12", "10:00", "13:00")

        response = shared_weeks_again(new_client(), token, self.FIRST, self.LAST)

        assert response.status_code == 200
        entries = schedule_entries(response.text)
        assert len(headings_of(entries)) == 6
        assert day_in(entries, "2026-11-12") == "[Chloé]"
        assert "Today · Monday 9 November 2026" in entries
        # Raw: no URL of the association leaks, in an attribute either.
        assert f"/association/{planning.slug}" not in response.text

    # /planning/ui/page-shared-schedule/new-day
    # /planning/ui/page-schedule/new-day
    def test_keeps_the_weeks_added_and_follows_the_new_today(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        token = shared_token(planning)

        clock.move_to(datetime(2026, 11, 12, 23, 30, tzinfo=UTC))
        response = shared_weeks_again(new_client(), token, self.FIRST, "2027-01-10")

        entries = schedule_entries(response.text)
        assert len(headings_of(entries)) == 10
        assert "Today · Friday 13 November 2026" in entries
        buttons = parse(response.text).elements("button", hidden=True)
        assert [button.text for button in buttons] == ["More weeks"]

    # /planning/ui/page-shared-schedule/new-day
    # /planning/ui/page-shared-schedule/new-day/unknown
    @pytest.mark.parametrize("how", ["revoked", "replaced", "unknown"])
    def test_a_link_that_is_gone_is_refused_as_unknown(
        self, client: Any, new_client: Callable[[], Any], how: str
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)
        if how == "revoked":
            shown_text(revoke_share_link(client, planning.slug))
        elif how == "replaced":
            shared_token(planning)
        else:
            token = "unknown-token"

        response = shared_weeks_again(new_client(), token, self.FIRST, self.LAST)

        assert response.status_code == 404
        # Raw: no part of the schedule leaks, in an attribute either.
        assert "Week" not in response.text

    # /common/api-server/general/malformed
    # /planning/ui/page-shared-schedule/new-day
    # /planning/model/date-range/order
    def test_reversed_dates_fail_without_saying_it_is_gone(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        response = shared_weeks_again(new_client(), token, self.LAST, self.FIRST)

        assert response.status_code >= 400
        assert response.status_code != 404
        # Raw: no part of the schedule leaks, in an attribute either.
        assert "Week" not in response.text

    # /planning/ui/page-shared-schedule/new-day
    # /planning/operations/get-shared-schedule/long
    def test_more_than_168_dates_fail_without_saying_it_is_gone(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        token = shared_token(planning)

        response = shared_weeks_again(new_client(), token, self.FIRST, "2027-04-19")

        assert response.status_code >= 400
        assert response.status_code != 404
        # Raw: no part of the schedule leaks, in an attribute either.
        assert "Week" not in response.text


class TestSharedClosedDays:
    # /planning/ui/component-weeks/day
    # /planning/ui/page-shared-schedule/weeks
    def test_a_closed_day_shows_as_a_member_sees_it(
        self, client: Any, new_client: Callable[[], Any]
    ) -> None:
        planning = Planning(client, new_client)
        planning.add_slot("thursday", "10:00", "13:00")
        planning.add_slot("saturday", "10:00", "13:00")
        token = shared_token(planning)

        clock.move_to(datetime(2026, 11, 8, 23, 30, tzinfo=UTC))
        planning.add_closure("2026-11-06", "2026-12-13", "Vacances")
        entries = shared_entries(new_client(), token)
        members = schedule_shown(planning.bruno_client, planning.slug)

        assert entries == members
        assert day_in(entries, "2026-11-07") == "Closed Vacances"
        assert day_in(entries, "2026-12-12") == "Closed Vacances"
        assert day_in(entries, "2026-11-05") == "[]"
