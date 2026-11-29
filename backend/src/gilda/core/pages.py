from typing import Any
from uuid import UUID

import msgspec
from datastar_py.litestar import DatastarResponse, ServerSentEventGenerator
from litestar import Request, get, post
from litestar.di import NamedDependency
from litestar.exceptions import (
    NotAuthorizedException,
    NotFoundException,
    PermissionDeniedException,
    ServiceUnavailableException,
)
from litestar.params import FromPath, FromQuery
from litestar.response import Template
from sqlalchemy.ext.asyncio import AsyncSession

from gilda.clock import clock_of
from gilda.core.models import SESSION_LINK_KEY, User
from gilda.core.schemas import (
    AccessLinkRequest,
    AssociationDetail,
    Email,
    MemberCreate,
    MemberRead,
    MemberUpdate,
    Password,
    Slug,
)
from gilda.core.services import (
    AccountService,
    AssociationService,
    ConflictException,
    MembershipEndHook,
    SignInRefusedError,
)
from gilda.core.sessions import current_session_id, find_current_user, sign_in_as
from gilda.web.ordering import name_key
from gilda.web.rendering import (
    OFFER_PASSWORD_KEY,
    association_ref,
    flash,
    fragment,
    interface_language,
    page,
    read_signals_dict,
    translate,
)


@get("/association/new")
async def new_association_page(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> Template:
    user = await find_current_user(request, db_session)
    if user is None:
        return page(request, "sign_in.html", message="")
    return page(request, "new_association.html", user=user, message="")


@post("/association/new", status_code=200)
async def create_association(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    signals = await read_signals_dict(request)
    name, slug = signals.get("name"), signals.get("slug")
    if not (name and isinstance(name, str) and slug and isinstance(slug, str)):
        return _form_error(request, "error")
    try:
        msgspec.convert(slug, Slug)
    except msgspec.ValidationError:
        return _form_error(request, "association.identifierInvalid")
    try:
        await AssociationService(db_session).create(user, name, slug)
    except ConflictException:
        return _form_error(request, "association.identifierTaken")
    return DatastarResponse(ServerSentEventGenerator.redirect(f"/association/{slug}"))


def members_in_order(members: list[MemberRead]) -> list[MemberRead]:
    """Managers first, then by display name."""
    return sorted(members, key=lambda m: (m.role != "manager", name_key(m.display_name)))


async def _members_list(
    request: Request[Any, Any, Any],
    associations: AssociationService,
    association: AssociationDetail,
) -> str:
    """The list of Members as it now is, with each member's dialogs."""
    return fragment(
        request,
        "members_list.html",
        association=association,
        members=members_in_order(association.members),
        with_link=await associations.with_access_link(association.members),
    )


@get("/association/{slug:str}/members")
async def members_page(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> Template:
    user = await find_current_user(request, db_session)
    if user is None:
        return page(request, "sign_in.html", message="")
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_ref(user, association_ref(request, slug))
    except NotFoundException:
        return page(request, "association_unknown.html", user=user)
    return page(
        request,
        "members.html",
        user=user,
        association=association,
        members=members_in_order(association.members),
        with_link=await associations.with_access_link(association.members),
        message="",
    )


@post("/association/{slug:str}/members", status_code=200)
async def add_member(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    signals = await read_signals_dict(request)
    try:
        asked = msgspec.convert(
            {
                "display_name": signals.get("displayName"),
                "email": signals.get("email"),
                "role": signals.get("role"),
            },
            MemberCreate,
        )
    except msgspec.ValidationError:
        return _form_error(request, "error")
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_ref(user, association_ref(request, slug))
        added = await associations.add_member(
            user, association.id, asked.display_name, asked.email, asked.role
        )
    except ConflictException:
        return _form_error(request, "association.alreadyMember", name=asked.display_name)
    except (NotFoundException, PermissionDeniedException):
        return _form_error(request, "error")
    now = await associations.detail(user, association.id)
    listed = await _members_list(request, associations, now)
    message = translate(interface_language(request), "association.added", name=added.display_name)
    return DatastarResponse(
        [
            ServerSentEventGenerator.patch_elements(listed),
            ServerSentEventGenerator.patch_elements(
                fragment(request, "notice.html", message=message)
            ),
            ServerSentEventGenerator.execute_script(
                "document.getElementById('add-member').close()"
            ),
        ]
    )


def _member(members: list[MemberRead], user_id: UUID) -> MemberRead:
    found = next((m for m in members if m.user_id == user_id), None)
    if found is None:
        raise NotFoundException("Not a member of this association.")
    return found


_CONFIRMATIONS = ("remove", "send-link", "revoke-link")


def _close(user_id: UUID, dialogs: tuple[str, ...]) -> str:
    """A script that closes these dialogs of the member, those still in the page."""
    return " ".join(f"document.getElementById('{d}-{user_id}')?.close();" for d in dialogs)


def _member_error(
    request: Request[Any, Any, Any], user_id: UUID, key: str, **values: object
) -> DatastarResponse:
    """The message of a member's edit dialog; a confirmation open over it closes."""
    message = translate(interface_language(request), key, **values)
    return DatastarResponse(
        [
            ServerSentEventGenerator.execute_script(_close(user_id, _CONFIRMATIONS)),
            ServerSentEventGenerator.patch_elements(
                fragment(
                    request, "form_error.html", message=message, error_id=f"edit-{user_id}-error"
                )
            ),
        ]
    )


async def _members_patched(
    request: Request[Any, Any, Any],
    associations: AssociationService,
    user: User,
    association_id: UUID,
    message: str,
    user_id: UUID,
) -> DatastarResponse:
    """Closes the member's dialogs, then shows the list as it now is, and the message."""
    association = await associations.detail(user, association_id)
    events = [
        ServerSentEventGenerator.execute_script(_close(user_id, (*_CONFIRMATIONS, "edit"))),
        ServerSentEventGenerator.patch_elements(
            await _members_list(request, associations, association)
        ),
        ServerSentEventGenerator.patch_elements(fragment(request, "notice.html", message=message)),
    ]
    if association.role != "manager":
        events.append(ServerSentEventGenerator.remove_elements("#members-toolbar"))
    return DatastarResponse(events)


@post("/association/{slug:str}/members/{user_id:uuid}/role", status_code=200)
async def change_role(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    user_id: FromPath[UUID],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    signals = await read_signals_dict(request)
    try:
        asked = msgspec.convert({"role": signals.get("role")}, MemberUpdate)
    except msgspec.ValidationError:
        return _member_error(request, user_id, "error")
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_ref(user, association_ref(request, slug))
        member = _member(association.members, user_id)
        if member.role == asked.role:
            return DatastarResponse(
                ServerSentEventGenerator.execute_script(
                    f"document.getElementById('edit-{user_id}').close()"
                )
            )
        await associations.change_role(user, association.id, user_id, asked.role)
    except ConflictException:
        return _member_error(request, user_id, "association.lastManager")
    except (NotFoundException, PermissionDeniedException):
        return _member_error(request, user_id, "error")
    language = interface_language(request)
    message = translate(
        language,
        "association.roleChanged",
        name=member.display_name,
        role=translate(language, f"roleNames.{asked.role}"),
    )
    return await _members_patched(request, associations, user, association.id, message, user_id)


@post("/association/{slug:str}/members/{user_id:uuid}/remove", status_code=200)
async def remove_member(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    membership_end_hooks: NamedDependency[list[MembershipEndHook]],
    slug: FromPath[str],
    user_id: FromPath[UUID],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_ref(user, association_ref(request, slug))
        member = _member(association.members, user_id)
        await associations.remove_member(user, association.id, user_id, membership_end_hooks)
    except ConflictException:
        return _member_error(request, user_id, "association.lastManager")
    except (NotFoundException, PermissionDeniedException):
        return _member_error(request, user_id, "error")
    if user_id == user.id:
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    language = interface_language(request)
    message = translate(language, "association.removed", name=member.display_name)
    return await _members_patched(request, associations, user, association.id, message, user_id)


@post("/association/{slug:str}/members/{user_id:uuid}/send-link", status_code=200)
async def send_member_link(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    user_id: FromPath[UUID],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    language = interface_language(request)
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_ref(user, association_ref(request, slug))
        member = _member(association.members, user_id)
        await associations.send_member_link(user, association.id, user_id, language)
    except ServiceUnavailableException:
        return _member_error(request, user_id, "association.linkNotSent", name=member.display_name)
    except (NotFoundException, PermissionDeniedException):
        return _member_error(request, user_id, "error")
    message = translate(language, "association.linkSent", name=member.display_name)
    return await _members_patched(request, associations, user, association.id, message, user_id)


@post("/association/{slug:str}/members/{user_id:uuid}/revoke-link", status_code=200)
async def revoke_member_link(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    user_id: FromPath[UUID],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_ref(user, association_ref(request, slug))
        member = _member(association.members, user_id)
        had_link = await associations.revoke_member_link(user, association.id, user_id)
    except (NotFoundException, PermissionDeniedException):
        return _member_error(request, user_id, "error")
    language = interface_language(request)
    message = translate(
        language,
        "association.linkRevoked" if had_link else "association.noLink",
        name=member.display_name,
    )
    return await _members_patched(request, associations, user, association.id, message, user_id)


def _dialog_error(
    request: Request[Any, Any, Any], dialog: str, key: str, **values: object
) -> DatastarResponse:
    """The message of a dialog whose form names it `<dialog>-error`."""
    message = translate(interface_language(request), key, **values)
    return DatastarResponse(
        ServerSentEventGenerator.patch_elements(
            fragment(request, "form_error.html", message=message, error_id=f"{dialog}-error")
        )
    )


def _closed(dialog: str) -> DatastarResponse:
    return DatastarResponse(
        ServerSentEventGenerator.execute_script(f"document.getElementById('{dialog}').close()")
    )


@post("/association/{slug:str}/rename", status_code=200)
async def rename_association(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    name = (await read_signals_dict(request)).get("name")
    if not (name and isinstance(name, str)):
        return _dialog_error(request, "rename", "error")
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_ref(user, association_ref(request, slug))
        if name == association.name:
            return _closed("rename")
        await associations.update(user, association.id, name, None)
    except (NotFoundException, PermissionDeniedException):
        return _dialog_error(request, "rename", "error")
    now = await associations.detail(user, association.id)
    message = translate(interface_language(request), "association.renamed", name=name)
    return DatastarResponse(
        [
            ServerSentEventGenerator.execute_script("document.getElementById('rename').close()"),
            ServerSentEventGenerator.patch_elements(
                fragment(request, "association_location.html", association=now)
            ),
            ServerSentEventGenerator.patch_elements(
                fragment(request, "association_actions.html", association=now)
            ),
            ServerSentEventGenerator.patch_elements(
                fragment(request, "notice.html", message=message)
            ),
        ]
    )


@post("/association/{slug:str}/identifier", status_code=200)
async def change_identifier(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    new_slug = (await read_signals_dict(request)).get("slug")
    if not (new_slug and isinstance(new_slug, str)):
        return _dialog_error(request, "identifier", "error")
    try:
        msgspec.convert(new_slug, Slug)
    except msgspec.ValidationError:
        return _dialog_error(request, "identifier", "association.identifierInvalid")
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_ref(user, association_ref(request, slug))
        if new_slug == association.slug:
            return _closed("identifier")
        await associations.update(user, association.id, None, new_slug)
    except ConflictException:
        return _dialog_error(request, "identifier", "association.identifierTaken")
    except (NotFoundException, PermissionDeniedException):
        return _dialog_error(request, "identifier", "error")
    language = interface_language(request)
    flash(request, translate(language, "association.identifierChanged", slug=new_slug))
    return DatastarResponse(ServerSentEventGenerator.redirect(f"/association/{new_slug}/members"))


@post("/association/{slug:str}/delete", status_code=200)
async def delete_association(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_ref(user, association_ref(request, slug))
        await associations.delete(user, association.id)
    except (NotFoundException, PermissionDeniedException):
        # The page no longer matches what the user may do: show it as it now is.
        current = await associations.current_slug(association_ref(request, slug))
        members = f"/association/{current}/members"
        return DatastarResponse(ServerSentEventGenerator.redirect(members))
    language = interface_language(request)
    flash(request, translate(language, "association.deleted", name=association.name))
    return DatastarResponse(ServerSentEventGenerator.redirect("/"))


_CODE_REFUSALS = {
    "invalid": "signIn.invalidCode",
    "wrong": "signIn.wrongCode",
    "no-name": "signIn.noName",
}


def _sign_in_email(signals: dict[str, Any]) -> str | None:
    """The email of an action of Sign in, or None when it is not one."""
    try:
        return msgspec.convert(signals.get("email"), Email)
    except msgspec.ValidationError:
        return None


def _message(request: Request[Any, Any, Any], key: str, **values: object) -> str:
    """The form's message, for the place of `form_error.html`; empty without `key`."""
    message = translate(interface_language(request), key, **values) if key else ""
    return fragment(request, "form_error.html", message=message)


def _not_invited(request: Request[Any, Any, Any], email: str) -> str:
    return _message(request, "signIn.notInvited", email=email)


def _code_step(request: Request[Any, Any, Any], email: str, new_account: bool) -> list[Any]:
    """The code step for `email`, with Display name for an email without an account."""
    return [
        ServerSentEventGenerator.patch_elements(
            fragment(request, "sign_in_code.html", email=email, new_account=new_account)
        ),
        ServerSentEventGenerator.patch_elements(_message(request, "")),
        ServerSentEventGenerator.patch_signals(
            {"_step": "code", "_lookedUp": email, "_open": False}
        ),
    ]


async def _send_code(
    request: Request[Any, Any, Any], db_session: AsyncSession, email: str
) -> DatastarResponse:
    """Sends a code to `email`, and answers the code step, or the message of its refusal."""
    accounts = AccountService(db_session, clock_of(request))
    try:
        await accounts.request_code(email, interface_language(request))
    except SignInRefusedError as refused:
        message = {
            "not-invited": _not_invited(request, email),
            "too-many": _message(request, "signIn.tooMany", email=email),
            "not-sent": _message(request, "signIn.notSent"),
        }[refused.reason]
        return DatastarResponse(
            [
                ServerSentEventGenerator.patch_elements(message),
                ServerSentEventGenerator.patch_signals({"_resent": False}),
            ]
        )
    new_account = await accounts.find_by_email(email) is None
    return DatastarResponse(_code_step(request, email, new_account))


@post("/sign-in/email", status_code=200)
async def look_up_email(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    email = _sign_in_email(await read_signals_dict(request))
    if email is None:
        return _form_error(request, "error")
    found = await AccountService(db_session, clock_of(request)).look_up(email)
    if found == "no-password":
        return await _send_code(request, db_session, email)
    if found == "password":
        return DatastarResponse(
            [
                ServerSentEventGenerator.patch_elements(
                    fragment(request, "sign_in_password.html", email=email)
                ),
                ServerSentEventGenerator.patch_elements(_message(request, "")),
                ServerSentEventGenerator.patch_elements(
                    fragment(request, "sign_in_answer.html", answer="")
                ),
                ServerSentEventGenerator.patch_signals(
                    {"_step": "password", "_lookedUp": email, "_open": False}
                ),
            ]
        )
    return DatastarResponse(
        [
            ServerSentEventGenerator.patch_elements(
                fragment(request, "sign_in_answer.html", answer=found, email=email)
            ),
            ServerSentEventGenerator.patch_elements(_message(request, "")),
            ServerSentEventGenerator.patch_signals({"_lookedUp": email, "_open": found == "open"}),
        ]
    )


@post("/sign-in/send-code", status_code=200)
async def send_sign_in_code(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    email = _sign_in_email(await read_signals_dict(request))
    if email is None:
        return _form_error(request, "error")
    return await _send_code(request, db_session, email)


@post("/sign-in/code", status_code=200)
async def sign_in_by_code(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    signals = await read_signals_dict(request)
    email = _sign_in_email(signals)
    code, display_name = signals.get("code"), signals.get("displayName")
    if (
        email is None
        or not isinstance(code, str)
        or not (display_name is None or isinstance(display_name, str))
    ):
        return _code_error(request, "error")
    try:
        signed_in = await AccountService(db_session, clock_of(request)).sign_in_by_code(
            email, code, display_name
        )
    except SignInRefusedError as refused:
        if refused.reason == "not-invited":
            return DatastarResponse(
                ServerSentEventGenerator.patch_elements(
                    _code_error_html(request, "signIn.notInvited", email=email)
                )
            )
        # A wrong code counts its try: the answer commits it.
        return _code_error(request, _CODE_REFUSALS[refused.reason])
    offer = None
    if not signed_in.has_password and signed_in.first:
        offer = "set"
    elif signed_in.has_password:
        offer = "change"
    sign_in_as(request, signed_in.user, offer_password=offer)
    return DatastarResponse(ServerSentEventGenerator.execute_script("window.location.reload()"))


def _code_error_html(request: Request[Any, Any, Any], key: str, **values: object) -> str:
    message = translate(interface_language(request), key, **values)
    return fragment(request, "form_error.html", message=message, error_id="code-error")


def _code_error(request: Request[Any, Any, Any], key: str) -> DatastarResponse:
    return DatastarResponse(ServerSentEventGenerator.patch_elements(_code_error_html(request, key)))


@post("/sign-in", status_code=200)
async def sign_in(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    signals = await read_signals_dict(request)
    try:
        user = await AccountService(db_session, clock_of(request)).authenticate(
            str(signals.get("email", "")), str(signals.get("password", ""))
        )
    except NotAuthorizedException:
        message = translate(interface_language(request), "signIn.wrong")
        return DatastarResponse(
            ServerSentEventGenerator.patch_elements(
                fragment(request, "form_error.html", message=message, error_id="password-error")
            )
        )
    sign_in_as(request, user)
    return DatastarResponse(ServerSentEventGenerator.execute_script("window.location.reload()"))


@post("/sign-out", status_code=200)
async def sign_out(request: Request[Any, Any, Any]) -> DatastarResponse:
    request.clear_session()
    return DatastarResponse(ServerSentEventGenerator.redirect("/"))


@post("/delete-account", status_code=200)
async def delete_account(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    membership_end_hooks: NamedDependency[list[MembershipEndHook]],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is not None:
        await AccountService(db_session, clock_of(request)).delete_account(
            user, membership_end_hooks
        )
    request.clear_session()
    return DatastarResponse(ServerSentEventGenerator.redirect("/"))


@post("/revoke-access-link", status_code=200)
async def revoke_access_link(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    had_link = False
    if user is not None:
        had_link = await AccountService(db_session, clock_of(request)).revoke_link(user.id)
    if user is None or SESSION_LINK_KEY in request.session:
        request.clear_session()
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    message = translate(
        interface_language(request), "accessLink.revoked" if had_link else "accessLink.none"
    )
    return DatastarResponse(
        [
            ServerSentEventGenerator.patch_elements(
                fragment(request, "notice.html", message=message)
            ),
            ServerSentEventGenerator.execute_script(
                "document.getElementById('revoke-access-link').close()"
            ),
            ServerSentEventGenerator.remove_elements("#revoke-my-link"),
        ]
    )


@post("/set-password", status_code=200)
async def set_password(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(ServerSentEventGenerator.redirect("/"))
    password = (await read_signals_dict(request)).get("password")
    if not isinstance(password, str):
        return _dialog_error(request, "set-password", "error")
    try:
        msgspec.convert(password, Password)
    except msgspec.ValidationError:
        return _dialog_error(request, "set-password", "password.short")
    await AccountService(db_session, clock_of(request)).set_password(
        user, password, current_session_id(request)
    )
    session = request.session or {}
    if OFFER_PASSWORD_KEY in session:
        # A password chosen, no page offers to choose one any more.
        request.set_session({k: v for k, v in session.items() if k != OFFER_PASSWORD_KEY})
    message = translate(interface_language(request), "password.set")
    return DatastarResponse(
        [
            ServerSentEventGenerator.execute_script(
                "document.getElementById('set-password').close()"
            ),
            ServerSentEventGenerator.patch_signals({"_newPassword": ""}),
            ServerSentEventGenerator.patch_elements(
                fragment(request, "password_set.html", user=user)
            ),
            ServerSentEventGenerator.patch_elements(
                fragment(request, "notice.html", message=message)
            ),
        ]
    )


def _form_error(request: Request[Any, Any, Any], key: str, **values: object) -> DatastarResponse:
    message = translate(interface_language(request), key, **values)
    return DatastarResponse(
        ServerSentEventGenerator.patch_elements(
            fragment(request, "form_error.html", message=message)
        )
    )


@get("/sign-in-link")
async def sign_in_link_page(request: Request[Any, Any, Any]) -> Template:
    return page(request, "sign_in_link.html", message="")


@post("/sign-in-link", status_code=200)
async def sign_in_link(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    try:
        asked = msgspec.convert(await read_signals_dict(request), AccessLinkRequest)
    except msgspec.ValidationError:
        return _form_error(request, "error")
    await AccountService(db_session, clock_of(request)).send_access_link(
        asked.email, interface_language(request)
    )
    return DatastarResponse(
        ServerSentEventGenerator.patch_elements(
            fragment(request, "sign_in_link_sent.html", email=asked.email)
        )
    )


@get("/access")
async def access_page(request: Request[Any, Any, Any], token: FromQuery[str] = "") -> Template:
    return page(request, "access.html", token=token)


@post("/access", status_code=200)
async def access(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    signals = await read_signals_dict(request)
    try:
        user, link = await AccountService(db_session, clock_of(request)).sign_in_with_link(
            str(signals.get("token", ""))
        )
    except NotFoundException:
        return DatastarResponse(
            ServerSentEventGenerator.patch_elements(fragment(request, "access_invalid.html"))
        )
    sign_in_as(request, user, link)
    return DatastarResponse(ServerSentEventGenerator.redirect("/"))
