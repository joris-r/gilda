from typing import Any
from uuid import UUID

from datastar_py.litestar import ServerSentEventGenerator
from litestar import Request, get, post
from litestar.di import NamedDependency
from litestar.exceptions import ClientException, NotFoundException, PermissionDeniedException
from litestar.params import FromPath
from litestar.response import Template
from sqlalchemy.ext.asyncio import AsyncSession

from gilda.clock import clock_of
from gilda.core.models import User
from gilda.core.services import AssociationService
from gilda.core.sessions import find_current_user
from gilda.home.schemas import HomeAssociation
from gilda.home.services import HomeService
from gilda.planning.schemas import StatusChange
from gilda.planning.services import PlanningService
from gilda.web.answers import DatastarResponse
from gilda.web.leaving import redirect
from gilda.web.ordering import name_key
from gilda.web.rendering import fragment, interface_language, page, translate

_REFUSALS = (ClientException, NotFoundException, PermissionDeniedException)


@get("/")
async def home(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> Template:
    user = await find_current_user(request, db_session)
    if user is None:
        return page(request, "sign_in.html", message="")
    return await _my_associations(request, db_session, user)


@get("/access")
async def access_link(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> Template:
    """Where the sign-in links sent before sign-in codes lead: Sign in, signed out."""
    user = await find_current_user(request, db_session)
    if user is not None:
        return await _my_associations(request, db_session, user)
    return page(request, "sign_in.html", message="", retired=True)


async def _my_associations(
    request: Request[Any, Any, Any], db_session: AsyncSession, user: User
) -> Template:
    associations = await _listed(request, db_session, user)
    return page(request, "my_associations.html", user=user, associations=associations)


async def _listed(
    request: Request[Any, Any, Any], db_session: AsyncSession, user: User
) -> list[HomeAssociation]:
    """The user's associations, by name."""
    listed = await HomeService(db_session, clock_of(request)).list_for(user)
    return sorted(listed, key=lambda a: name_key(a.name))


async def _status_changed(
    request: Request[Any, Any, Any],
    db_session: AsyncSession,
    slug: str,
    registration_id: str,
    status: StatusChange,
) -> DatastarResponse:
    """Changes the status of one of the user's registrations, then shows My associations' list as
    it now is."""
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    try:
        try:
            registration = UUID(registration_id)
        except ValueError as invalid:
            raise NotFoundException("Registration not found.") from invalid
        association = await AssociationService(db_session).detail_by_slug(user, slug)
        await PlanningService(db_session, clock_of(request)).change_status(
            user, association.id, registration, status
        )
    except _REFUSALS:
        message = translate(interface_language(request), "error")
        error = fragment(
            request, "form_error.html", message=message, error_id=f"summary-error-{slug}"
        )
        return DatastarResponse(ServerSentEventGenerator.patch_elements(error))
    associations = await _listed(request, db_session, user)
    shown = fragment(request, "my_associations_list.html", associations=associations)
    return DatastarResponse(ServerSentEventGenerator.patch_elements(shown))


@post("/association/{slug:str}/summary/{registration_id:str}/cancel", status_code=200)
async def ok_on_summary(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    registration_id: FromPath[str],
) -> DatastarResponse:
    return await _status_changed(request, db_session, slug, registration_id, "cancelled")
