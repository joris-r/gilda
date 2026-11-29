from uuid import UUID

from advanced_alchemy.repository import SQLAlchemyAsyncRepository
from sqlalchemy import delete, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession

from gilda.core.models import (
    SESSION_USER_KEY,
    AccessLink,
    Association,
    Membership,
    PasswordFailure,
    SignInCode,
    SignInCodeSend,
    User,
    UserSession,
)


class UserRepository(SQLAlchemyAsyncRepository[User]):
    model_type = User

    async def delete_other_sessions(self, user_id: UUID, kept_session_id: str) -> None:
        """Deletes the user's sessions but `kept_session_id`, committed at once on a connection
        of its own: the session backend stores a request's session on its own connection before
        the request commits, and would wait on a row the request's transaction deleted."""
        of_user = func.convert_from(UserSession.data, "UTF8").cast(JSONB)
        statement = delete(UserSession).where(
            of_user[SESSION_USER_KEY].astext == str(user_id),
            UserSession.session_id != kept_session_id,
        )
        async with AsyncSession(self.session.bind) as own:
            await own.execute(statement)
            await own.commit()


class SignInCodeRepository(SQLAlchemyAsyncRepository[SignInCode]):
    model_type = SignInCode


class SignInCodeSendRepository(SQLAlchemyAsyncRepository[SignInCodeSend]):
    model_type = SignInCodeSend


class PasswordFailureRepository(SQLAlchemyAsyncRepository[PasswordFailure]):
    model_type = PasswordFailure


class AccessLinkRepository(SQLAlchemyAsyncRepository[AccessLink]):
    model_type = AccessLink


class AssociationRepository(SQLAlchemyAsyncRepository[Association]):
    model_type = Association


class MembershipRepository(SQLAlchemyAsyncRepository[Membership]):
    model_type = Membership
