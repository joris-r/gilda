from typing import Annotated
from uuid import UUID

import msgspec

from gilda.core.models import Role

NonEmpty = Annotated[str, msgspec.Meta(min_length=1)]
Email = Annotated[str, msgspec.Meta(pattern=r"^[^@\s]+@[^@\s]+$", max_length=320)]
Password = Annotated[str, msgspec.Meta(min_length=8)]
PASSWORD_MAX = 128
EMAIL_MAX = 320
NAME_MAX = 100
LINE_BREAKS = "\n\x0b\x0c\r\x85\u2028\u2029"
Slug = Annotated[str, msgspec.Meta(pattern=r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?\Z", max_length=50)]

NAME_ENDS = (
    "\t\n\x0b\x0c\r \x85\xa0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009"
    "\u200a\u2028\u2029\u202f\u205f\u3000"
    "\u200b\u200c\u200d\u2060\ufeff"
)
"""What a name loses at its ends before it is stored: the blank characters, the Unicode
White_Space ones and the invisible format ones. The templates' `[^...]` tests of a name hold the
same set."""


def given_name(value: object) -> str | None:
    """The name or display name `value` as it is stored, or None when it is not a string or is
    blank, longer than NAME_MAX or holds a line break."""
    if not isinstance(value, str):
        return None
    trimmed = value.strip(NAME_ENDS)
    if not 0 < len(trimmed) <= NAME_MAX or any(c in LINE_BREAKS for c in trimmed):
        return None
    return trimmed


class AssociationRead(msgspec.Struct):
    id: UUID
    name: str
    slug: str
    role: Role


class MemberCreate(msgspec.Struct):
    display_name: NonEmpty
    email: Email
    role: Role


class MemberUpdate(msgspec.Struct):
    role: Role


class MemberRead(msgspec.Struct):
    user_id: UUID
    name: str
    """The member name."""
    email: str
    email_verified: bool
    role: Role


class AssociationDetail(msgspec.Struct):
    id: UUID
    name: str
    slug: str
    timezone: str
    role: Role
    members: list[MemberRead]
    user_id: UUID
    """The user who asks."""
    display_name: str
    """The display name of that user."""
