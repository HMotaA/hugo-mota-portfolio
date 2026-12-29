"""A fit that leaves out one department carries no coefficient beside that department's code."""

import csv
import re
from pathlib import Path

FITS = Path("docs/checks/fit-audit/fits.csv")
CODE = re.compile(r"P4-[a-z]+-\d+$")
MOVED = re.compile(r"-?\d+\.\d+ -> -?\d+\.\d+")


def leaks(rows: list[dict[str, str]]) -> list[str]:
    """Return the fits of Part 4 whose name ends in a department code and whose note gives a coefficient."""
    return [r["fit_id"] for r in rows if CODE.match(r["fit_id"]) and MOVED.search(r["note"])]


def test_no_coefficient_beside_a_department_code() -> None:
    """The published table has such fits, and none gives a coefficient."""
    rows = list(csv.DictReader(FITS.read_text(encoding="utf-8").splitlines()))
    assert sum(bool(CODE.match(r["fit_id"])) for r in rows) >= 36
    assert leaks(rows) == []


def test_the_check_can_fail() -> None:
    """A planted row is caught; the same note on the full fit is not."""
    note = "Education 0.111 -> 0.222; corrected"
    assert leaks([{"fit_id": "P4-fold-99", "note": note}, {"fit_id": "P4-full-exact", "note": note}]) == ["P4-fold-99"]
