"""Acceptance tests for src/part4_tables.py (brief B-036): crossings, publication rule and refit intervals."""

import numpy as np
import pandas as pd
import pytest

from src import part4_tables as tb


def _grid() -> pd.DataFrame:
    """Two sexes x three size bands, one cell each; (1, 3-4) fails on person-years, (2, 7+) on events."""
    return pd.DataFrame({"sex": [1, 1, 1, 2, 2, 2], "size_b": ["1-2", "3-4", "7+"] * 2,
                         "age_b": 30, "t": 2010,
                         "py": [5000, 900, 3000, 4000, 2000, 6000], "ev": [50, 20, 30, 40, 15, 9]})


def test_constants_and_window() -> None:
    """Thresholds, years, age groups and the nine crossings as pre-registered."""
    assert (tb.MIN_PY, tb.MIN_EV, tb.YEARS) == (1000, 10, (2008, 2017))
    assert [tb.AGE_GROUP[a] for a in range(10, 60, 5)] == ["10-14", "15-19", "20-29", "20-29", "30-44", "30-44",
                                                          "30-44", "45-59", "45-59", "45-59"]
    assert tb.CROSSINGS[1] == (["sex", "age_b"], []) and tb.CROSSINGS[4] == (["sex", "age_g"], ["area", "ident"])
    assert tb.CROSSINGS[7] == (["sex"], ["t"]) and tb.CROSSINGS[8] == (["sex"], ["dep"])
    assert [tb.CROSSINGS[k][1] for k in (2, 3, 5, 6, 9)] == [["area"], ["ident"], ["size_b"], ["kids_b"], ["school"]]
    assert all(tb.CROSSINGS[k][0] == ["sex", "age_g"] for k in (2, 3, 4, 5, 6, 9))
    cells = pd.DataFrame({"t": [2007, 2008, 2017, 2018]})
    assert tb.window(cells).tolist() == [False, True, True, False]


def test_group_means() -> None:
    """Age bands map to groups; sums and person-year-weighted means per column; groups sorted."""
    cells = pd.DataFrame({"sex": [2, 1, 1], "age_b": [10, 20, 25], "py": [200, 100, 300], "ev": [0, 1, 9]})
    preds = np.array([[0.02, 0.05], [0.01, 0.02], [0.03, 0.02]])
    agg, means = tb.group_means(cells, preds, ["sex", "age_g"])
    assert agg[["sex", "age_g"]].values.tolist() == [[1, "20-29"], [2, "10-14"]]
    assert agg["py"].tolist() == [400, 200] and agg["ev"].tolist() == [10, 0]
    assert means == pytest.approx(np.array([[0.025, 0.02], [0.02, 0.05]]))
    assert "age_g" not in cells.columns


def test_shown_primary_and_complementary() -> None:
    """Both primary failures, then each row's smallest shown cell: only the first column stays."""
    agg, _ = tb.group_means(_grid(), np.zeros((6, 1)), ["sex", "size_b"])
    assert tb.shown(agg, ["sex"], ["size_b"]).tolist() == [True, False, False, True, False, False]


def test_shown_edges_single_column_and_tie() -> None:
    """Exactly 1,000 and 10 are shown; with no column keys the one column is a line; ties hide the first."""
    edge = pd.DataFrame({"sex": [1, 2], "age_b": [10, 10], "py": [1000, 1000], "ev": [10, 10]})
    assert tb.shown(edge, ["sex", "age_b"], []).tolist() == [True, True]
    low = pd.DataFrame({"sex": [1, 2], "age_b": [10, 10], "py": [999, 5000], "ev": [10, 10]})
    assert tb.shown(low, ["sex", "age_b"], []).tolist() == [False, False]
    few = pd.DataFrame({"sex": [1, 2, 3], "age_b": [10, 10, 10], "py": [5000, 5000, 9000], "ev": [9, 10, 90]})
    assert tb.shown(few, ["sex", "age_b"], []).tolist() == [False, False, True]
    tie = pd.DataFrame({"sex": [1, 1, 2, 2], "age_b": [10, 15, 10, 15], "py": [5000, 500, 3000, 3000],
                        "ev": [50, 20, 30, 30]})
    assert tb.shown(tie, ["sex", "age_b"], []).tolist() == [True, False, False, True]


def test_shown_absent_combination_counts_as_hidden() -> None:
    """A combination with no cells forces complementary suppression in its row and column."""
    agg = pd.DataFrame({"sex": [1, 1, 2, 2, 2], "size_b": ["1-2", "3-4", "1-2", "3-4", "7+"],
                        "py": [5000, 2000, 4000, 3000, 6000], "ev": [50, 20, 40, 30, 60]})
    assert tb.shown(agg, ["sex"], ["size_b"]).tolist() == [True, False, True, False, False]


def test_table() -> None:
    """Counts, rates, model mean, refit percentiles; hidden cells blank; override mask; no interval columns."""
    cells = _grid()
    p = np.array([0.011, 0.02, 0.009, 0.012, 0.008, 0.002])
    refits = p[:, None] * (1 + (np.arange(40) - 20) / 100)[None, :]
    got = tb.table(cells, p, refits, ["sex"], ["size_b"])
    assert list(got.columns) == ["sex", "size_b", "persona_anios", "eventos", "tasa_observada", "p_modelo", "ic_inf",
                                 "ic_sup", "mostrado"]
    assert got["mostrado"].tolist() == [True, False, False, True, False, False]
    assert got.loc[0, ["persona_anios", "eventos", "tasa_observada", "p_modelo"]].tolist() == pytest.approx(
        [5000, 50, 0.01, 0.011])
    assert got.loc[0, "ic_inf"] == pytest.approx(np.percentile(refits[0], 2.5))
    assert got.loc[3, "ic_sup"] == pytest.approx(np.percentile(refits[3], 97.5))
    assert got.loc[~got["mostrado"]].drop(columns=["sex", "size_b", "mostrado"]).isna().all().all()
    everything = tb.table(cells, p, None, ["sex"], ["size_b"], show=np.ones(6, bool))
    assert "ic_inf" not in everything.columns and everything["mostrado"].all()
    assert everything["p_modelo"].tolist() == pytest.approx(p.tolist())
    assert everything["eventos"].tolist() == [50, 20, 30, 40, 15, 9]
