"""The stress test of misread 2002 values: the planted errors are what the rule says, and the page says what ran."""

import json
import math

import numpy as np
import pandas as pd
import pytest

from tests.test_study_checks import ROOT, load

HERE = ROOT / "docs/checks/misread-stress"


@pytest.fixture
def plant(monkeypatch: pytest.MonkeyPatch):
    """Return the script that plants the errors."""
    return load(monkeypatch, "docs/checks/misread-stress/plant.py")


def test_no_error_gives_the_study_its_own_inputs(plant) -> None:
    """15,428 cells of the development departments, and the published dataset back when none is changed."""
    c = plant.census()
    assert c.values.size == 15_428
    same = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    pd.testing.assert_frame_equal(plant.table(c, c.values), same, check_dtype=False)


def test_a_planted_cell_reaches_the_inputs(plant) -> None:
    """Exactly the planted cells differ in the dataset that the models read."""
    c = plant.census()
    v = plant.plant(c, 135, False, plant.stream("random", 135, 0))
    got = plant.table(c, v)[c.columns].to_numpy()
    assert (got != c.values).sum() == 135
    assert np.array_equal(got, v)


@pytest.mark.parametrize("theme", ["", "Urban"])
def test_hidden_errors_keep_every_column_total(plant, theme: str) -> None:
    """Hidden errors come in pairs that cancel in their department and column; errors at random do not."""
    c = plant.census()

    def totals(v: np.ndarray) -> np.ndarray:
        return pd.DataFrame(v).groupby(c.dept).sum().to_numpy()

    hidden = plant.plant(c, 135, True, plant.stream("hidden", 135, 1), theme)
    loose = plant.plant(c, 135, False, plant.stream("random", 135, 1), theme)
    assert (hidden != c.values).sum() == 136
    assert np.array_equal(totals(hidden), totals(c.values))
    assert not np.array_equal(totals(loose), totals(c.values))
    if theme:
        assert set(np.flatnonzero((hidden != c.values).any(axis=0))) <= set(c.themes[theme])


def test_each_kind_looks_as_the_rule_says(plant) -> None:
    """One digit wrong, one digit fewer, or the row above or below; no part is larger than its whole."""
    c = plant.census()
    for kind in plant.KINDS:
        v = plant.plant(c, 300, False, plant.stream(kind, 300, 0), kind=kind)
        cells = list(zip(*np.nonzero(v != c.values), strict=True))
        assert len(cells) == 300
        for i, j in cells:
            old, new = str(int(c.values[i, j])), str(int(v[i, j]))
            if kind == "digit":
                assert sum(a != b for a, b in zip(old, new.zfill(len(old)), strict=True)) == 1
            elif kind == "dropped":
                assert int(new) in {int(old[:p] + old[p + 1 :]) for p in range(len(old))}
            assert plant.allowed(c, v, i, j)


def test_a_number_of_two_digits_can_lose_one_and_of_one_digit_cannot(plant) -> None:
    c = plant.census()
    rng = np.random.default_rng(1)
    for value, left in ((47, {4.0, 7.0}), (5, {None})):
        v = np.full_like(c.values, value)
        got = [plant.misread(c, v, 0, 0, "dropped", rng) for _ in range(40)]
        assert {g and g[0] for g in got} == left


def test_the_confusions_are_those_on_record(plant) -> None:
    """The 18 corrected cells with one wrong digit are counted, and a true 9 published as 6 is among them."""
    seen = plant.confusions()
    errors = pd.read_csv(ROOT / "reports/extraction/error_types.csv", comment="#")
    readers = errors.loc[errors["type"].str.startswith("s:"), "n"].sum()
    assert seen.sum() == 18 + readers
    assert seen[9, 6] >= 6
    assert np.allclose(plant.shares_table(seen).sum(axis=1), 1)


def test_the_page_says_what_the_tables_give() -> None:
    """No planted error gives the published verdicts; each row at 135 is on the page, with its own interval."""
    zero = json.loads((HERE / "zero.json").read_text(encoding="utf-8"))
    assert not any(zero["changed"].values())
    page = (HERE / "README.md").read_text(encoding="utf-8")
    at = pd.read_csv(HERE / "at_135.csv")
    assert set(at["finding"]) == {"1", "2", "2b", "2c", "3", "4"}
    for r in at.itertuples():
        p, n, z = r.changed / r.sets, r.sets, 1.959963984540054
        half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
        high = min(1, (p + z * z / (2 * n)) / (1 + z * z / n) + half)
        assert r.high == pytest.approx(high, abs=1e-4)
        assert (r.verdict == "survives") == (r.high < 0.1)
        if r.finding != "1" or r.placement == "all three":
            assert f"{r.changed} of {r.sets}" in page


def test_enough_errors_change_a_finding() -> None:
    """The stress test can fail: at the far end of the curve at least one finding changes in most sets."""
    curve = pd.read_csv(HERE / "curve.csv")
    assert (curve.loc[curve["count"] == 15_428, "share"] > 0.5).any()
    assert (curve.loc[curve["count"] == 135, "planted"] <= 136).all()
