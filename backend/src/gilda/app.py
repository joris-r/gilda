from functools import partial
from pathlib import Path
from types import ModuleType
from typing import Any

from litestar import Litestar, Request
from litestar.datastructures import State
from litestar.di import Provide
from litestar.exceptions import MethodNotAllowedException, NotFoundException
from litestar.middleware import DefineMiddleware
from litestar.middleware.session import SessionMiddleware
from litestar.middleware.session.server_side import ServerSideSessionConfig
from litestar.plugins.jinja import JinjaTemplateEngine
from litestar.static_files import create_static_files_router
from litestar.template import TemplateConfig

from gilda import core, home, planning, web
from gilda.clock import Clock, clock_of
from gilda.core.models import UserSession
from gilda.core.pages import (
    access,
    access_page,
    add_member,
    change_identifier,
    change_role,
    create_association,
    delete_account,
    delete_association,
    forgot_password,
    forgot_password_page,
    members_page,
    new_association_page,
    remove_member,
    rename_association,
    resend_confirmation,
    reset_password,
    reset_password_page,
    revoke_access_link,
    revoke_member_link,
    send_member_link,
    set_password,
    sign_in,
    sign_in_link,
    sign_in_link_page,
    sign_out,
    sign_up,
    sign_up_page,
    verify_email,
    verify_email_page,
)
from gilda.core.services import MembershipEndHook
from gilda.core.sessions import SESSION_COOKIE, SessionBackend
from gilda.db import create_database_config, create_database_plugin
from gilda.home.pages import confirm_on_summary, ok_on_summary
from gilda.home.pages import home as my_associations
from gilda.planning.pages import (
    add_absence,
    add_closure,
    add_slot,
    availability_page,
    cancel_registration,
    choose_member_preference,
    choose_preference,
    clear_period,
    confirm_registration,
    create_share_link,
    delete_absence,
    delete_closure,
    delete_slot,
    edit_absence,
    edit_closure,
    edit_slot,
    members_preferences,
    more_weeks,
    occurrence_menu,
    revoke_share_link,
    save_note,
    schedule_page,
    schedule_propose,
    schedule_sign_up,
    set_period,
    settings_page,
    shared_more_weeks,
    shared_schedule_page,
    shared_weeks_again,
    weeks_again,
)
from gilda.planning.services import end_membership as end_planning_membership
from gilda.web.pages import choose_language, kept_notice, not_found


def membership_end_hooks(request: Request[Any, Any, Any]) -> list[MembershipEndHook]:
    """What each domain does when a membership ends."""
    return [partial(end_planning_membership, clock_of(request))]


def _directory_of(package: ModuleType) -> Path:
    return Path(package.__file__ or "").parent


def create_app(clock: Clock | None = None) -> Litestar:
    """The application, reading the current time from `clock`, the system's by default."""
    database = create_database_config()
    sessions = SessionBackend(
        config=ServerSideSessionConfig(key=SESSION_COOKIE),
        alchemy_config=database,
        model=UserSession,
    )
    static = create_static_files_router(path="/static", directories=[_directory_of(web) / "static"])
    return Litestar(
        route_handlers=[
            static,
            my_associations,
            confirm_on_summary,
            ok_on_summary,
            new_association_page,
            create_association,
            members_page,
            add_member,
            change_role,
            remove_member,
            send_member_link,
            revoke_member_link,
            rename_association,
            change_identifier,
            delete_association,
            settings_page,
            add_slot,
            edit_slot,
            delete_slot,
            set_period,
            clear_period,
            add_closure,
            edit_closure,
            delete_closure,
            availability_page,
            choose_member_preference,
            members_preferences,
            choose_preference,
            add_absence,
            edit_absence,
            delete_absence,
            save_note,
            schedule_page,
            more_weeks,
            weeks_again,
            create_share_link,
            revoke_share_link,
            shared_schedule_page,
            shared_more_weeks,
            shared_weeks_again,
            occurrence_menu,
            schedule_propose,
            schedule_sign_up,
            confirm_registration,
            cancel_registration,
            sign_in,
            sign_out,
            revoke_access_link,
            set_password,
            delete_account,
            sign_in_link_page,
            sign_in_link,
            access_page,
            access,
            forgot_password_page,
            forgot_password,
            reset_password_page,
            reset_password,
            sign_up_page,
            sign_up,
            resend_confirmation,
            verify_email_page,
            verify_email,
            choose_language,
            kept_notice,
        ],
        dependencies={
            "membership_end_hooks": Provide(membership_end_hooks, sync_to_thread=False),
        },
        state=State({"clock": clock or Clock()}),
        exception_handlers={NotFoundException: not_found, MethodNotAllowedException: not_found},
        plugins=[create_database_plugin(database)],
        middleware=[DefineMiddleware(SessionMiddleware, backend=sessions)],
        template_config=TemplateConfig(
            directory=[
                _directory_of(web) / "templates",
                _directory_of(core) / "templates",
                _directory_of(home) / "templates",
                _directory_of(planning) / "templates",
            ],
            engine=JinjaTemplateEngine,
        ),
    )
