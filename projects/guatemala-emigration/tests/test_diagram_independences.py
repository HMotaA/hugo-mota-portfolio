"""The independences that were tested are the ones that the diagram's arrows imply (found missing on 2026-12-30)."""

import json
from pathlib import Path
from types import ModuleType

import pandas as pd
import pytest

from tests.test_study_checks import load

ROOT = Path(__file__).resolve().parents[1]
HERE = "docs/checks/diagram-independences"
CAUSES = ["Earlier", "Education", "Farm", "Urban"]
LISTS = json.loads((ROOT / "config/dag_implications.json").read_text(encoding="utf-8"))


@pytest.fixture
def study(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Import the study's script."""
    return load(monkeypatch, f"{HERE}/run.py")


def test_d_separation_on_known_graphs(study: ModuleType) -> None:
    chain, fork, collider = {("A", "B"), ("B", "C")}, {("B", "A"), ("B", "C")}, {("A", "B"), ("C", "B"), ("B", "D")}
    for g in (chain, fork):
        assert not study.separated(g, "A", "C", set())
        assert study.separated(g, "A", "C", {"B"})
    assert study.separated(collider, "A", "C", set())
    assert not study.separated(collider, "A", "C", {"B"})
    assert not study.separated(collider, "A", "C", {"D"})  # what follows from a collider opens it too


@pytest.mark.parametrize(("round_", "count"), [(1, 16), (2, 9)])
def test_the_diagram_implies_the_tested_list_and_two_more(study: ModuleType, round_: int, count: int) -> None:
    edges, listed = study.arrows(round_), LISTS[f"round_{round_}"]
    assert len(edges) == {1: 42, 2: 44}[round_]
    assert len(study.implied(edges)) == count
    for a, b, given in listed:
        assert study.separated(edges, a, b, set(given)), (a, b)
    added = [["Housing", "Labour", CAUSES], ["Services", "Labour", CAUSES]]
    assert study.missing(round_, listed) == added
    assert study.missing(round_, listed + added) == []
    assert len(study.missing(round_, listed[1:] + added)) == 1  # a list with one left out is caught


def test_the_added_rows_and_the_pages_agree() -> None:
    d = pd.read_csv(ROOT / HERE / "added.csv")
    old = pd.read_csv(ROOT / "reports/dag_checks.csv")
    assert d["ronda"].tolist() == [1, 1, 2, 2]
    assert set(d["estado"]) == {"no informativa"}
    both = pd.concat([old, d])
    raw = both.groupby("ronda")["falla_sin_ajuste"].sum()
    note = (
        f"{len(both[both['ronda'] == 1])} tests in the first round and {len(both[both['ronda'] == 2])} in the second; "
        f"{raw[1]} and {raw[2]} fail before Holm"
    )
    for page in ("docs/prereg-part2.md", "docs/results-part2.md"):
        assert note in " ".join((ROOT / page).read_text(encoding="utf-8").split()), page
