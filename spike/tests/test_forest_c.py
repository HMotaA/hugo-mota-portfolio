"""Acceptance tests for brief B-009c (quality report, curves and the forest command-line run).
Written before implementation; the coder may not edit them."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from spike.src.forest import _label, curves, held_out_quality
from spike.src.forest_cli import run

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bank-additional-full.csv"


def test_held_out_quality():
    rng = np.random.default_rng(0)
    p = rng.uniform(0, 0.4, 5000)
    y = (rng.random(5000) < p).astype(int)
    q = held_out_quality(p, y)
    assert set(q) == {"log_loss", "auc", "pr_auc", "brier", "calibration"}
    assert 0.6 < q["auc"] < 0.9 and 0 < q["brier"] < 0.25 and q["log_loss"] > 0
    deciles = q["calibration"]
    assert len(deciles) == 10
    assert all(set(d) == {"decile", "predicted", "observed", "n"} for d in deciles)
    assert [d["decile"] for d in deciles] == list(range(10))
    assert sum(d["n"] for d in deciles) == 5000
    assert all(abs(d["predicted"] - d["observed"]) < 0.06 for d in deciles)  # well calibrated by design
    assert all(isinstance(d["n"], int) and isinstance(d["predicted"], float) for d in deciles)


def test_label():
    assert _label(None) == "None" and _label(float("nan")) == "None"
    assert _label(4.0) == "4" and _label(4) == "4" and _label("sqrt") == "sqrt" and _label(0.3) == "0.3"


def test_curves():
    res = pd.DataFrame({"max_depth": [4, 4, None, 8], "min_samples_leaf": [5, 50, 50, 200],
                        "mean_log_loss": [0.31, 0.30, 0.29, 0.32]})
    c = curves(res)
    assert c == {"by_max_depth": {"4": 0.30, "None": 0.29, "8": 0.32},
                 "by_min_samples_leaf": {"5": 0.31, "50": 0.29, "200": 0.32}}


def test_run_small(tmp_path):
    report = run(RAW, tmp_path / "forest", tmp_path / "forest.json", n_iter=3, n_repeats=1, search_trees=20,
                 tree_counts=[20, 40], n_forests=2, limit=2000)
    for name in ("oof_predictions.csv.gz", "bootstrap_predictions.csv.gz", "search_results.csv"):
        assert (tmp_path / "forest" / name).exists()
    oof = pd.read_csv(tmp_path / "forest" / "oof_predictions.csv.gz")
    assert list(oof.columns) == ["customer_id", "p_yes"] and len(oof) == 2000
    assert oof["customer_id"].is_unique and not oof["p_yes"].isna().any()
    boot = pd.read_csv(tmp_path / "forest" / "bootstrap_predictions.csv.gz")
    assert list(boot.columns) == ["customer_id", "forest_00", "forest_01"]
    assert 0.3 < boot["forest_00"].notna().mean() < 0.44
    saved = json.loads((tmp_path / "forest.json").read_text())
    assert saved == report
    assert set(report) == {"n_customers", "n_candidates", "n_folds", "chosen", "n_trees", "tree_curve", "curves",
                           "held_out", "stability", "base_rate", "mean_p_yes"}
    assert report["n_customers"] == 2000 and report["n_candidates"] == 3 and report["n_folds"] == 5
    assert report["n_trees"] in (20, 40)
    assert abs(report["mean_p_yes"] - report["base_rate"]) < 0.02


def test_held_out_quality_with_tied_probabilities():
    """Isotonic calibration gives stepped probabilities, so qcut makes fewer than 10 deciles:
    the table must list only non-empty deciles, with no NaN (added after judging B-009c)."""
    p = np.repeat([0.02, 0.05, 0.2, 0.6], [500, 300, 150, 50])
    y = (np.random.default_rng(0).random(1000) < p).astype(int)
    deciles = held_out_quality(p, y)["calibration"]
    assert 1 <= len(deciles) < 10
    assert all(d["n"] > 0 for d in deciles) and sum(d["n"] for d in deciles) == 1000
    assert not any(np.isnan(d["predicted"]) or np.isnan(d["observed"]) for d in deciles)
    json.dumps(deciles, allow_nan=False)
