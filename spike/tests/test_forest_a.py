"""Acceptance tests for brief B-009a (forest features, CV splits, search and selection).
Written before implementation; the coder may not edit them."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.pipeline import Pipeline

from spike.src.forest import (
    CATEGORICAL,
    GRID,
    N_ITER,
    NUMERIC,
    SEARCH_TREES,
    TREE_COUNTS,
    candidates,
    cv_splits,
    feature_frame,
    make_pipeline,
    search,
    select,
    target,
)
from spike.src.generator.cli import development_block

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bank-additional-full.csv"
FORBIDDEN = ["y", "duration", "campaign", "pdays", "month", "day_of_week", "year", "period",
             "emp.var.rate", "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed"]


@pytest.fixture(scope="module")
def dev() -> pd.DataFrame:
    return development_block(RAW)


@pytest.fixture(scope="module")
def small(dev) -> pd.DataFrame:
    return dev.sample(3000, random_state=0).sort_index()


def test_constants():
    assert CATEGORICAL == ["job", "marital", "education", "default", "housing", "loan", "poutcome",
                           "contact", "campaign_type"]
    assert NUMERIC == ["age", "previous", "never_contacted"]
    assert GRID == {"max_depth": [4, 6, 8, 12, 16, None], "min_samples_leaf": [5, 20, 50, 100, 200],
                    "max_features": ["sqrt", 0.3, 0.5], "class_weight": [None, "balanced"]}
    assert (N_ITER, SEARCH_TREES) == (100, 300)
    assert TREE_COUNTS == [50, 100, 200, 300, 500, 750, 1000]


def test_feature_frame(small):
    X = feature_frame(small)
    assert list(X.columns) == CATEGORICAL + NUMERIC
    assert list(X.index) == list(range(len(small)))
    for col in FORBIDDEN:
        assert col not in X.columns
    assert set(X["never_contacted"].unique()) <= {0.0, 1.0}
    assert X["never_contacted"].sum() == (small["pdays"] == 999).sum()
    assert X["age"].dtype == float


def test_target(small):
    y = target(small)
    assert y.dtype.kind == "i" and set(np.unique(y)) <= {0, 1}
    assert y.sum() == (small["y"] == "yes").sum()


def test_make_pipeline_settings():
    pipe = make_pipeline({"max_depth": 6, "min_samples_leaf": 50, "max_features": 0.3, "class_weight": None},
                         n_trees=40, seed=3)
    assert isinstance(pipe, Pipeline)
    forest = pipe.named_steps["forest"]
    assert (forest.n_estimators, forest.max_depth, forest.min_samples_leaf, forest.max_features,
            forest.random_state) == (40, 6, 50, 0.3, 3)
    assert pipe.named_steps["pre"].transformers[0][2] == CATEGORICAL


def test_cv_splits(dev):
    splits = cv_splits(dev)
    assert len(splits) == 15
    key = (dev["campaign_type"].astype(str) + "|" + dev["y"].astype(str)).to_numpy()
    overall = pd.Series(key).value_counts(normalize=True)
    for train, test in splits[:5]:
        assert abs(len(test) / len(dev) - 0.2) < 0.01
        share = pd.Series(key[test]).value_counts(normalize=True)
        assert (share - overall).abs().max() < 0.005
    first_repeat = np.concatenate([t for _, t in splits[:5]])
    assert sorted(first_repeat) == list(range(len(dev)))
    again = cv_splits(dev)
    assert all((a[1] == b[1]).all() for a, b in zip(splits, again, strict=True))


def test_candidates():
    c = candidates()
    assert len(c) == 100
    assert len({tuple(sorted((k, str(v)) for k, v in d.items())) for d in c}) == 100
    for d in c:
        assert set(d) == set(GRID) and all(d[k] in GRID[k] for k in GRID)
    assert candidates() == c


def test_search_on_a_small_sample(small):
    X, y = feature_frame(small), target(small)
    splits = cv_splits(small, n_splits=3, n_repeats=1)
    settings = [{"max_depth": 4, "min_samples_leaf": 50, "max_features": "sqrt", "class_weight": None},
                {"max_depth": None, "min_samples_leaf": 5, "max_features": 0.5, "class_weight": "balanced"}]
    res = search(X, y, splits, settings, n_trees=20)
    assert list(res.columns) == ["candidate", "max_depth", "min_samples_leaf", "max_features", "class_weight",
                                 "mean_log_loss", "se_log_loss"]
    assert list(res["candidate"]) == [0, 1]
    assert (res["mean_log_loss"] > 0).all() and (res["se_log_loss"] >= 0).all()
    # balanced weights distort probabilities, so log-loss is clearly worse
    assert res.loc[1, "mean_log_loss"] > res.loc[0, "mean_log_loss"]


def test_select_one_standard_error_rule():
    res = pd.DataFrame([
        {"candidate": 0, "max_depth": 12, "min_samples_leaf": 20, "max_features": "sqrt", "class_weight": None,
         "mean_log_loss": 0.300, "se_log_loss": 0.004},
        {"candidate": 1, "max_depth": 6, "min_samples_leaf": 50, "max_features": 0.3, "class_weight": None,
         "mean_log_loss": 0.303, "se_log_loss": 0.004},
        {"candidate": 2, "max_depth": 6, "min_samples_leaf": 100, "max_features": 0.3, "class_weight": None,
         "mean_log_loss": 0.3035, "se_log_loss": 0.004},
        {"candidate": 3, "max_depth": 4, "min_samples_leaf": 200, "max_features": 0.5, "class_weight": None,
         "mean_log_loss": 0.320, "se_log_loss": 0.004},
        {"candidate": 4, "max_depth": None, "min_samples_leaf": 5, "max_features": 0.5, "class_weight": None,
         "mean_log_loss": 0.301, "se_log_loss": 0.004},
    ])
    chosen = select(res)
    assert chosen == {"max_depth": 6, "min_samples_leaf": 100, "max_features": 0.3, "class_weight": None}
    only_unlimited = res.iloc[[4]].reset_index(drop=True)
    assert select(only_unlimited)["max_depth"] is None
    assert isinstance(select(res)["min_samples_leaf"], int)
    # pandas stores an all-None column as NaN: select must give None back, never NaN
    all_none = pd.DataFrame(res.to_dict("records"))
    all_none["class_weight"] = np.nan
    assert select(all_none)["class_weight"] is None
