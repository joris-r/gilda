import sys
from functools import partial
from pathlib import Path
from types import ModuleType
from typing import Any

from litestar import Litestar, Request
from litestar.config.compression import CompressionConfig
from litestar.datastructures import State
from litestar.di import Provide
from litestar.exceptions import HTTPException, MethodNotAllowedException, NotFoundException
from litestar.logging import LoggingConfig
from litestar.middleware import DefineMiddleware
from litestar.middleware.session import SessionMiddleware
from litestar.middleware.session.server_side import ServerSideSessionConfig
from litestar.plugins.jinja import JinjaTemplateEngine
from litestar.static_files import create_static_files_router
from litestar.template import TemplateConfig
from litestar.types import Logger, Scope

from gilda import core, home, planning, web
from gilda.clock import Clock, clock_of
from gilda.core.models import UserSession
from gilda.core.pages import (
    add_member,
    association_page,
    change_display_name,
    change_identifier,
    change_role,
    create_association,
    delete_account,
    delete_association,
    look_up_email,
    new_association_page,
    remove_member,
    rename_association,
    send_invitation,
    send_password_code,
    send_sign_in_code,
    set_local_name,
    set_password,
    sign_in,
    sign_in_by_code,
    sign_out,
)
from gilda.core.purging import start_purging, stop_purging
from gilda.core.services import MembershipEndHook
from gilda.core.sessions import SESSION_COOKIE, SessionBackend
from gilda.db import (
    apply_migrations,
    create_database_config,
    create_database_plugin,
    release_on_cut_response,
)
from gilda.home.pages import access_link, ok_on_summary
from gilda.home.pages import home as my_associations
from gilda.planning.pages import (
    add_absence,
    add_closure,
    add_slot,
    availability_page,
    cancel_absence_registrations,
    cancel_registration,
    choose_member_preference,
    choose_preference,
    clear_period,
    confirm_registration,
    create_share_link,
    delete_absence,
    delete_closure,
    delete_note,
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
    shared_more_weeks,
    shared_schedule_page,
    shared_weeks_again,
    slots_page,
    weeks_again,
)
from gilda.planning.services import end_membership as end_planning_membership
from gilda.web.actions import sent_by_a_page
from gilda.web.pages import choose_language, kept_notice, not_found
from gilda.web.rendering import add_filters


def membership_end_hooks(request: Request[Any, Any, Any]) -> list[MembershipEndHook]:
    """What each domain does when a membership ends."""
    return [partial(end_planning_membership, clock_of(request))]


def _directory_of(package: ModuleType) -> Path:
    return Path(package.__file__ or "").parent


def _log_server_error(logger: Logger, scope: Scope, traceback: list[str]) -> None:
    """Logs the traceback of an exception answered with a 500, not of a refusal."""
    raised = sys.exception()
    if isinstance(raised, HTTPException) and raised.status_code < 500:
        return
    logger.exception("Uncaught exception (path=%r)", scope["path"])


def create_app(clock: Clock | None = None) -> Litestar:
    """The application, reading the current time from `clock`, the system's by default."""
    database = create_database_config()
    sessions = SessionBackend(
        config=ServerSideSessionConfig(
            key=SESSION_COOKIE, httponly=True, secure=True, samesite="lax"
        ),
        alchemy_config=database,
        model=UserSession,
    )
    static = create_static_files_router(path="/static", directories=[_directory_of(web) / "static"])
    return Litestar(
        route_handlers=[
            static,
            my_associations,
            ok_on_summary,
            new_association_page,
            create_association,
            association_page,
            add_member,
            change_role,
            remove_member,
            send_invitation,
            set_local_name,
            rename_association,
            change_identifier,
            delete_association,
            slots_page,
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
            cancel_absence_registrations,
            save_note,
            delete_note,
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
            look_up_email,
            send_sign_in_code,
            sign_in_by_code,
            sign_out,
            set_password,
            send_password_code,
            change_display_name,
            delete_account,
            access_link,
            choose_language,
            kept_notice,
        ],
        dependencies={
            "membership_end_hooks": Provide(membership_end_hooks, sync_to_thread=False),
        },
        state=State({"clock": clock or Clock()}),
        exception_handlers={NotFoundException: not_found, MethodNotAllowedException: not_found},
        plugins=[create_database_plugin(database)],
        logging_config=LoggingConfig(
            log_exceptions="always", exception_logging_handler=_log_server_error
        ),
        middleware=[
            DefineMiddleware(SessionMiddleware, backend=sessions),
            release_on_cut_response(database),
        ],
        guards=[sent_by_a_page],
        compression_config=CompressionConfig(backend="gzip"),
        template_config=TemplateConfig(
            directory=[
                _directory_of(web) / "templates",
                _directory_of(core) / "templates",
                _directory_of(home) / "templates",
                _directory_of(planning) / "templates",
            ],
            engine=JinjaTemplateEngine,
            engine_callback=add_filters,
        ),
    )


def create_served_app() -> Litestar:
    """The application as served: it applies the pending migrations before serving, then purges
    while it runs."""
    app = create_app()
    app.on_startup.insert(0, apply_migrations)
    app.on_startup.append(start_purging)
    app.on_shutdown.append(stop_purging)
    return app
