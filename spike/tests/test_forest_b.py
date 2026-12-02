"""Acceptance tests for brief B-009b (tree count, calibration, stability, bootstrap and out-of-fold
predictions, report). Written before implementation; the coder may not edit them."""

from pathlib import Path

import numpy as np
import pytest

from spike.src.forest import (
    N_BOOTSTRAP_FORESTS,
    bootstrap_predictions,
    calibrated_model,
    cv_splits,
    feature_frame,
    out_of_fold,
    seed_stability,
    target,
    tree_curve,
)
from spike.src.generator.cli import development_block

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bank-additional-full.csv"
SETTINGS = {"max_depth": 6, "min_samples_leaf": 50, "max_features": 0.3, "class_weight": None}


@pytest.fixture(scope="module")
def small():
    dev = development_block(RAW).sample(3000, random_state=0).sort_index()
    return dev, feature_frame(dev), target(dev)


def test_tree_curve(small):
    _, X, y = small
    chosen, curve = tree_curve(X, y, SETTINGS, counts=[20, 40, 80], seed=0)
    assert [c["trees"] for c in curve] == [20, 40, 80]
    assert all(c["oob_log_loss"] > 0 for c in curve)
    assert chosen in (20, 40, 80)
    final = curve[-1]["oob_log_loss"]
    first_ok = next(c["trees"] for c in curve if c["oob_log_loss"] <= final * 1.001)
    assert chosen == first_ok


def test_calibrated_model(small):
    _, X, y = small
    model = calibrated_model(X, y, SETTINGS, n_trees=30, seed=0)
    p = model.predict_proba(X)[:, 1]
    assert p.shape == (len(X),) and ((0 <= p) & (p <= 1)).all()
    assert abs(p.mean() - y.mean()) < 0.01  # isotonic calibration keeps the base rate (fails with unshuffled folds)


def test_seed_stability(small):
    _, X, y = small
    s = seed_stability(X, y, SETTINGS, n_trees=30, seeds=(0, 1, 2))
    assert set(s) == {"mean_abs_diff", "passed"}
    assert len(s["mean_abs_diff"]) == 2 and all(d >= 0 for d in s["mean_abs_diff"])
    assert s["passed"] == (max(s["mean_abs_diff"]) < 0.01)


def test_bootstrap_predictions_only_left_out(small):
    _, X, y = small
    assert N_BOOTSTRAP_FORESTS == 20
    P = bootstrap_predictions(X, y, SETTINGS, n_trees=20, n_forests=3)
    assert P.shape == (len(X), 3)
    for s in range(3):
        idx = np.random.default_rng(s).integers(0, len(X), len(X))
        in_bag = np.zeros(len(X), bool)
        in_bag[idx] = True
        assert np.isnan(P[in_bag, s]).all()
        assert not np.isnan(P[~in_bag, s]).any()
        assert 0.30 < (~in_bag).mean() < 0.44
    assert not np.allclose(P[:, 0], P[:, 1], equal_nan=True)


def test_out_of_fold_covers_everyone(small):
    dev, X, y = small
    splits = cv_splits(dev, n_splits=3, n_repeats=1)
    probs = out_of_fold(X, y, SETTINGS, n_trees=20, splits=splits, n_splits=3)
    assert probs.shape == (len(X),) and not np.isnan(probs).any()
    assert ((0 <= probs) & (probs <= 1)).all()
    assert abs(probs.mean() - y.mean()) < 0.02
