import re
from collections.abc import Sequence

from gilda.core.models import Membership
from gilda.core.schemas import NAME_ENDS, NAME_MAX


def same_name(first: str, second: str) -> bool:
    """Whether two names are the same: equal ignoring case."""
    return first.casefold() == second.casefold()


def is_variant(name: str, of: str) -> bool:
    """Whether `name` is a variant of `of`: the same, alone or followed by `-` and digits."""
    return re.fullmatch(re.escape(of.casefold()) + r"(-[0-9]+)?", name.casefold()) is not None


def _free_name(base: str, members: Sequence[Membership]) -> str:
    """`base`, cut to fit and trimmed, followed by `-<n>`, for the smallest `n` from 1 such that
    no member has a member name the same as the result."""
    number = 1
    while True:
        suffix = f"-{number}"
        candidate = base[: NAME_MAX - len(suffix)].strip(NAME_ENDS) + suffix
        if not any(same_name(m.member_name, candidate) for m in members):
            return candidate
        number += 1


def settle_member_name(members: Sequence[Membership], member: Membership) -> None:
    """/core/operations/general/suffixes: `members` are all the members of the association,
    `member` among them; sets the local names that tell them apart."""
    others = [m for m in members if m is not member]
    name = member.member_name
    sharing = [m for m in others if same_name(m.member_name, name)]
    close = any(
        same_name(m.user.display_name, name) and is_variant(m.member_name, m.user.display_name)
        for m in others
    )
    if not sharing and not close:
        return
    for each in [*sharing, member]:
        each.local_name = _free_name(each.member_name, members)
