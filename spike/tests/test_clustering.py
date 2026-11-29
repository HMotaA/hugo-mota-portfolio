"""Acceptance tests for spike/src/clustering.py. Written before implementation; the coder may not edit them."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.datasets import make_blobs

from spike.src.clustering import (
    build_features,
    choose_k,
    label_campaign_type,
    run_pilot,
    split_blocks,
    stability,
)
from spike.src.profile import add_period, load_raw

RAW = Path(__file__).resolve().parents[2] / "data" / "raw" / "bank-additional-full.csv"
ROWS_2008_09 = 27690 + 11440

FORBIDDEN = [
    "y", "duration", "campaign", "month", "day_of_week", "contact", "pdays",
    "emp.var.rate", "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed",
    "year", "period", "campaign_type",
]


@pytest.fixture(scope="module")
def full() -> pd.DataFrame:
    return label_campaign_type(add_period(load_raw(RAW)))


# ---------- label_campaign_type ----------

def test_campaign_type_uses_1000_contact_threshold():
    df = pd.DataFrame({"period": ["2008-05"] * 1000 + ["2008-10"] * 999, "y": ["no"] * 1999})
    out = label_campaign_type(df)
    assert set(out.loc[out["period"] == "2008-05", "campaign_type"]) == {"mass"}
    assert set(out.loc[out["period"] == "2008-10", "campaign_type"]) == {"targeted"}
    assert "campaign_type" not in df.columns  # input not modified


def test_campaign_type_on_real_data(full):
    by_period = full.groupby("period")["campaign_type"].first()
    assert by_period["2008-05"] == "mass"
    assert by_period["2009-05"] == "mass"
    assert by_period["2008-10"] == "targeted"
    assert set(full.loc[full["year"] == 2010, "campaign_type"]) == {"targeted"}


# ---------- split_blocks ----------

def test_split_never_contains_2010(full):
    dev, test = split_blocks(full, seed=0)
    assert set(dev["year"]) <= {2008, 2009}
    assert set(test["year"]) <= {2008, 2009}


def test_split_is_80_20_disjoint_and_complete(full):
    dev, test = split_blocks(full, seed=0)
    assert len(dev) + len(test) == ROWS_2008_09
    assert abs(len(test) / ROWS_2008_09 - 0.20) < 0.01
    assert set(dev.index).isdisjoint(set(test.index))


def test_split_keeps_yes_rate_and_mix(full):
    dev, test = split_blocks(full, seed=0)
    assert abs((dev["y"] == "yes").mean() - (test["y"] == "yes").mean()) < 0.005
    dev_mass = (dev["campaign_type"] == "mass").mean()
    test_mass = (test["campaign_type"] == "mass").mean()
    assert abs(dev_mass - test_mass) < 0.005


def test_split_is_deterministic_per_seed(full):
    a, _ = split_blocks(full, seed=0)
    b, _ = split_blocks(full, seed=0)
    c, _ = split_blocks(full, seed=1)
    assert list(a.index) == list(b.index)
    assert list(a.index) != list(c.index)


# ---------- build_features ----------

def test_features_exclude_outcome_campaign_and_economy(full):
    dev, _ = split_blocks(full, seed=0)
    X = build_features(dev)
    for col in FORBIDDEN:
        assert col not in X.columns
        assert not any(c.startswith(f"{col}_") for c in X.columns), col


def test_features_are_numeric_complete_and_scaled(full):
    dev, _ = split_blocks(full, seed=0)
    X = build_features(dev)
    assert {"age", "previous", "never_contacted"} <= set(X.columns)
    assert any(c.startswith("job_") for c in X.columns)
    assert any(c.startswith("poutcome_") for c in X.columns)
    assert len(X) == len(dev)
    assert all(np.issubdtype(t, np.floating) for t in X.dtypes)
    assert not X.isna().any().any()
    assert abs(X["age"].mean()) < 1e-6
    assert abs(X["age"].std(ddof=0) - 1) < 1e-6
    assert set(X["never_contacted"].unique()) <= {0.0, 1.0}


# ---------- stability ----------

def test_stability_high_for_clear_clusters():
    X, _ = make_blobs(n_samples=600, centers=3, cluster_std=0.5, random_state=0)
    assert stability(X, 3, n_boot=5, seed=0) > 0.95


def test_stability_is_bounded_and_reproducible():
    rng = np.random.default_rng(0)
    X = rng.uniform(size=(400, 4))
    s1 = stability(X, 6, n_boot=3, seed=0)
    s2 = stability(X, 6, n_boot=3, seed=0)
    assert -1.0 <= s1 <= 1.0
    assert s1 == s2


# ---------- choose_k ----------

def test_choose_k_picks_best_silhouette_among_stable():
    results = [
        {"k": 4, "silhouette": 0.20, "stability": 0.90},
        {"k": 6, "silhouette": 0.30, "stability": 0.80},
        {"k": 8, "silhouette": 0.40, "stability": 0.60},
    ]
    assert choose_k(results, min_ari=0.75) == 6


def test_choose_k_tie_goes_to_smaller_k():
    results = [
        {"k": 7, "silhouette": 0.30, "stability": 0.90},
        {"k": 5, "silhouette": 0.30, "stability": 0.90},
    ]
    assert choose_k(results) == 5


def test_choose_k_none_when_nothing_stable():
    assert choose_k([{"k": 4, "silhouette": 0.5, "stability": 0.5}]) is None


# ---------- run_pilot ----------

def test_run_pilot_report(full):
    report = run_pilot(full, ks=[4, 6], seed=0, n_boot=2)
    json.dumps(report)  # must be JSON-serializable
    assert report["dev_rows"] + report["test_rows"] == ROWS_2008_09
    assert report["min_ari"] == 0.75
    assert [r["k"] for r in report["results"]] == [4, 6]
    for r in report["results"]:
        assert -1.0 <= r["silhouette"] <= 1.0
        assert -1.0 <= r["stability"] <= 1.0
    assert report["chosen_k"] in (None, 4, 6)
    if report["chosen_k"] is not None:
        clusters = report["clusters"]
        assert len(clusters) == report["chosen_k"]
        assert sum(c["size"] for c in clusters) == report["dev_rows"]
        for c in clusters:
            assert set(c) == {"cluster", "size", "yes_rate", "mean_age", "top_job", "previous_success_share"}
            assert 0.0 <= c["yes_rate"] <= 1.0
            assert 0.0 <= c["previous_success_share"] <= 1.0
    else:
        assert report["clusters"] == []
    assert set(report["campaign_types"]) <= {"mass", "targeted"}


def test_run_pilot_cluster_values_are_real_categories(full):
    """Added after B-002 judging: top_job must be a job name, not a count."""
    report = run_pilot(full, ks=[4], seed=0, n_boot=1)
    jobs = set(full["job"].astype(str))
    assert report["chosen_k"] == 4
    for c in report["clusters"]:
        assert c["top_job"] in jobs
    assert {c["top_job"] for c in report["clusters"]} == {"admin.", "blue-collar"}
    assert sum(c["size"] for c in report["clusters"]) == report["dev_rows"]
