"""The shared Holm adjustment and delete-one-department jackknife (src/inference.py), against hand values and copies."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from src.inference import holm, jackknife

ROOT = Path(__file__).resolve().parents[1]


def test_holm_by_hand() -> None:
    assert holm(np.array([0.01, 0.04, 0.03, 0.5])) == pytest.approx([0.04, 0.09, 0.09, 0.5])
    assert holm(np.array([0.6, 0.9])) == pytest.approx([1.0, 1.0])  # capped at 1
    assert holm(np.array([0.02, 0.02, 0.02])) == pytest.approx([0.06, 0.06, 0.06])  # ties
    assert holm([]).tolist() == []


def test_holm_is_that_of_statsmodels_on_every_row() -> None:
    multipletests = pytest.importorskip("statsmodels.stats.multitest").multipletests
    p = np.random.default_rng(1).uniform(size=(40, 12)).round(2)
    want = np.array([multipletests(row, method="holm")[1] for row in p])
    assert np.allclose(holm(p), want, atol=1e-15)


def test_holm_keeps_the_index_of_a_series() -> None:
    p = pd.Series([0.2, 0.01], index=["b", "a"], name="p")
    pd.testing.assert_series_equal(holm(p), pd.Series([0.2, 0.02], index=["b", "a"], name="p"))


def test_holm_stops_on_a_missing_value() -> None:
    with pytest.raises(ValueError, match="missing"):
        holm(np.array([0.01, np.nan]))


def test_the_jackknife_of_a_mean_is_the_textbook_interval() -> None:
    x = np.array([1.0, 2.0, 4.0, 9.0])
    j = jackknife(x.mean(), np.array([np.delete(x, i).mean() for i in range(4)]))
    low, high = stats.t.interval(0.95, 3, loc=x.mean(), scale=stats.sem(x))
    assert (j.se, j.low, j.high) == pytest.approx((stats.sem(x), low, high))
    assert j.p == pytest.approx(stats.ttest_1samp(x, 0).pvalue)


def test_the_jackknife_takes_many_estimates_at_once_and_shows_a_missing_department() -> None:
    rest = np.random.default_rng(2).normal(size=(18, 3))
    full = rest.mean(axis=0)
    many = jackknife(full, rest)
    assert many.se == pytest.approx([jackknife(full[i], rest[:, i]).se for i in range(3)])
    rest[4, 1] = np.nan
    assert np.isnan(jackknife(full, rest).se).tolist() == [False, True, False]


def test_the_shared_holm_equals_the_independent_copy_to_the_last_bit() -> None:
    """docs/checks/part4-replication keeps its own, because it is a second program."""
    pytest.importorskip("numba")
    path = ROOT / "docs/checks/part4-replication/fitter.py"
    spec = importlib.util.spec_from_file_location("replication_fitter", path)
    assert spec is not None
    assert spec.loader is not None
    other = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(other)
    for p in np.random.default_rng(3).uniform(size=(200, 12)) ** 3:
        assert holm(p).tolist() == other.holm(p).tolist()


def test_the_jackknife_spreads_around_the_full_estimate_not_around_the_mean_of_the_others() -> None:
    """The two agree for a mean, not for a model's estimate: here 2/3 * (1 + 4 + 9), against 2/3 * (1 + 0 + 1)."""
    assert jackknife(1.0, np.array([2.0, 3.0, 4.0])).se == pytest.approx(np.sqrt(28 / 3))
