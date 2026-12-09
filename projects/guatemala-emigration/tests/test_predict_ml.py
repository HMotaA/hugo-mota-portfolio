"""Acceptance tests for src/predict_ml.py (brief B-009): prediction models (d) boosting and (e) Gaussian process."""

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit

from src import predict_base as pb
from src import predict_ml as ml


def _frame(seed: int = 9) -> pd.DataFrame:
    """6 departments of 10: a nonlinear Services effect, a department-level earlier rate, binomial counts."""
    rng = np.random.default_rng(seed)
    m = 60
    x = pd.DataFrame(rng.normal(size=(m, 12)), columns=pb.INPUTS)
    x[pb.EARLIER] = np.repeat(rng.uniform(2, 12, 6), 10)
    eta = -3.3 + 0.1 * (x[pb.EARLIER] - 6) + 0.6 * np.tanh(2 * x["Services"]) + rng.normal(scale=0.2, size=m)
    n = rng.integers(2000, 20000, size=m)
    return pd.concat([pd.DataFrame({"muni_2002": np.arange(m) + 101, "departamento": np.repeat(np.arange(1, 7), 10)}),
                      x, pd.DataFrame({"y": rng.binomial(n, expit(eta)), "n": n})], axis=1)


def _split() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Department 2 held out."""
    f = _frame()
    return f[f["departamento"] != 2].reset_index(drop=True), f[f["departamento"] == 2].reset_index(drop=True)


def test_constants_and_settings() -> None:
    """Depths, tree cap and step; the boosting settings of amendment 2."""
    assert (ml.DEPTHS, ml.MAX_TREES, ml.STEP) == ((2, 3), 2000, 50)
    g = ml._gbm(3, 700)
    assert (g.learning_rate, g.max_depth, g.n_estimators, g.min_samples_leaf, g.random_state) == (0.05, 3, 700, 40, 0)


def test_two_rows() -> None:
    """Each municipality becomes an emigrant row (label 1, weight k) and an other row (label 0, weight n - k)."""
    x, y, w = ml._two_rows(np.array([[1.0], [2.0]]), np.array([3, 5]), np.array([10, 20]))
    assert x[:, 0].tolist() == [1, 2, 1, 2] and y.tolist() == [1, 1, 0, 0] and w.tolist() == [3, 5, 7, 15]


def test_model_d_pinned() -> None:
    """Inner leave-one-department-out picks depth and tree count; predictions and interval pinned from the reference."""
    tr, te = _split()
    out, notes = ml.model_d(tr, te)
    assert notes == D_NOTES
    assert out["pred"].round(6).tolist() == pytest.approx(D_PRED, rel=1e-4)
    assert out["hi"].round(6).tolist() == pytest.approx(D_HI, rel=1e-4)


def test_model_e_pinned_both_runs() -> None:
    """GP runs: all 12 inputs in the kernel, or earlier emigration only in the linear mean; values pinned."""
    tr, te = _split()
    out, notes = ml.model_e(tr, te, 123, False)
    assert list(notes["length_scales"]) == pb.INPUTS
    assert out["pred"].round(6).tolist() == pytest.approx(E_PRED, rel=1e-3)
    assert out["lo"].round(6).tolist() == pytest.approx(E_LO, rel=1e-3)
    out2, notes2 = ml.model_e(tr, te, 123, True)
    assert pb.EARLIER not in notes2["length_scales"] and len(notes2["length_scales"]) == 11
    assert out2["pred"].round(6).tolist() == pytest.approx(EL_PRED, rel=1e-3)
    assert out2["hi"].round(6).tolist() == pytest.approx(EL_HI, rel=1e-3)


D_NOTES = {'depth': 2, 'trees': 50}
D_PRED = [0.045711, 0.060678, 0.032316, 0.059545, 0.027023, 0.027023, 0.060678, 0.039327, 0.040091, 0.027023]
D_HI = [0.082977, 0.108754, 0.05934, 0.106827, 0.049849, 0.049849, 0.108754, 0.071779, 0.073126, 0.049849]
E_PRED = [0.037608, 0.046577, 0.02532, 0.062664, 0.017102, 0.022225, 0.059437, 0.025473, 0.032562, 0.017032]
E_LO = [0.02895, 0.035853, 0.019662, 0.048338, 0.012967, 0.014143, 0.045935, 0.019904, 0.025526, 0.012579]
EL_PRED = [0.033639, 0.04233, 0.026439, 0.049605, 0.01446, 0.022818, 0.059225, 0.022762, 0.033708, 0.014207]
EL_HI = [0.043625, 0.047358, 0.029806, 0.05413, 0.016781, 0.050801, 0.065181, 0.025254, 0.036569, 0.016691]
