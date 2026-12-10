import asyncio
import logging
import os
import secrets
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal, cast
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from litestar.exceptions import (
    ClientException,
    NotAuthorizedException,
    NotFoundException,
    PermissionDeniedException,
    ServiceUnavailableException,
)
from litestar.status_codes import HTTP_409_CONFLICT
from sqlalchemy import delete, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from gilda.clock import Clock
from gilda.core.models import (
    Association,
    Membership,
    PasswordFailure,
    Role,
    SignInCode,
    SignInCodeSend,
    User,
    UserSession,
)
from gilda.core.names import is_variant, same_name, settle_member_name
from gilda.core.repositories import (
    AccessLinkRepository,
    AssociationRepository,
    MembershipRepository,
    PasswordFailureRepository,
    SignInCodeRepository,
    SignInCodeSendRepository,
    UserRepository,
)
from gilda.core.schemas import PASSWORD_MAX, AssociationDetail, AssociationRead, MemberRead
from gilda.mailer import (
    EmailNotSentError,
    Language,
    send_invitation_email,
    send_sign_in_code_email,
)
from gilda.web.ordering import name_key

_logger = logging.getLogger(__name__)
_hasher = PasswordHasher()
CODE_LIFETIME = timedelta(minutes=30)
CODE_WRONG_TRIES = 5
CODES_PER_HOUR = 5
PASSWORD_FAILURES = 10
PASSWORD_PAUSE = timedelta(minutes=15)

LookUp = Literal["password", "no-password", "open", "not-invited"]
"""What an email is on Sign in: an account with a password, one without, or none, which it may
create or not."""


class SignInPausedError(Exception):
    """Sign in refused: too many wrong passwords for the email lately."""


class SignInRefusedError(Exception):
    """Sign in by code, or the sending of a code, refused; `reason` names the case."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class PasswordRefusedError(Exception):
    """Set password refused; `reason` names the case: no-proof, paused, wrong-password, invalid
    or wrong-code."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass
class PasswordProof:
    """What proves, to Set password, that the user of a session is its own."""

    granted: bool
    """Whether the session may set a password without proof: just opened by a code."""
    current_password: str | None = None
    code: str | None = None


@dataclass
class SignedInByCode:
    user: User
    first: bool
    """Whether this is the user's first sign-in."""
    has_password: bool


def is_superuser_email(email: str) -> bool:
    superuser_email = os.environ.get("SUPERUSER_EMAIL")
    return superuser_email is not None and superuser_email.lower() == email.lower()


def invitation_only() -> bool:
    return os.environ.get("INVITATION_ONLY") == "true"


class AlreadyMemberError(ClientException):
    """The user added is a member already, under `name`."""

    status_code = HTTP_409_CONFLICT

    def __init__(self, name: str) -> None:
        super().__init__(f"{name} is already a member.")
        self.name = name


class ConflictException(ClientException):
    status_code = HTTP_409_CONFLICT


class DisplayNameTakenError(ConflictException):
    """/core/operations/change-display-name/taken: `association` is the name of the first
    association, by name, that refuses."""

    def __init__(self, association: str) -> None:
        super().__init__("This name is taken.")
        self.association = association


# What another domain does when a user's membership of an association ends (R28).
MembershipEndHook = Callable[[AsyncSession, Association, UUID], Awaitable[None]]


async def end_membership(
    db_session: AsyncSession, membership: Membership, hooks: Sequence[MembershipEndHook]
) -> None:
    for hook in hooks:
        await hook(db_session, membership.association, membership.user_id)
    await MembershipRepository(session=db_session).delete(membership.id)


def member_read(membership: Membership) -> MemberRead:
    user = membership.user
    return MemberRead(
        user_id=user.id,
        name=membership.member_name,
        email=user.address,
        email_verified=user.email_verified,
        role=cast(Role, membership.role),
    )


class AccountService:
    def __init__(self, db_session: AsyncSession, clock: Clock) -> None:
        self.db_session = db_session
        self.clock = clock
        self.users = UserRepository(session=db_session)
        self.codes = SignInCodeRepository(session=db_session)
        self.code_sends = SignInCodeSendRepository(session=db_session)
        self.access_links = AccessLinkRepository(session=db_session)
        self.password_failures = PasswordFailureRepository(session=db_session)

    async def find_by_email(self, email: str) -> User | None:
        return await self.users.get_one_or_none(email=email.lower())

    async def look_up(self, email: str) -> LookUp:
        user = await self.find_by_email(email)
        if user is not None:
            return "password" if user.has_account else "no-password"
        if invitation_only() and not is_superuser_email(email):
            return "not-invited"
        return "open"

    async def purge(self) -> None:
        """Deletes the rows past their use; the caller commits."""
        now = self.clock.now()
        await self.codes.delete_where(SignInCode.expires_at <= now)
        await self.code_sends.delete_where(SignInCodeSend.sent_at <= now - timedelta(hours=1))
        await self.password_failures.delete_where(PasswordFailure.at <= now - PASSWORD_PAUSE)
        # Stored sessions expire on the system's time, not on the application's clock.
        await self.db_session.execute(delete(UserSession).where(UserSession.is_expired))

    async def request_code(self, email: str, language: Language) -> None:
        """Sends a new sign-in code to `email`; raises SignInRefusedError when refused, having
        stored nothing."""
        address = email.lower()
        # Requests for one email run one after the other, so that they count each other's sends.
        await self.db_session.execute(
            text("SELECT pg_advisory_xact_lock(hashtext(:email))"), {"email": address}
        )
        if await self.look_up(address) == "not-invited":
            raise SignInRefusedError("not-invited")
        now = self.clock.now()
        recent = await self.code_sends.count(
            SignInCodeSend.email == address, SignInCodeSend.sent_at > now - timedelta(hours=1)
        )
        if recent >= CODES_PER_HOUR:
            raise SignInRefusedError("too-many")
        code = f"{secrets.randbelow(10**6):06d}"
        try:
            send_sign_in_code_email(email, code, language)
        except EmailNotSentError as error:
            _logger.exception("Sending a sign-in code failed")
            raise SignInRefusedError("not-sent") from error
        await self.codes.delete_where(email=address)
        await self.codes.add(
            SignInCode(email=address, code=code, expires_at=now + CODE_LIFETIME, wrong_tries=0)
        )
        await self.code_sends.delete_where(
            SignInCodeSend.email == address, SignInCodeSend.sent_at <= now - timedelta(hours=1)
        )
        await self.code_sends.add(SignInCodeSend(email=address, sent_at=now))

    async def sign_in_by_code(
        self, email: str, code: str, display_name: str | None
    ) -> SignedInByCode:
        """Checks the code of `email`, creating its user if none; raises SignInRefusedError when
        refused. A wrong code counts a wrong try, which the caller commits."""
        address = email.lower()
        record = await self._check_code(address, code)
        user = await self.find_by_email(address)
        first = user is None or user.email_verified_at is None
        if user is None:
            if await self.look_up(address) == "not-invited":
                raise SignInRefusedError("not-invited")
            if not display_name:
                raise SignInRefusedError("no-name")
            user = await self.users.add(
                User(display_name=display_name, email=address, email_verified_at=self.clock.now())
            )
        elif user.email_verified_at is None:
            user.email_verified_at = self.clock.now()
            user = await self.users.update(user)
        await self.codes.delete(record.id)
        return SignedInByCode(user=user, first=first, has_password=user.has_account)

    async def _check_code(self, address: str, code: str) -> SignInCode:
        """The SignInCode of `address`, when `code` is its code; raises SignInRefusedError
        "invalid" or "wrong" otherwise. A wrong code counts a wrong try, which the caller
        commits."""
        # Tries of one code run one after the other, so that each counts and it is used once.
        record = await self.db_session.scalar(
            select(SignInCode).where(SignInCode.email == address).with_for_update()
        )
        if (
            record is None
            or record.expires_at <= self.clock.now()
            or record.wrong_tries >= CODE_WRONG_TRIES
        ):
            raise SignInRefusedError("invalid")
        if not secrets.compare_digest(record.code.encode(), code.encode()):
            record.wrong_tries += 1
            await self.codes.update(record)
            raise SignInRefusedError("wrong")
        return record

    async def authenticate(self, email: str, password: str) -> User:
        """The user with `email` and `password`; raises SignInPausedError after too many wrong
        passwords for them lately, NotAuthorizedException otherwise. A wrong password is stored
        as a PasswordFailure."""
        found = await self.find_by_email(email)
        if found is None:
            raise NotAuthorizedException("Wrong email or password.")
        # Tries for one user run one after the other, so that they count each other's failures;
        # the user is read again under the lock, as a concurrent operation may have changed them.
        user = await self._lock(found.id)
        if user.password_hash is None:
            raise NotAuthorizedException("Wrong email or password.")
        await self._check_password(user, user.password_hash, password, count_long=False)
        return user

    async def _check_password(
        self, user: User, password_hash: str, password: str, count_long: bool = True
    ) -> None:
        """Raises SignInPausedError after too many wrong passwords for the user lately, and
        NotAuthorizedException when `password` is not theirs, storing a PasswordFailure, which
        the caller commits; a password longer than PASSWORD_MAX is wrong without being hashed, and
        with `count_long` false, it stores no PasswordFailure. The caller holds the user's
        lock."""
        now = self.clock.now()
        recent = await self.password_failures.count(
            PasswordFailure.user_id == user.id, PasswordFailure.at > now - PASSWORD_PAUSE
        )
        if recent >= PASSWORD_FAILURES:
            raise SignInPausedError
        oversized = len(password) > PASSWORD_MAX
        if oversized and not count_long:
            raise NotAuthorizedException("Wrong email or password.")
        try:
            if oversized:
                # No password is that long: it is wrong, without being hashed.
                raise VerificationError
            await asyncio.to_thread(_hasher.verify, password_hash, password)
        except VerificationError as error:
            await self.password_failures.delete_where(
                PasswordFailure.user_id == user.id, PasswordFailure.at <= now - PASSWORD_PAUSE
            )
            await self.password_failures.add(PasswordFailure(user_id=user.id, at=now))
            raise NotAuthorizedException("Wrong email or password.") from error

    async def _lock(self, user_id: UUID) -> User:
        """The user, read again and locked until the end of the request's transaction."""
        statement = (
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self.db_session.execute(statement)).scalar_one()

    async def get(self, user_id: UUID) -> User | None:
        return await self.users.get_one_or_none(id=user_id)

    async def get_active(self, user_id: UUID) -> User | None:
        """The user, unless their account is deleted: its sessions no longer authenticate."""
        user = await self.get(user_id)
        return None if user is None or user.deleted_at is not None else user

    async def delete_account(self, user: User, hooks: Sequence[MembershipEndHook]) -> None:
        # After any Sign in of the user in progress, whose wrong password it then deletes.
        user = await self._lock(user.id)
        memberships = MembershipRepository(session=self.db_session)
        for membership in await memberships.list(user_id=user.id):
            if membership.role == "manager":
                await promote_if_last_manager(memberships, membership)
            await end_membership(self.db_session, membership, hooks)
        if user.email is not None:
            await self.codes.delete_where(email=user.email)
            await self.code_sends.delete_where(email=user.email)
        await self.password_failures.delete_where(user_id=user.id)
        await self.access_links.delete_where(user_id=user.id)
        user.email = None
        user.password_hash = None
        user.deleted_at = self.clock.now()
        await self.users.update(user)

    async def set_password(
        self,
        user: User,
        password: str,
        kept_session_id: str,
        proof: PasswordProof,
    ) -> User:
        """Sets the user's password, and signs out their sessions but `kept_session_id`; returns
        the user. Unless `proof.granted`, it needs the current password of a user with one, or
        the code sent to the email of a user without one; raises PasswordRefusedError when
        refused. A wrong password or code counts, which the caller commits."""
        # After any Sign in or Set password of the user in progress, whose failures it counts.
        user = await self._lock(user.id)
        if not proof.granted:
            await self._prove(user, proof)
        user.password_hash = await asyncio.to_thread(_hasher.hash, password)
        await self.users.update(user)
        await self.users.delete_other_sessions(user.id, kept_session_id)
        return user

    async def _prove(self, user: User, proof: PasswordProof) -> None:
        """Checks the proof of a session without a grant; raises PasswordRefusedError."""
        if user.password_hash is not None:
            if proof.current_password is None:
                raise PasswordRefusedError("no-proof")
            try:
                await self._check_password(user, user.password_hash, proof.current_password)
            except SignInPausedError as paused:
                raise PasswordRefusedError("paused") from paused
            except NotAuthorizedException as wrong:
                raise PasswordRefusedError("wrong-password") from wrong
            return
        if proof.code is None or user.email is None:
            raise PasswordRefusedError("no-proof")
        try:
            record = await self._check_code(user.email, proof.code)
        except SignInRefusedError as refused:
            reason = "invalid" if refused.reason == "invalid" else "wrong-code"
            raise PasswordRefusedError(reason) from refused
        await self.codes.delete(record.id)

    async def look_up_access_link(self, token: str) -> str | None:
        """The email of the user of the AccessLink with `token`, sent before sign-in codes."""
        link = await self.access_links.get_one_or_none(token=token)
        if link is None:
            return None
        user = await self.get(link.user_id)
        return None if user is None else user.email


async def promote_if_last_manager(memberships: MembershipRepository, leaving: Membership) -> None:
    """R30: when the only manager leaves, every remaining member becomes a manager."""
    others = [
        m
        for m in await memberships.list(association_id=leaving.association_id)
        if m.id != leaving.id
    ]
    if any(m.role == "manager" for m in others):
        return
    for member in others:
        member.role = "manager"
        await memberships.update(member)


def association_read(association: Association) -> AssociationRead:
    return AssociationRead(
        id=association.id, name=association.name, slug=association.slug, role="manager"
    )


class AssociationService:
    def __init__(self, db_session: AsyncSession) -> None:
        self.db_session = db_session
        self.users = UserRepository(session=db_session)
        self.associations = AssociationRepository(session=db_session)
        self.memberships = MembershipRepository(session=db_session)

    async def _serialize(
        self, *, associations: Sequence[UUID], users: Sequence[UUID], emails: Sequence[str] = ()
    ) -> None:
        """/core/operations/general/one-at-a-time: waits for the transactions that concern the
        same associations, users or emails, then reads the state they left. Locks are taken
        emails first, then users, then associations, each sorted, so that two requests never
        wait for each other."""
        keys = [
            *sorted(f"1:{e}" for e in emails),
            *sorted(f"2:{i}" for i in users),
            *sorted(f"3:{i}" for i in associations),
        ]
        for key in keys:
            await self.db_session.execute(
                text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": key}
            )

    async def _members_of(self, association_id: UUID) -> Sequence[Membership]:
        """The memberships of the association as the database holds them now, not as this
        session loaded them before it waited."""
        return await self.memberships.list(
            association_id=association_id, execution_options={"populate_existing": True}
        )

    async def create(self, user: User, name: str, slug: str) -> AssociationRead:
        await self._check_slug_is_free(slug)
        association = await self.associations.add(Association(name=name, slug=slug))
        await self.memberships.add(
            Membership(user_id=user.id, association_id=association.id, role="manager")
        )
        return association_read(association)

    async def _find_by_ref(self, ref: str) -> Association | None:
        """The association whose id or, failing that, whose slug is `ref`: actions carry the id,
        so that they survive a change of slug, and screens' URLs carry the slug."""
        try:
            by_id = await self.associations.get_one_or_none(id=UUID(ref))
        except ValueError:
            by_id = None
        if by_id is not None:
            return by_id
        return await self.associations.get_one_or_none(slug=ref)

    async def detail_by_ref(self, user: User, ref: str) -> AssociationDetail:
        association = await self._find_by_ref(ref)
        if association is None:
            raise NotFoundException("Association not found.")
        return await self.detail(user, association.id)

    async def current_slug(self, ref: str) -> str:
        """The slug of the association `ref` stands for now, or `ref` itself when none exists."""
        association = await self._find_by_ref(ref)
        return association.slug if association else ref

    async def detail(self, user: User, association_id: UUID) -> AssociationDetail:
        own = await self._membership_of(user, association_id)
        members = await self.memberships.list(association_id=association_id)
        return AssociationDetail(
            id=own.association.id,
            name=own.association.name,
            slug=own.association.slug,
            timezone=own.association.timezone,
            role=cast(Role, own.role),
            members=[member_read(m) for m in members],
            user_id=own.user_id,
            display_name=own.user.display_name,
        )

    async def rename(self, manager: User, association_id: UUID, name: str) -> AssociationRead:
        own = await self._manager_of(manager, association_id)
        own.association.name = name
        return association_read(await self.associations.update(own.association))

    async def change_identifier(
        self, manager: User, association_id: UUID, slug: str
    ) -> AssociationRead:
        own = await self._manager_of(manager, association_id)
        if slug != own.association.slug:
            await self._check_slug_is_free(slug)
        own.association.slug = slug
        return association_read(await self.associations.update(own.association))

    async def _check_slug_is_free(self, slug: str) -> None:
        # `new` would hide the association behind the New association screen's URL.
        if slug == "new" or await self.associations.exists(slug=slug):
            raise ConflictException("This association identifier is already taken.")

    async def delete(self, manager: User, association_id: UUID) -> None:
        await self._manager_of(manager, association_id)
        # What the association holds goes with it, by the foreign keys' ON DELETE CASCADE.
        await self.associations.delete(association_id)

    async def add_member(
        self, manager: User, association_id: UUID, display_name: str, email: str, role: Role
    ) -> MemberRead:
        await self._manager_of(manager, association_id)
        address = email.lower()
        user = await self.users.get_one_or_none(email=address)
        await self._serialize(
            associations=[association_id],
            users=[user.id] if user is not None else [],
            emails=[address],
        )
        user = await self.users.get_one_or_none(
            email=address, execution_options={"populate_existing": True}
        )
        if user is None:
            user = await self.users.add(
                User(display_name=display_name, email=address, password_hash=None)
            )
        else:
            existing = await self.memberships.get_one_or_none(
                user_id=user.id, association_id=association_id
            )
            if existing is not None:
                raise AlreadyMemberError(existing.member_name)
        membership = await self.memberships.add(
            Membership(
                user_id=user.id,
                association_id=association_id,
                role=role,
                local_name=None if display_name == user.display_name else display_name,
            ),
            auto_refresh=True,
        )
        members = await self._members_of(association_id)
        settle_member_name(members, next(m for m in members if m.id == membership.id))
        await self.db_session.flush()
        return member_read(membership)

    async def set_local_name(
        self, user: User, association_id: UUID, local_name: str | None
    ) -> None:
        """/core/operations/set-local-name: `local_name` is already trimmed."""
        own = await self._membership_of(user, association_id)
        await self._serialize(associations=[association_id], users=[user.id])
        await self.db_session.refresh(user)
        await self.db_session.refresh(own)
        new_name = local_name or user.display_name
        if new_name == own.member_name:
            return
        members = await self._members_of(association_id)
        others = [m for m in members if m.id != own.id]
        if not same_name(new_name, own.member_name) and any(
            same_name(m.member_name, new_name) or is_variant(new_name, m.user.display_name)
            for m in others
        ):
            raise ConflictException("This name is taken.")
        own.local_name = None if new_name == user.display_name else new_name
        await self.db_session.flush()

    async def _memberships_serialized(self, user: User) -> Sequence[Membership]:
        """The user's memberships, once the transactions concerning the user and these
        associations are done; one that joined meanwhile is waited for too."""
        locked: set[UUID] = set()
        first = True
        while True:
            own = await self.memberships.list(
                user_id=user.id, execution_options={"populate_existing": True}
            )
            wanted = {m.association_id for m in own} - locked
            if not wanted and not first:
                await self.db_session.refresh(user)
                return own
            await self._serialize(associations=sorted(wanted), users=[user.id] if first else [])
            locked |= wanted
            first = False

    async def change_display_name(self, user: User, display_name: str) -> None:
        """/core/operations/change-display-name: `display_name` is already trimmed."""
        own = await self._memberships_serialized(user)
        if display_name == user.display_name:
            return
        refusing: list[str] = []
        for membership in own:
            if membership.local_name is not None:
                continue
            members = await self._members_of(membership.association_id)
            if any(
                m.id != membership.id
                and (
                    same_name(m.member_name, display_name)
                    or is_variant(display_name, m.user.display_name)
                )
                for m in members
            ):
                refusing.append(membership.association.name)
        if refusing:
            raise DisplayNameTakenError(min(refusing, key=name_key))
        user.display_name = display_name
        for membership in own:
            if membership.local_name == display_name:
                membership.local_name = None
        await self.db_session.flush()

    async def change_role(
        self, manager: User, association_id: UUID, user_id: UUID, role: Role
    ) -> MemberRead:
        await self._manager_of(manager, association_id)
        membership = await self.memberships.get_one_or_none(
            user_id=user_id, association_id=association_id
        )
        if membership is None:
            raise NotFoundException("Not a member of this association.")
        if membership.role == "manager" and role == "volunteer":
            managers = await self.memberships.count(association_id=association_id, role="manager")
            if managers == 1:
                raise ConflictException("An association keeps at least one manager.")
        membership.role = role
        return member_read(await self.memberships.update(membership))

    async def send_invitation(
        self, manager: User, association_id: UUID, user_id: UUID, language: Language
    ) -> None:
        await self._manager_of(manager, association_id)
        membership = await self.memberships.get_one_or_none(
            user_id=user_id, association_id=association_id
        )
        if membership is None:
            raise NotFoundException("Not a member of this association.")
        association = membership.association
        try:
            send_invitation_email(
                membership.user.address, association.name, association.slug, language
            )
        except EmailNotSentError as error:
            raise ServiceUnavailableException(
                "The invitation could not be sent. Try again later."
            ) from error

    async def remove_member(
        self,
        manager: User,
        association_id: UUID,
        user_id: UUID,
        hooks: Sequence[MembershipEndHook],
    ) -> None:
        await self._manager_of(manager, association_id)
        membership = await self.memberships.get_one_or_none(
            user_id=user_id, association_id=association_id
        )
        if membership is None:
            raise NotFoundException("Not a member of this association.")
        if membership.role == "manager":
            managers = await self.memberships.count(association_id=association_id, role="manager")
            if managers == 1:
                raise ConflictException("An association keeps at least one manager.")
        await end_membership(self.db_session, membership, hooks)

    async def _membership_of(self, user: User, association_id: UUID) -> Membership:
        membership = await self.memberships.get_one_or_none(
            user_id=user.id, association_id=association_id
        )
        if membership is None:
            raise NotFoundException("Association not found.")
        return membership

    async def _manager_of(self, user: User, association_id: UUID) -> Membership:
        membership = await self._membership_of(user, association_id)
        if membership.role != "manager":
            raise PermissionDeniedException("Only managers can do this.")
        return membership
