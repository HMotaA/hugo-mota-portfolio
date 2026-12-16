"""Guard: every source file ends with exactly one newline (ruff checks only Python; R files had no check)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_src_files_end_with_newline() -> None:
    """Every non-empty .py and .R file in src/ ends with a newline and no blank last line."""
    for f in sorted([*(ROOT / "src").glob("*.py"), *(ROOT / "src").glob("*.R")]):
        data = f.read_bytes()
        assert not data or (data.endswith(b"\n") and not data.endswith(b"\n\n")), f.name
