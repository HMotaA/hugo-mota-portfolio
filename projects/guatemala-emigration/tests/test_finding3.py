"""The numbers behind "finding 1 is fragile" (docs/checks/finding3/, exploratory) and what its tables may not show."""

import csv
import re
from pathlib import Path

import pytest

HERE = Path("docs/checks/finding3")


def rows(name: str) -> list[dict[str, str]]:
    """Return a table of the check."""
    with (HERE / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def numbers(row: dict[str, str], *cols: str) -> list[float]:
    """Return some columns of a row as numbers."""
    return [float(row[c]) for c in cols]


def test_boosting_passes_without_one_department_only() -> None:
    whole = {r["model"]: r for r in rows("influence_whole.csv")}
    assert numbers(whole["d"], "highest", "highest_lo", "highest_hi", "beats_in") == [0.73, 0.1, 1.2, 1]
    assert numbers(whole["e_lineal"], "beats_in") == [0]
    assert {r["beats_all"] for r in whole.values()} == {"False"}
    lone = [r for r in rows("lone_department.csv") if r["model"] == "d"]
    assert [numbers(r, "gain", "lo", "hi", "jack_lo", "jack_hi") for r in lone] == [[0.73, 0.1, 1.2, 0.1, 1.4]]


def test_the_rank_correlation_is_not_called_significant() -> None:
    inside = {r["model"]: r for r in rows("measures.csv") if r["measure"] == "rank inside departments"}
    assert numbers(inside["d"], "gain", "jack_lo", "jack_hi") == [0.34, 0.15, 0.52]
    under = {(r["test"], r["model"]): r["holm_under_0.05"] for r in rows("holm_all.csv")}
    assert under["rank inside departments", "d"] == "False"


def test_measures_print_gains_only() -> None:
    """Scores and p-values keep the digits that the suppression rule allows (docs/data-card.md)."""
    assert not {"score", "score_b", "p", "holm_35"} & set(rows("measures.csv")[0])
    fine = {("rank inside departments", "d")}
    for r in rows("measures.csv"):
        if (r["measure"], r["model"]) not in fine:
            assert all(round(float(r[c]), 1) == float(r[c]) for c in ("gain", "lo", "hi", "jack_lo", "jack_hi")), r


def test_no_challenger_passes_the_rule() -> None:
    assert {r["model"]: (float(r["gain"]), r["beats"]) for r in rows("challengers.csv") if r["against"] == "b"} == {
        "H": (0.43, "False"),
        "M": (0.24, "False"),
        "S": (0.46, "False"),
        "H0": (0.1, "False"),
    }


@pytest.mark.parametrize(
    ("page", "said"),
    [
        ("README.md", "without one of the 18 departments, boosting, refitted, gains 0.73 points (0.1 to 1.2)"),
        ("docs/results-prediction.md", "without one department, boosting gains 0.73 points (0.1 to 1.2)"),
        ("docs/results-prediction.md", "mean rank correlation 0.34, 0.15 to 0.52; exploratory"),
        ("docs/model-card.md", "without one department, (d) gains 0.73 (0.1 to 1.2; exploratory)"),
    ],
)
def test_the_pages_say_it(page: str, said: str) -> None:
    assert said in re.sub(r"\s+", " ", Path(page).read_text(encoding="utf-8"))


def test_no_table_gives_a_deletion_with_kept_predictions() -> None:
    """Gains with one department left out of the score only are not in the tables."""
    names = {p.name: set(rows(p.name)[0]) for p in HERE.glob("*.csv")}
    assert names
    assert [(n, c) for n, cols in names.items() for c in cols if "score_only" in c or c == "largest_share"] == []
    assert not (HERE / "influence_scoring.csv").exists()


def test_the_fit_rows_are_all_there_and_rounded() -> None:
    with Path("docs/checks/fit-audit/fits.csv").open(encoding="utf-8", newline="") as f:
        mine = [r for r in csv.DictReader(f) if r["fit_id"].startswith("F3-")]
    assert len(mine) == 90
    assert {r[c] for r in mine for c in ("sd_published", "sd_checked")} <= {"0.2", "0.4", "0.6", "0.8"}
    assert {r["criterion_published"] + r["criterion_best"] for r in mine} == {""}


def test_the_refit_tables_have_one_decimal() -> None:
    """Except the gains that the pages quote."""
    quoted = {("influence_whole.csv", "d", "highest"), ("lone_department.csv", "d", "gain")}
    quoted |= {("challengers.csv", m, "gain") for m in "HMS"}
    names = (
        "influence_whole",
        "lone_department",
        "challengers",
        "targets",
        "blend_weights",
        "error_added",
        "error_removed",
    )
    for name in (f"{n}.csv" for n in names):
        for r in rows(name):
            for col, v in r.items():
                if (name, r.get("model"), col) not in quoted and re.fullmatch(r"-?\d+\.\d+", v or ""):
                    assert re.fullmatch(r"-?\d+\.\d", v), (name, col, v)
