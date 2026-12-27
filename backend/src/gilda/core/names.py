from collections.abc import Collection

from gilda.core.schemas import NAME_ENDS, NAME_MAX


def same_name(first: str, second: str) -> bool:
    """Whether two names are the same: equal ignoring case."""
    return first.casefold() == second.casefold()


def free_name(name: str, taken: Collection[str]) -> str:
    """`name` when none of `taken` is the same, else cut to fit and trimmed, followed by `-<n>`,
    for the smallest `n` from 2 that gives a name none of `taken` is the same as."""
    candidate = name
    number = 1
    while any(same_name(candidate, other) for other in taken):
        number += 1
        suffix = f"-{number}"
        candidate = name[: NAME_MAX - len(suffix)].strip(NAME_ENDS) + suffix
    return candidate
