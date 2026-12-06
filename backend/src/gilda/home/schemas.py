from dataclasses import dataclass
from datetime import date, timedelta
from uuid import UUID

from gilda.core.models import Role
from gilda.planning.schemas import PlanningPeriodSummary, RegistrationRead

SOON = timedelta(days=6)
"""How far after today a registration still comes first, before "Later"."""


@dataclass
class HomeRegistration:
    """A registration as the summary shows it."""

    registration: RegistrationRead
    obsolete: bool
    away: bool = False
    """An upcoming registration that one of the user's absences covers."""


@dataclass
class HomeAssociation:
    """An association as My associations lists it."""

    id: UUID
    name: str
    slug: str
    role: Role
    horizon: date
    upcoming: list[RegistrationRead]
    planning_period: PlanningPeriodSummary | None
    reminds: bool
    soon: list[HomeRegistration]
    """The obsolete and upcoming registrations of the next 7 days, by date, then start."""
    later: list[HomeRegistration]
    """The obsolete and upcoming registrations after them, by date, then start."""
