"""Published municipal report tables hide the 2018 emigrant measure below the suppression limits (D-35).

A municipality's emigrant measure is shown only when it has at least 1,000 households and at least 10 households
with an emigrant (CLAUDE.md, Suppression). Every CSV under `reports/` (all of them tracked) that carries a
municipal emigrant count (`muni_2002` and `y`) must be listed in MASKED. Tables with other column names or in other
folders are found by tests/test_new_tables.py.
"""

import csv
from pathlib import Path

import pytest

MIN_HOUSEHOLDS = 1000
MIN_EMIGRANT_HOUSEHOLDS = 10
# file -> the columns that reveal the emigrant count (hidden together when a row is under a limit)
MASKED = {
    "reports/gap_map.csv": ["y", "observado", "brecha", "brecha_lo", "brecha_hi", "marca_95"],
    "reports/prediccion/predicciones.csv": ["y"],
    "reports/prediccion/posthoc_d_mae_predicciones.csv": ["y"],
    "reports/prueba/predicciones.csv": ["y"],
    "reports/semillas/gp_predicciones.csv": ["y"],
    "reports/budget/refits/0/predicciones.csv": ["y"],
}


def rows(path: str) -> list[dict[str, str]]:
    """Return the CSV's rows as dicts of raw strings."""
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def tracked_municipal_count_tables() -> set[str]:
    """Return every CSV under reports/ whose header has both `muni_2002` and `y`."""
    found = set()
    for p in sorted(Path("reports").rglob("*.csv")):
        with p.open(newline="", encoding="utf-8") as fh:
            header = next(csv.reader(fh), [])
        if "muni_2002" in header and "y" in header:
            found.add(p.as_posix())
    return found


def test_every_municipal_count_table_is_listed() -> None:
    assert tracked_municipal_count_tables() == set(MASKED)


@pytest.mark.parametrize("path", sorted(MASKED))
def test_no_shown_count_under_the_limits(path: str) -> None:
    bad = []
    for r in rows(path):
        if r["y"] == "":
            continue
        if int(float(r["n"])) < MIN_HOUSEHOLDS or int(float(r["y"])) < MIN_EMIGRANT_HOUSEHOLDS:
            bad.append(r["muni_2002"])
    assert bad == []


@pytest.mark.parametrize("path", sorted(MASKED))
def test_hidden_rows_hide_every_revealing_column(path: str) -> None:
    for r in rows(path):
        if r["y"] == "":
            assert all(r[c] == "" for c in MASKED[path]), r["muni_2002"]
            assert r["n"] != ""


def test_masked_municipalities_agree_across_tables() -> None:
    hidden = {p: {r["muni_2002"] for r in rows(p) if r["y"] == ""} for p in MASKED}
    gap = hidden["reports/gap_map.csv"]
    assert len(gap) == 17
    for p, h in hidden.items():
        assert h <= gap, p
