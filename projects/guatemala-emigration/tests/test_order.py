"""No test leaves a study script loaded for the next one: scripts of docs/checks share file names (2026-12-29)."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAIR = ["tests/test_check_guards.py", "tests/test_study_checks.py"]


@pytest.mark.parametrize("files", [PAIR, PAIR[::-1]], ids=["guards_first", "guards_last"])
def test_the_two_files_that_load_study_scripts_pass_in_either_order(files: list[str]) -> None:
    """A script that imports `run` inside a function left it loaded, and the next file got the wrong `run`."""
    done = subprocess.run(  # noqa: S603 - our own tests
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *files],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout[-3000:]
    assert " passed" in done.stdout
