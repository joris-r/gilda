from typing import Any
from uuid import UUID

import msgspec
from datastar_py.litestar import ServerSentEventGenerator
from litestar import Request, get, post
from litestar.background_tasks import BackgroundTask
from litestar.di import NamedDependency
from litestar.exceptions import (
    NotAuthorizedException,
    NotFoundException,
    PermissionDeniedException,
)
from litestar.params import FromPath
from litestar.response import Template
from sqlalchemy.ext.asyncio import AsyncSession

from gilda.clock import clock_of
from gilda.core.models import User
from gilda.core.passwords import is_common
from gilda.core.schemas import (
    EMAIL_MAX,
    PASSWORD_MAX,
    Email,
    MemberCreate,
    MemberRead,
    MemberUpdate,
    Password,
    Slug,
    given_name,
)
from gilda.core.services import (
    AccountService,
    AlreadyMemberError,
    AssociationService,
    ConflictException,
    DisplayNameTakenError,
    MembershipEndHook,
    PasswordProof,
    PasswordRefusedError,
    SignInPausedError,
    SignInRefusedError,
)
from gilda.core.sessions import current_session_id, find_current_user, sign_in_as
from gilda.mailer import send_invitation_email, send_sign_in_code_email
from gilda.web.answers import DatastarResponse
from gilda.web.leaving import redirect, reload
from gilda.web.ordering import name_key
from gilda.web.rendering import (
    CODE_GRANT_KEY,
    OFFER_PASSWORD_KEY,
    fragment,
    interface_language,
    page,
    password_granted,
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
        return DatastarResponse(redirect("/"))
    signals = await read_signals_dict(request)
    name, slug = given_name(signals.get("name")), signals.get("slug")
    if not (name and slug and isinstance(slug, str)):
        return _form_error(request, "error")
    try:
        msgspec.convert(slug, Slug)
    except msgspec.ValidationError:
        return _form_error(request, "association.identifierInvalid")
    try:
        await AssociationService(db_session).create(user, name, slug)
    except ConflictException:
        return _form_error(request, "association.identifierTaken")
    return DatastarResponse(redirect(f"/association/{slug}"))


def members_in_order(members: list[MemberRead]) -> list[MemberRead]:
    """Managers first, then by member name."""
    return sorted(members, key=lambda m: (m.role != "manager", name_key(m.name)))


@get("/association/{slug:str}/association")
async def association_page(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> Template:
    user = await find_current_user(request, db_session)
    if user is None:
        return page(request, "sign_in.html", message="")
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_slug(user, slug)
    except NotFoundException:
        return page(request, "association_unknown.html", user=user)
    return page(
        request,
        "association.html",
        user=user,
        association=association,
        members=members_in_order(association.members),
        message="",
    )


@post("/association/{slug:str}/association/members", status_code=200)
async def add_member(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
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
    display_name = given_name(asked.display_name)
    if display_name is None or _within_limit(asked.email) is None:
        return _form_error(request, "error")
    asked = msgspec.structs.replace(asked, display_name=display_name)
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_slug(user, slug)
        added = await associations.add_member(
            user, association.id, asked.display_name, asked.email, asked.role
        )
    except AlreadyMemberError as error:
        return _form_error(request, "association.alreadyMember", name=error.name)
    except (NotFoundException, PermissionDeniedException):
        return _form_error(request, "error")
    message = translate(interface_language(request), "association.added", name=added.name)
    return await _done(request, associations, user, slug, message, "add-member")


def _close(*dialogs: str) -> Any:
    """Closes these dialogs, those still in the page."""
    return ServerSentEventGenerator.execute_script(
        " ".join(f"document.getElementById('{dialog}')?.close();" for dialog in dialogs)
    )


def _notice(request: Request[Any, Any, Any], message: str) -> Any:
    return ServerSentEventGenerator.patch_elements(
        fragment(request, "notice.html", message=message)
    )


async def _done(
    request: Request[Any, Any, Any],
    associations: AssociationService,
    user: User,
    slug: str,
    message: str,
    *dialogs: str,
) -> DatastarResponse:
    """The end of a change: closes its dialogs, then shows Association as it now is, and the
    message."""
    try:
        association = await associations.detail_by_slug(user, slug)
    except NotFoundException:
        # Removed meanwhile: the page of the same URL says so.
        return DatastarResponse(reload())
    shown = fragment(
        request,
        "association_content.html",
        association=association,
        members=members_in_order(association.members),
    )
    location = fragment(request, "association_location.html", association=association)
    return DatastarResponse(
        [
            _close(*dialogs),
            ServerSentEventGenerator.patch_elements(location),
            ServerSentEventGenerator.patch_elements(shown),
            _notice(request, message),
        ]
    )


@post("/association/{slug:str}/local-name", status_code=200)
async def set_local_name(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    given = (await read_signals_dict(request)).get("localName")
    local_name = None if given is None else given_name(given)
    if given is not None and local_name is None:
        return _dialog_error(request, "local-name", "error")
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_slug(user, slug)
        await associations.set_local_name(user, association.id, local_name)
    except ConflictException:
        return _dialog_error(request, "local-name", "association.localNameTaken")
    except (NotFoundException, PermissionDeniedException):
        return _dialog_error(request, "local-name", "error")
    name = local_name or user.display_name
    message = translate(interface_language(request), "association.localNameSaved", name=name)
    return await _done(request, associations, user, slug, message, "local-name")


def _member(members: list[MemberRead], user_id: UUID) -> MemberRead:
    found = next((m for m in members if m.user_id == user_id), None)
    if found is None:
        raise NotFoundException("Not a member of this association.")
    return found


@post("/association/{slug:str}/association/members/{user_id:uuid}/role", status_code=200)
async def change_role(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    user_id: FromPath[UUID],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    signals = await read_signals_dict(request)
    try:
        asked = msgspec.convert({"role": signals.get("role")}, MemberUpdate)
    except msgspec.ValidationError:
        return _dialog_error(request, f"edit-{user_id}", "error")
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_slug(user, slug)
        member = _member(association.members, user_id)
        await associations.change_role(user, association.id, user_id, asked.role)
    except ConflictException:
        return _dialog_error(request, f"edit-{user_id}", "association.lastManager")
    except (NotFoundException, PermissionDeniedException):
        return _dialog_error(request, f"edit-{user_id}", "error")
    language = interface_language(request)
    message = translate(
        language,
        "association.roleChanged",
        name=member.name,
        role=translate(language, f"roleNames.{asked.role}"),
    )
    return await _done(request, associations, user, slug, message, f"edit-{user_id}")


@post("/association/{slug:str}/association/members/{user_id:uuid}/remove", status_code=200)
async def remove_member(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    membership_end_hooks: NamedDependency[list[MembershipEndHook]],
    slug: FromPath[str],
    user_id: FromPath[UUID],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_slug(user, slug)
        member = _member(association.members, user_id)
        await associations.remove_member(user, association.id, user_id, membership_end_hooks)
    except ConflictException:
        return _dialog_error(request, f"remove-{user_id}", "association.lastManager")
    except (NotFoundException, PermissionDeniedException):
        return _dialog_error(request, f"remove-{user_id}", "error")
    if user_id == user.id:
        return DatastarResponse(redirect("/"))
    language = interface_language(request)
    message = translate(language, "association.removed", name=member.name)
    return await _done(
        request, associations, user, slug, message, f"remove-{user_id}", f"edit-{user_id}"
    )


@post("/association/{slug:str}/association/members/{user_id:uuid}/invite", status_code=200)
async def send_invitation(
    request: Request[Any, Any, Any],
    db_session: NamedDependency[AsyncSession],
    slug: FromPath[str],
    user_id: FromPath[UUID],
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    language = interface_language(request)
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_slug(user, slug)
        invited = await associations.invited(user, association.id, user_id)
    except (NotFoundException, PermissionDeniedException):
        return _dialog_error(request, f"invite-{user_id}", "error")
    message = translate(language, "association.invitationSent", name=invited.name)
    return DatastarResponse(
        [_close(f"invite-{user_id}", f"edit-{user_id}"), _notice(request, message)],
        background=BackgroundTask(
            send_invitation_email,
            invited.user.address,
            association.name,
            association.slug,
            language,
        ),
    )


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


@post("/association/{slug:str}/rename", status_code=200)
async def rename_association(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    name = given_name((await read_signals_dict(request)).get("name"))
    if name is None:
        return _dialog_error(request, "rename", "error")
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_slug(user, slug)
        await associations.rename(user, association.id, name)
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
        return DatastarResponse(redirect("/"))
    new_slug = (await read_signals_dict(request)).get("slug")
    if not (new_slug and isinstance(new_slug, str)):
        return _dialog_error(request, "identifier", "error")
    try:
        msgspec.convert(new_slug, Slug)
    except msgspec.ValidationError:
        return _dialog_error(request, "identifier", "association.identifierInvalid")
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_slug(user, slug)
        await associations.change_identifier(user, association.id, new_slug)
    except ConflictException:
        return _dialog_error(request, "identifier", "association.identifierTaken")
    except (NotFoundException, PermissionDeniedException):
        return _dialog_error(request, "identifier", "error")
    return DatastarResponse(redirect(f"/association/{new_slug}/association"))


@post("/association/{slug:str}/delete", status_code=200)
async def delete_association(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession], slug: FromPath[str]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    associations = AssociationService(db_session)
    try:
        association = await associations.detail_by_slug(user, slug)
        await associations.delete(user, association.id)
    except (NotFoundException, PermissionDeniedException):
        # The page no longer matches what the user may do: show it as it now is.
        return DatastarResponse(redirect(f"/association/{slug}/association"))
    return DatastarResponse(redirect("/"))


_CODE_REFUSALS = {
    "invalid": "signIn.invalidCode",
    "wrong": "signIn.wrongCode",
    "no-name": "signIn.noName",
}


def _sign_in_email(signals: dict[str, Any]) -> str | None:
    """The email of an action of Sign in, in lower case, or None when it is not one."""
    try:
        email = msgspec.convert(signals.get("email"), Email)
    except msgspec.ValidationError:
        return None
    return _within_limit(email)


def _within_limit(email: str) -> str | None:
    """The lowercase form of `email`, the one stored, or None when it exceeds the limit."""
    lowered = email.lower()
    return lowered if len(lowered) <= EMAIL_MAX else None


def _message(request: Request[Any, Any, Any], key: str, **values: object) -> str:
    """The form's message, for the place of `form_error.html`; empty without `key`."""
    message = translate(interface_language(request), key, **values) if key else ""
    return fragment(request, "form_error.html", message=message)


def _not_invited(request: Request[Any, Any, Any], email: str) -> str:
    return _message(request, "signIn.notInvited", email=email)


def _focus(selector: str) -> Any:
    """The focus on the first element of the page `selector` finds, once the patches before it
    show: `autofocus` serves only what a page or a dialog opens with. Nothing when it finds
    none."""
    return ServerSentEventGenerator.execute_script(f"document.querySelector('{selector}')?.focus()")


def _code_step(
    request: Request[Any, Any, Any], email: str, new_account: bool, again: bool
) -> list[Any]:
    """The code step for `email`, with Display name for an email without an account; the focus
    on its first field, or on Code when the code was asked for `again`."""
    return [
        ServerSentEventGenerator.patch_elements(
            fragment(request, "sign_in_code.html", email=email, new_account=new_account)
        ),
        ServerSentEventGenerator.patch_elements(_message(request, "")),
        ServerSentEventGenerator.patch_signals(
            {"_step": "code", "_lookedUp": email, "_open": False, "_resent": again}
        ),
        _focus(
            '#sign-in-step input[autocomplete="one-time-code"]' if again else "#sign-in-step input"
        ),
    ]


async def _send_code(
    request: Request[Any, Any, Any], db_session: AsyncSession, email: str, again: bool = False
) -> DatastarResponse:
    """Sends a code to `email`, and answers the code step, or the message of its refusal."""
    accounts = AccountService(db_session, clock_of(request))
    try:
        code = await accounts.request_code(email)
    except SignInRefusedError as refused:
        message = {
            "not-invited": _not_invited(request, email),
            "too-many": _message(request, "signIn.tooMany", email=email),
        }[refused.reason]
        return DatastarResponse(ServerSentEventGenerator.patch_elements(message))
    new_account = await accounts.find_by_email(email) is None
    return DatastarResponse(
        _code_step(request, email, new_account, again),
        background=_code_email(request, email, code),
    )


def _code_email(request: Request[Any, Any, Any], email: str, code: str) -> BackgroundTask:
    return BackgroundTask(send_sign_in_code_email, email, code, interface_language(request))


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
                _focus("#sign-in-step input"),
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
    signals = await read_signals_dict(request)
    email = _sign_in_email(signals)
    if email is None:
        return _form_error(request, "error")
    return await _send_code(request, db_session, email, again=signals.get("again") is True)


@post("/sign-in/code", status_code=200)
async def sign_in_by_code(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    signals = await read_signals_dict(request)
    email = _sign_in_email(signals)
    code, display_name = signals.get("code"), signals.get("displayName")
    shared = signals.get("shared")
    if (
        email is None
        or not isinstance(code, str)
        or not (display_name is None or isinstance(display_name, str))
        or not isinstance(shared, bool)
    ):
        return _code_error(request, "error")
    if display_name is not None:
        given = given_name(display_name)
        if given is None:
            return _code_error(request, _CODE_REFUSALS["no-name"])
        display_name = given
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
        if refused.reason == "no-name":
            return DatastarResponse(
                ServerSentEventGenerator.patch_elements(
                    fragment(
                        request,
                        "sign_in_code.html",
                        email=email,
                        new_account=True,
                        message=translate(interface_language(request), "signIn.noName"),
                    )
                )
            )
        # A wrong code counts its try: the answer commits it.
        return _code_error(request, _CODE_REFUSALS[refused.reason])
    offer = None
    if not signed_in.has_password and signed_in.first:
        offer = "set"
    elif signed_in.has_password:
        offer = "change"
    sign_in_as(request, signed_in.user, shared, offer_password=offer, by_code=True)
    return DatastarResponse(reload())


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
    shared = signals.get("shared")
    if not isinstance(shared, bool):
        return _form_error(request, "error")
    try:
        user = await AccountService(db_session, clock_of(request)).authenticate(
            str(signals.get("email", ""))[: EMAIL_MAX + 1], str(signals.get("password", ""))
        )
    except (NotAuthorizedException, SignInPausedError) as refusal:
        key = "signIn.paused" if isinstance(refusal, SignInPausedError) else "signIn.wrong"
        message = translate(interface_language(request), key)
        return DatastarResponse(
            ServerSentEventGenerator.patch_elements(
                fragment(request, "form_error.html", message=message, error_id="password-error")
            )
        )
    sign_in_as(request, user, shared)
    return DatastarResponse(reload())


@post("/sign-out", status_code=200)
async def sign_out(request: Request[Any, Any, Any]) -> DatastarResponse:
    request.clear_session()
    return DatastarResponse(redirect("/"))


@post("/display-name", status_code=200)
async def change_display_name(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    display_name = given_name((await read_signals_dict(request)).get("displayName"))
    if display_name is None:
        return _dialog_error(request, "change-name", "error")
    language = interface_language(request)
    try:
        await AssociationService(db_session).change_display_name(user, display_name)
    except DisplayNameTakenError as taken:
        return _dialog_error(
            request, "change-name", "account.nameTaken", association=taken.association
        )
    return DatastarResponse(
        [
            _close("change-name"),
            ServerSentEventGenerator.patch_elements(
                fragment(request, "user_button.html", user=user)
            ),
            _notice(request, translate(language, "account.nameChanged", name=user.display_name)),
        ]
    )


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
    return DatastarResponse(redirect("/"))


_PASSWORD_REFUSALS = {
    "paused": "password.paused",
    "wrong-password": "signIn.wrong",
    "invalid": "signIn.invalidCode",
    "wrong-code": "signIn.wrongCode",
}


def _optional_text(signals: dict[str, Any], name: str) -> tuple[bool, str | None]:
    """Whether the signal `name` is absent, null or a string, and its value."""
    value = signals.get(name)
    return value is None or isinstance(value, str), value if isinstance(value, str) else None


def _password_proof(
    request: Request[Any, Any, Any], user: User, code_sent: bool = False, resent: bool = False
) -> Any:
    """The patch of the password dialog's proof, as the session and the user now are."""
    return ServerSentEventGenerator.patch_elements(
        fragment(
            request,
            "password_proof.html",
            user=user,
            granted=password_granted(request),
            code_sent=code_sent,
            resent=resent,
        )
    )


@post("/set-password", status_code=200)
async def set_password(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    accounts = AccountService(db_session, clock_of(request))
    user = await accounts.signed_in(user.id, current_session_id(request))
    if user is None:
        return DatastarResponse(redirect("/"))
    signals = await read_signals_dict(request)
    password = signals.get("password")
    current_ok, current = _optional_text(signals, "currentPassword")
    code_ok, code = _optional_text(signals, "code")
    if not isinstance(password, str) or not current_ok or not code_ok:
        return _dialog_error(request, "set-password", "error")
    if len(password) > PASSWORD_MAX:
        return _dialog_error(request, "set-password", "password.long")
    try:
        msgspec.convert(password, Password)
    except msgspec.ValidationError:
        return _dialog_error(request, "set-password", "password.short")
    if is_common(password):
        return _dialog_error(request, "set-password", "password.common")
    proof = PasswordProof(password_granted(request), current, code)
    try:
        user = await accounts.set_password(user, password, current_session_id(request), proof)
    except PasswordRefusedError as refused:
        # A wrong password or code counts its try: the answer commits it.
        if refused.reason == "no-proof":
            message = translate(interface_language(request), "password.confirm")
            return DatastarResponse(
                [
                    _password_proof(request, user),
                    ServerSentEventGenerator.patch_elements(
                        fragment(
                            request,
                            "form_error.html",
                            message=message,
                            error_id="set-password-error",
                        )
                    ),
                ]
            )
        return _dialog_error(request, "set-password", _PASSWORD_REFUSALS[refused.reason])
    session = request.session or {}
    # A password chosen, no page offers to choose one any more, and the grant is spent.
    ended = (OFFER_PASSWORD_KEY, CODE_GRANT_KEY)
    if any(key in session for key in ended):
        request.set_session({k: v for k, v in session.items() if k not in ended})
    message = translate(interface_language(request), "password.set")
    return DatastarResponse(
        [
            _close("set-password"),
            ServerSentEventGenerator.patch_signals(
                {"_newPassword": "", "_currentPassword": "", "_passwordCode": ""}
            ),
            ServerSentEventGenerator.patch_elements(
                fragment(request, "password_set.html", user=user)
            ),
            _password_proof(request, user),
            _notice(request, message),
        ]
    )


@post("/set-password/send-code", status_code=200)
async def send_password_code(
    request: Request[Any, Any, Any], db_session: NamedDependency[AsyncSession]
) -> DatastarResponse:
    user = await find_current_user(request, db_session)
    if user is None:
        return DatastarResponse(redirect("/"))
    again = (await read_signals_dict(request)).get("again")
    if not isinstance(again, bool):
        return _dialog_error(request, "set-password", "error")
    try:
        code = await AccountService(db_session, clock_of(request)).request_code(user.address)
    except SignInRefusedError as refused:
        key = {"too-many": "signIn.tooMany"}.get(refused.reason, "error")
        return _dialog_error(request, "set-password", key, email=user.address)
    return DatastarResponse(
        [
            _password_proof(request, user, code_sent=True, resent=again),
            ServerSentEventGenerator.patch_elements(
                fragment(request, "form_error.html", message="", error_id="set-password-error")
            ),
            _focus("#set-password-proof input"),
        ],
        background=_code_email(request, user.address, code),
    )


def _form_error(request: Request[Any, Any, Any], key: str, **values: object) -> DatastarResponse:
    message = translate(interface_language(request), key, **values)
    return DatastarResponse(
        ServerSentEventGenerator.patch_elements(
            fragment(request, "form_error.html", message=message)
        )
    )
