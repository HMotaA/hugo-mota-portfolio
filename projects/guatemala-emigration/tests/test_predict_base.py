"""Acceptance tests for src/predict_base.py (brief B-007): fold frames, scaling, intervals, baselines (a) and (b)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from scipy.special import expit, logit

from src import predict_base as pb
from src.themes import load_config

ROOT = Path(__file__).resolve().parents[1]


def _frame(seed: int, n_dept: int = 6, per: int = 10) -> pd.DataFrame:
    """Synthetic fold frame: 12 inputs, department-level earlier rate, binomial counts."""
    rng = np.random.default_rng(seed)
    m = n_dept * per
    dep = np.repeat(np.arange(1, n_dept + 1), per)
    x = pd.DataFrame(rng.normal(size=(m, 12)), columns=pb.INPUTS)
    x[pb.EARLIER] = np.repeat(rng.uniform(2, 12, n_dept), per)
    eta = -3.4 + 0.12 * (x[pb.EARLIER] - 6) + 0.3 * x["Services"] + rng.normal(scale=0.3, size=m)
    n = rng.integers(1000, 20000, size=m)
    return pd.concat([pd.DataFrame({"muni_2002": np.arange(m) + 101, "departamento": dep}), x,
                      pd.DataFrame({"y": rng.binomial(n, expit(eta)), "n": n})], axis=1)


def test_constants() -> None:
    """Seed, 90% normal quantile, and the 12 primary inputs in order."""
    assert pb.SEED == 20261208 and pb.Z90 == pytest.approx(1.6448536269514722, abs=1e-15)
    assert pb.INPUTS == ["Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana",
                         "Identity__maya", "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km",
                         "dist_frontera_mx_km"]


def test_emp_logit_and_interval() -> None:
    """Empirical logit with 0.5 added; interval is the inverse logit of mean +- 1.645 SD."""
    assert pb.emp_logit(np.array([0, 5]), np.array([10, 10])) == pytest.approx([np.log(0.5 / 10.5), 0.0])
    out = pb.interval(np.array([-3.0, 0.0]), np.array([0.5, 1.0]))
    assert list(out.columns) == ["pred", "lo", "hi"]
    assert out["pred"].tolist() == pytest.approx(expit([-3.0, 0.0]).tolist())
    assert out["lo"].tolist() == pytest.approx(expit([-3 - 1.6448536269514722 * 0.5, -1.6448536269514722]).tolist())
    assert pb.interval(np.array([1.0]), 0.0)["hi"].iloc[0] == pytest.approx(expit(1.0))


def test_fold_frames_fit_on_training_rows_only() -> None:
    """Real data, Izabal held out: 261 + 5 rows; indices fitted on training rows; held-out inputs cannot move them."""
    data = pd.read_csv(ROOT / "data/derived/dataset_dev.csv")
    geo = pd.read_csv(ROOT / "data/derived/geo_2002.csv")
    cfg = load_config(ROOT / "config/themes.json")
    tr, te = pb.fold_frames(data, geo, cfg, 18)
    assert (len(tr), len(te)) == (261, 5)
    assert list(tr.columns) == ["muni_2002", "departamento", *pb.INPUTS, "y", "n"]
    assert set(te["departamento"]) == {18} and 18 not in set(tr["departamento"])
    assert tr["Services"].mean() == pytest.approx(0, abs=1e-12)
    assert te["y"].tolist() == data.loc[data["departamento"] == 18, "hogares_emig_2008_2018"].tolist()
    moved = data.copy()
    num = [c for c in data.columns if c.startswith(("b2__", "b3__", "a7__", "d5__"))]
    moved.loc[moved["departamento"] == 18, num] = moved.loc[moved["departamento"] == 18, num] * 3
    tr2, _ = pb.fold_frames(moved, geo, cfg, 18)
    pd.testing.assert_frame_equal(tr, tr2)


def test_standardise_uses_training_statistics() -> None:
    """Training columns get mean 0 and SD 1 (ddof 0); held-out rows use the training mean and SD."""
    tr, te = pd.DataFrame({"u": [1.0, 2.0, 3.0, 6.0]}), pd.DataFrame({"u": [3.0, 10.0]})
    a, b = pb.standardise(tr, te, ["u"])
    sd = np.std([1, 2, 3, 6])
    assert a[:, 0] == pytest.approx((np.array([1, 2, 3, 6]) - 3) / sd)
    assert b[:, 0] == pytest.approx((np.array([3, 10]) - 3) / sd)


def test_model_a_pooled_share_and_residual_sd() -> None:
    """(a): household-weighted training share for every held-out row; SD of the training logit residuals (ddof 1)."""
    f = _frame(1)
    tr, te = f[f["departamento"] != 2], f[f["departamento"] == 2]
    out = pb.model_a(tr, te)
    p = tr["y"].sum() / tr["n"].sum()
    sd = np.std(pb.emp_logit(tr["y"], tr["n"]) - logit(p), ddof=1)
    assert out["pred"].tolist() == pytest.approx([p] * 10)
    assert out["lo"].iloc[0] == pytest.approx(expit(logit(p) - 1.6448536269514722 * sd))


def test_model_b_binomial_glm_on_earlier_rate() -> None:
    """(b): binomial logit GLM on the earlier rate; recovers the synthetic slope; interval from residual SD (ddof 1)."""
    f = _frame(2, n_dept=10, per=12)
    tr, te = f[f["departamento"] != 3], f[f["departamento"] == 3]
    out = pb.model_b(tr, te)
    x = sm.add_constant(tr[[pb.EARLIER]].to_numpy())
    fit = sm.GLM(np.column_stack([tr["y"], tr["n"] - tr["y"]]), x, family=sm.families.Binomial()).fit()
    assert fit.params[1] == pytest.approx(0.12, abs=0.03)
    eta = fit.params[0] + fit.params[1] * te[pb.EARLIER].to_numpy()
    assert out["pred"].to_numpy() == pytest.approx(expit(eta))
    sd = np.std(pb.emp_logit(tr["y"], tr["n"]) - x @ fit.params, ddof=1)
    assert out["hi"].to_numpy() == pytest.approx(expit(eta + 1.6448536269514722 * sd))
