"""Acceptance tests for src/part4_ml.py (brief B-032): encodings, weighted rows and the two scikit-learn models."""

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit

from src import part4_ml as ml
from src.predict_base import INPUTS

KEYS = ["sex", "size_b"]


def _frame(rng: np.random.Generator, n_muni: int, py: int) -> tuple[pd.DataFrame, np.ndarray]:
    """Cells from a known model (sex and size effects, one input); returns the frame and the true probabilities."""
    rows, truth = [], []
    for _ in range(n_muni):
        x = rng.normal(0, 1, len(INPUTS))
        for sex in (1, 2):
            for size in ("1-2", "3-4", "7+"):
                p = expit(-3 + 0.8 * (sex == 2) + 0.5 * (size == "7+") + 0.4 * x[0])
                rows.append({"sex": sex, "size_b": size, **dict(zip(INPUTS, x, strict=True)), "py": py,
                             "ev": int(rng.binomial(py, p))})
                truth.append(p)
    return pd.DataFrame(rows), np.array(truth)


def test_levels_and_codes() -> None:
    """Sorted levels from training; codes by position; an unseen value is NaN; INPUTS follow the keys."""
    tr = pd.DataFrame({"sex": [2, 1, 2], "size_b": ["7+", "1-2", "3-4"], **{c: [0.0, 1.0, 2.0] for c in INPUTS}})
    lv = ml.levels(tr, KEYS)
    assert lv == {"sex": [1, 2], "size_b": ["1-2", "3-4", "7+"]}
    te = pd.DataFrame({"sex": [1, 3], "size_b": ["5-6", "7+"], **{c: [5.0, 6.0] for c in INPUTS}})
    got = ml.codes(te, KEYS, lv)
    assert got.shape == (2, 2 + len(INPUTS))
    assert got[0, 0] == 0 and np.isnan(got[1, 0]) and np.isnan(got[0, 1]) and got[1, 1] == 2
    assert got[:, 2:].tolist() == [[5.0] * len(INPUTS), [6.0] * len(INPUTS)]


def test_onehot() -> None:
    """Indicators in level order; unseen value gives all zeros; INPUTS follow."""
    lv = {"sex": [1, 2], "size_b": ["1-2", "3-4", "7+"]}
    te = pd.DataFrame({"sex": [2, 3], "size_b": ["1-2", "x"], **{c: [1.5, 2.5] for c in INPUTS}})
    got = ml.onehot(te, KEYS, lv)
    assert got.shape == (2, 5 + len(INPUTS))
    assert got[:, :5].tolist() == [[0, 1, 1, 0, 0], [0, 0, 0, 0, 0]]
    assert got[1, 5:].tolist() == [2.5] * len(INPUTS)


def test_rows() -> None:
    """Label-0 rows for every cell (weight py - ev), label-1 rows only where ev > 0, weights scaled to mean 1."""
    x = np.array([[1.0], [2.0], [3.0]])
    xx, yy, ww = ml.rows(x, np.array([10.0, 5.0, 4.0]), np.array([2.0, 0.0, 4.0]))
    assert xx[:, 0].tolist() == [1.0, 2.0, 3.0, 1.0, 3.0] and yy.tolist() == [0, 0, 0, 1, 1]
    raw = np.array([8.0, 5.0, 0.0, 2.0, 4.0])
    assert ww == pytest.approx(raw / raw.mean())


def test_fit_hgb_settings_and_fit() -> None:
    """Prereg settings; categorical columns first; predictions close to the truth on a large synthetic set."""
    rng = np.random.default_rng(0)
    tr, _ = _frame(rng, 60, 20_000)
    te, truth = _frame(rng, 10, 1)
    lv = ml.levels(tr, KEYS)
    xx, yy, ww = ml.rows(ml.codes(tr, KEYS, lv), tr["py"].to_numpy(float), tr["ev"].to_numpy(float))
    m = ml.fit_hgb(xx, yy, ww, len(KEYS))
    params = m.get_params()
    assert (params["max_iter"], params["learning_rate"], params["max_leaf_nodes"]) == (300, 0.1, 31)
    assert params["early_stopping"] is False and params["random_state"] == 0
    assert list(params["categorical_features"]) == [0, 1]
    p = m.predict_proba(ml.codes(te, KEYS, lv))[:, 1]
    assert np.abs(p - truth).mean() < 0.01


def test_fit_mlp_settings_and_seeds() -> None:
    """One MLP per seed, in order, with the prereg settings; different seeds give different fits."""
    rng = np.random.default_rng(1)
    tr, _ = _frame(rng, 30, 5_000)
    lv = ml.levels(tr, KEYS)
    xx, yy, ww = ml.rows(ml.onehot(tr, KEYS, lv), tr["py"].to_numpy(float), tr["ev"].to_numpy(float))
    with pytest.warns(Warning):
        models = ml.fit_mlp(xx, yy, ww, [11, 22])
    assert [m.get_params()["random_state"] for m in models] == [11, 22]
    want = {"hidden_layer_sizes": (64, 32), "activation": "relu", "solver": "adam", "learning_rate_init": 0.001,
            "alpha": 0.0001, "batch_size": 8192, "max_iter": 20, "early_stopping": False}
    assert all({k: m.get_params()[k] for k in want} == want for m in models)
    a, b = (m.predict_proba(xx[:50])[:, 1] for m in models)
    assert not np.allclose(a, b)
    assert all(m.n_iter_ == 20 for m in models)
