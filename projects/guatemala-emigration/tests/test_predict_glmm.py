"""Acceptance tests for src/predict_glmm.py and src/glmm_pred.R (brief B-008): prediction model (c)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit

from src import predict_base as pb
from src.predict_glmm import model_c

ROOT = Path(__file__).resolve().parents[1]
R_SCRIPT = ROOT / "src/glmm_pred.R"


def _frame() -> pd.DataFrame:
    """8 departments of 8, interleaved on a line: spatial pattern, Services effect, municipal and department noise."""
    rng = np.random.default_rng(7)
    m = 64
    x = pd.DataFrame(rng.normal(size=(m, 12)), columns=pb.INPUTS)
    x[pb.EARLIER] = np.tile(rng.uniform(2, 12, 8), 8)
    eta = -3.3 + 0.4 * x["Services"] + 0.5 * np.sin(np.arange(m) / 6) + rng.normal(scale=0.5, size=m)
    eta = eta + np.tile(rng.normal(scale=0.6, size=8), 8)
    n = rng.integers(2000, 20000, size=m)
    return pd.concat([pd.DataFrame({"muni_2002": np.arange(m) + 101, "departamento": np.tile(np.arange(1, 9), 8)}),
                      x, pd.DataFrame({"y": rng.binomial(n, expit(eta)), "n": n})], axis=1)


def _neighbours(path: Path) -> Path:
    """Each municipality linked to the next two on the line (10 km); one 150 km link that the cap must drop."""
    a = np.arange(101, 165)
    rows = [(i, i + 1, 10.0) for i in a[:-1]] + [(i, i + 2, 10.0) for i in a[:-2]] + [(101, 140, 150.0)]
    pd.DataFrame(rows, columns=["muni_a", "muni_b", "km"]).to_csv(path, index=False)
    return path


@pytest.mark.needs_r
def test_model_c_shapes_and_interval(tmp_path: Path) -> None:
    """Held-out department (a factor level unseen in training) gets finite predictions inside their intervals."""
    f = _frame()
    tr, te = f[f["departamento"] != 4].reset_index(drop=True), f[f["departamento"] == 4].reset_index(drop=True)
    out = model_c(tr, te, R_SCRIPT, _neighbours(tmp_path / "nb.csv"))
    assert list(out.columns) == ["pred", "lo", "hi"] and len(out) == 8
    assert np.isfinite(out.to_numpy()).all()
    assert ((out["lo"] < out["pred"]) & (out["pred"] < out["hi"])).all()


@pytest.mark.needs_r
def test_model_c_pinned_reference_values(tmp_path: Path) -> None:
    """Values pinned from the reference: fixed part only, variance = fixed + department + municipality + spatial."""
    f = _frame()
    tr, te = f[f["departamento"] != 4].reset_index(drop=True), f[f["departamento"] == 4].reset_index(drop=True)
    out = model_c(tr, te, R_SCRIPT, _neighbours(tmp_path / "nb.csv"))
    assert out["pred"].round(6).tolist() == pytest.approx(PRED, rel=1e-3)
    assert out["lo"].round(6).tolist() == pytest.approx(LO, rel=1e-3)
    assert out["hi"].round(6).tolist() == pytest.approx(HI, rel=1e-3)


PRED = [0.031446, 0.024305, 0.017653, 0.02989, 0.027641, 0.038506, 0.023838, 0.041258]
LO = [0.006857, 0.005266, 0.003603, 0.006396, 0.00564, 0.007956, 0.005009, 0.008905]
HI = [0.132454, 0.10492, 0.081988, 0.128531, 0.12471, 0.16666, 0.105907, 0.170893]
