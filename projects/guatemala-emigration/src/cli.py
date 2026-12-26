"""Shared by the command lines: count the arguments and say which ones are expected."""

from collections.abc import Sequence


def arguments(argv: Sequence[str], names: str) -> list[str]:
    """Return the arguments as a list; refuse a count other than that of the space-separated names."""
    expected = len(names.split())
    if len(argv) != expected:
        raise ValueError(f"expected {expected} arguments: {names}; got {len(argv)}")
    return list(argv)
