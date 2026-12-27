from datetime import datetime
from typing import Any
from uuid import UUID

from advanced_alchemy.repository import SQLAlchemyAsyncRepository
from sqlalchemy import ColumnElement, DateTime, and_, delete, func, or_, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession

from gilda.core.models import (
    CREATED_AT_KEY,
    SESSION_USER_KEY,
    SHARED_KEY,
    SHARED_LIFETIME,
    Association,
    Membership,
    PasswordFailure,
    SignInCode,
    SignInCodeSend,
    User,
    UserSession,
)


def _session_text(key: str) -> ColumnElement[Any]:
    """The value of `key` in a stored session's data, as text."""
    text: ColumnElement[Any] = func.convert_from(UserSession.data, "UTF8").cast(JSONB)[key].astext
    return text


class UserRepository(SQLAlchemyAsyncRepository[User]):
    model_type = User

    async def delete_other_sessions(self, user_id: UUID, kept_session_id: str) -> None:
        """Deletes the user's sessions but `kept_session_id`, committed at once on a connection
        of its own: the session backend stores a request's session on its own connection before
        the request commits, and would wait on a row the request's transaction deleted."""
        statement = delete(UserSession).where(
            _session_text(SESSION_USER_KEY) == str(user_id),
            UserSession.session_id != kept_session_id,
        )
        async with AsyncSession(self.session.bind) as own:
            await own.execute(statement)
            await own.commit()

    async def keep_session(self, session_id: str) -> bool:
        """Whether the session is still stored; if so, it stays until the request's transaction
        ends, though its data may change."""
        statement = (
            select(UserSession.id)
            .where(UserSession.session_id == session_id)
            .with_for_update(read=True, key_share=True)
        )
        return await self.session.scalar(statement) is not None

    async def delete_ended_sessions(self, now: datetime) -> None:
        """Deletes the sessions unused for too long, on the system's time as they are stored, and
        the shared ones opened SHARED_LIFETIME or more before `now`."""
        opened_at = _session_text(CREATED_AT_KEY).cast(DateTime(timezone=True))
        shared_ended = and_(_session_text(SHARED_KEY) == "true", opened_at <= now - SHARED_LIFETIME)
        await self.session.execute(
            delete(UserSession)
            .where(or_(UserSession.is_expired, shared_ended))
            .execution_options(synchronize_session=False)
        )


class SignInCodeRepository(SQLAlchemyAsyncRepository[SignInCode]):
    model_type = SignInCode


class SignInCodeSendRepository(SQLAlchemyAsyncRepository[SignInCodeSend]):
    model_type = SignInCodeSend


class PasswordFailureRepository(SQLAlchemyAsyncRepository[PasswordFailure]):
    model_type = PasswordFailure


class AssociationRepository(SQLAlchemyAsyncRepository[Association]):
    model_type = Association


class MembershipRepository(SQLAlchemyAsyncRepository[Membership]):
    model_type = Membership
