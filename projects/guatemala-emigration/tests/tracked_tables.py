"""What the privacy tests read of every CSV outside data/: its header, its municipalities and its score columns.

Used by tests/test_new_tables.py and tests/test_municipal_suppression.py. A municipal table is found by a column's name
or by what the column holds (2002 municipality codes or names), so a renamed column does not hide it.
"""

import csv
import re
import shutil
import subprocess
from functools import cache
from pathlib import Path

GIT = shutil.which("git") or "git"
MUNI_NAMES = {"muni", "municipio", "municipality", "municipality_code", "cod_municipio", "codigo_municipio", "muni_id"}
ENOUGH, MOST = 5, 0.9  # a column names places when it has 5 different values or more and 9 in 10 are places
TWO, THREE = 2, 3
SCORE_WORDS = {
    **dict.fromkeys(
        ("mae", "rmse", "error", "errors", "gain", "gains", "ganancia", "mejora", "slope", "pendiente"), TWO
    ),
    **dict.fromkeys(("coverage", "cobertura"), THREE),
}
SCORE_NAMES = {"cuota_2018": 4}
NUMBER = re.compile(r"\d*\.\d+(?:[eE][-+]?\d+)?|\d+[eE][-+]?\d+")


def outside_data() -> list[str]:
    """Return every CSV or TSV outside data/ that git tracks, or would track once added."""
    command = [GIT, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "."]
    listed = subprocess.run(command, capture_output=True, text=True, check=True).stdout.split("\0")  # noqa: S603 - fixed arguments
    found = [f for f in sorted(set(listed)) if f.lower().endswith((".csv", ".tsv")) and not f.startswith("data/")]
    return [f for f in found if Path(f).is_file()]


def read(path: str | Path) -> tuple[list[str], list[list[str]]]:
    """Return a table's header and rows; lines that start with # are comments."""
    with Path(path).open(newline="", encoding="utf-8-sig") as fh:
        lines = [x for x in fh if not x.startswith("#")]
    first = lines[0] if lines else ""
    table = list(csv.reader(lines, delimiter=max(",;\t", key=first.count)))
    return (table[0], table[1:]) if table else ([], [])


@cache
def places() -> tuple[frozenset[str], frozenset[str]]:
    """Return the 2002 municipality codes, and their names without those that are also a department's."""
    header, rows = read("data/crosswalk/filas_2002_a_codigo.csv")
    at = {c: i for i, c in enumerate(header)}
    departments = {r[at["departamento"]].casefold() for r in rows}
    names = {r[at["municipio_ocr"]].casefold() for r in rows}
    return frozenset(r[at["muni_2002"]] for r in rows), frozenset(names - departments)


def is_municipal(header: list[str], rows: list[list[str]]) -> bool:
    """Return whether a column names municipalities, by its title or by what it holds."""
    if any(c.strip().lower() in MUNI_NAMES or c.strip().lower().startswith("muni_2") for c in header):
        return True
    codes, names = places()
    for j in range(len(header)):
        values = {re.sub(r"^0+|\.0$", "", r[j].strip()).casefold() for r in rows if len(r) > j and r[j].strip()}
        if len(values) >= ENOUGH and max(len(values & codes), len(values & names)) >= MOST * len(values):
            return True
    return False


def score_columns(header: list[str]) -> dict[str, int]:
    """Return the columns that hold a score, by the words in their titles, with the most decimals each may show."""
    out = {}
    for c in header:
        words = [SCORE_WORDS[w] for w in re.split(r"[^a-z]+", c.lower()) if w in SCORE_WORDS]
        if c in SCORE_NAMES or words:
            out[c] = SCORE_NAMES.get(c) or min(words)
    return out


def decimals(cell: str) -> int:
    """Return the most decimals of any number in a cell; 1.2e-3 has 4."""
    most = 0
    for number in NUMBER.findall(cell):
        body, _, power = number.lower().partition("e")
        most = max(most, len(body.partition(".")[2]) - int(power or 0))
    return most


def too_exact(path: str | Path) -> set[str]:
    """Return the score columns of a table that show more decimals than they may."""
    header, rows = read(path)
    limits = score_columns(header)
    return {
        c for j, c in enumerate(header) if c in limits and any(decimals(r[j]) > limits[c] for r in rows if len(r) > j)
    }
