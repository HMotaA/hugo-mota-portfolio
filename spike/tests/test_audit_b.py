"""Acceptance tests for brief B-010b (Wilson intervals, informative-unknown tests, rare levels, PSI).
Written before implementation; the coder may not edit them."""

import numpy as np
import pandas as pd
import pytest

from spike.src.audit import (
    MIN_POSITIVES,
    RARE_LEVEL_ROWS,
    TEXT_FEATURES,
    psi,
    rare_levels,
    unknown_tests,
    wilson,
)


def test_constants():
    assert TEXT_FEATURES == ["job", "marital", "education", "default", "housing", "loan", "contact", "poutcome"]
    assert MIN_POSITIVES == 30 and RARE_LEVEL_ROWS == 30


def test_wilson_known_values():
    lo, hi = wilson(10, 100)
    assert lo == pytest.approx(0.0552, abs=1e-4) and hi == pytest.approx(0.1744, abs=1e-4)
    lo, hi = wilson(0, 50)
    assert lo == pytest.approx(0.0, abs=1e-12) and 0 < hi < 0.1
    assert all(np.isnan(v) for v in wilson(0, 0))


def frame(n=6000, seed=0):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({c: rng.choice(["a", "b"], n) for c in TEXT_FEATURES})
    informative = rng.random(n) < 0.25
    noise = rng.random(n) < 0.25
    df["default"] = np.where(informative, "unknown", "no")
    df["job"] = np.where(noise, "unknown", "admin.")
    df["y"] = np.where(rng.random(n) < np.where(informative, 0.04, 0.12), "yes", "no")
    df.loc[:4, "marital"] = "unknown"  # too few rows to test
    return df


def test_unknown_tests_flags_only_real_signal():
    out = unknown_tests(frame())
    by = {r["column"]: r for r in out["results"]}
    assert set(by) == {"default", "job", "marital"}
    assert by["default"]["informative"] is True and by["default"]["p_holm"] < 1e-6
    assert by["job"]["informative"] is False
    assert by["marital"]["enough_positives"] is False and by["marital"]["informative"] is False
    assert np.isnan(by["marital"]["p_holm"])
    assert out["comparisons"] == 2  # only columns with enough positives are counted
    r = by["default"]
    assert r["ci_unknown"][0] <= r["yes_rate_unknown"] <= r["ci_unknown"][1]
    assert set(r) == {"column", "n_unknown", "yes_rate_unknown", "ci_unknown", "yes_rate_known", "ci_known",
                      "enough_positives", "p", "p_holm", "informative"}


def test_holm_is_never_smaller_than_raw_p():
    for r in unknown_tests(frame(seed=3))["results"]:
        if r["enough_positives"]:
            assert r["p_holm"] >= r["p"] - 1e-15 and r["p_holm"] <= 1.0


def test_rare_levels():
    df = pd.DataFrame({c: ["x"] * 100 for c in TEXT_FEATURES})
    df.loc[:2, "default"] = "yes"
    df.loc[:9, "education"] = "illiterate"
    assert rare_levels(df) == {"default": {"yes": 3}, "education": {"illiterate": 10}}
    assert rare_levels(df, min_rows=5) == {"default": {"yes": 3}}
    assert rare_levels(df, min_rows=3) == {}


def test_psi():
    rng = np.random.default_rng(0)
    a = rng.normal(size=20000)
    assert psi(a, rng.normal(size=20000)) < 0.01
    assert psi(a, rng.normal(loc=1.0, size=20000)) > 0.25
    cats = pd.Series(rng.choice(["x", "y"], 20000, p=[0.5, 0.5]))
    assert psi(cats, pd.Series(rng.choice(["x", "y"], 20000, p=[0.5, 0.5]))) < 0.01
    assert psi(cats, pd.Series(rng.choice(["x", "y", "z"], 20000, p=[0.2, 0.4, 0.4]))) > 0.25


def test_psi_numeric_series_is_binned_not_treated_as_categories():
    """Real columns arrive as pandas Series: numbers must be binned by quantiles (added after judging B-010c)."""
    rng = np.random.default_rng(1)
    dev = pd.Series(rng.integers(17, 99, 20000))
    test = pd.Series(rng.integers(17, 99, 5000))
    as_series = psi(dev, test)
    as_arrays = psi(dev.to_numpy(), test.to_numpy())
    assert as_series == pytest.approx(as_arrays)
    assert as_series < 0.01  # 10 quantile bins of the same distribution: near zero
