"""Shared by the command lines: count the arguments, say which ones are expected and which files are missing."""

from collections.abc import Sequence
from pathlib import Path

WHERE = (
    "The 2018 census files, what is made from them and the file with the test departments are not in the repository: "
    "docs/REPRODUCE.md says where INE offers the census, which hashes to expect and what runs without it."
)


def arguments(argv: Sequence[str], names: str) -> list[str]:
    """Return the arguments as a list; refuse a count other than that of the space-separated names."""
    expected = len(names.split())
    if len(argv) != expected:
        raise ValueError(f"expected {expected} arguments: {names}; got {len(argv)}")
    return list(argv)


def need(*paths: str | Path) -> None:
    """Stop with a plain message, not a traceback, when a file that a clone does not have is missing."""
    missing = [str(p) for p in paths if not Path(p).is_file()]
    if missing:
        raise SystemExit(f"file not found: {', '.join(missing)}. {WHERE}")
