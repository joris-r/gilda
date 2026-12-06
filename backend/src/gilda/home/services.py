from typing import cast
from uuid import UUID

from litestar.exceptions import NotFoundException
from sqlalchemy.ext.asyncio import AsyncSession

from gilda.clock import Clock
from gilda.core.models import Role, User
from gilda.core.repositories import MembershipRepository
from gilda.home.schemas import SOON, HomeAssociation, HomeRegistration
from gilda.planning.services import PlanningService


class HomeService:
    """Gathers what each domain shows of an association on My associations."""

    def __init__(self, db_session: AsyncSession, clock: Clock) -> None:
        self.memberships = MembershipRepository(session=db_session)
        self.planning = PlanningService(db_session, clock)

    async def list_for(self, user: User) -> list[HomeAssociation]:
        associations = []
        for membership in await self.memberships.list(user_id=user.id):
            planning = await self.planning.summary(user, membership.association)
            shown = sorted(
                [HomeRegistration(r, obsolete=True) for r in planning.obsolete]
                + [
                    HomeRegistration(
                        r,
                        obsolete=False,
                        away=any(a.first <= r.date <= a.last for a in planning.absences),
                    )
                    for r in planning.upcoming
                ],
                key=lambda h: (h.registration.date, h.registration.start),
            )
            last_soon = planning.today + SOON
            associations.append(
                HomeAssociation(
                    id=membership.association.id,
                    name=membership.association.name,
                    slug=membership.association.slug,
                    role=cast(Role, membership.role),
                    horizon=planning.horizon,
                    upcoming=planning.upcoming,
                    planning_period=planning.planning_period,
                    reminds=planning.reminds,
                    soon=[h for h in shown if h.registration.date <= last_soon],
                    later=[h for h in shown if h.registration.date > last_soon],
                )
            )
        return associations

    async def one_for(self, user: User, association_id: UUID) -> HomeAssociation:
        """The association of `user` with this id, as `list_for` gives it."""
        found = [a for a in await self.list_for(user) if a.id == association_id]
        if not found:
            raise NotFoundException("Association not found.")
        return found[0]
