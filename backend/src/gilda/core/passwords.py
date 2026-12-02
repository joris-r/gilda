"""The common passwords, which no user may choose."""

from functools import cache
from pathlib import Path

_LIST = Path(__file__).parent / "common_passwords.txt"


@cache
def _common() -> frozenset[str]:
    return frozenset(line.casefold() for line in _LIST.read_text(encoding="utf-8").splitlines())


def is_common(password: str) -> bool:
    """Whether the password, ignoring case, is one of the common passwords."""
    return password.casefold() in _common()
