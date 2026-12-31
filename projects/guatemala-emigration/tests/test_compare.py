"""Acceptance tests for src/compare.py (brief B-010): scores, calibration and the comparison rule."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit

from src import compare as cp


def _pred() -> pd.DataFrame:
    """Hand-made held-out predictions: 4 departments of 5; (b) is off by 2 points, (c) by 0.5, the rest by 1."""
    rng = np.random.default_rng(5)
    n = np.full(20, 10000)
    p = rng.uniform(0.02, 0.08, 20)
    y = np.round(p * n).astype(int)
    rows = []
    for m in cp.MODELS:
        off = {"b": 0.02, "c": 0.005}.get(m, 0.01)
        pred = y / n + off
        rows.append(pd.DataFrame({"pred": pred, "lo": pred - 0.03, "hi": pred + 0.03, "modelo": m,
                                  "departamento": np.repeat([1, 2, 3, 4], 5), "muni_2002": np.arange(20) + 101,
                                  "y": y, "n": n}))
    return pd.concat(rows, ignore_index=True)


def test_constants() -> None:
    """Threshold 0.5 points, 2,000 resamples, six model columns in order."""
    assert (cp.THRESHOLD, cp.N_BOOT) == (0.5, 2000)
    assert cp.MODELS == ["a", "b", "c", "d", "e", "e_lineal"]


def test_scores_mae_weights_slope_coverage() -> None:
    """MAE in points, municipality- and household-weighted; pooled logit slope; share inside the 90% interval."""
    pred = _pred()
    pred.loc[(pred["modelo"] == "a") & (pred["muni_2002"] == 101), "n"] = 30000
    pred.loc[(pred["modelo"] == "a") & (pred["muni_2002"] == 101), "y"] = 0
    s = cp.scores(pred).set_index("modelo")
    assert list(s.columns) == ["mae_municipio", "mae_hogar", "pendiente", "cobertura_90", "calibrado"]
    assert s.loc["b", "mae_municipio"] == pytest.approx(2.0) and s.loc["c", "mae_hogar"] == pytest.approx(0.5)
    a = pred[pred["modelo"] == "a"]
    err = (100 * (a["pred"] - a["y"] / a["n"])).abs()
    assert s.loc["a", "mae_hogar"] == pytest.approx(np.average(err, weights=a["n"]))
    assert s.loc["a", "mae_municipio"] == pytest.approx(err.mean())
    assert s.loc["c", "cobertura_90"] == 1.0 and s.loc["a", "cobertura_90"] == pytest.approx(19 / 20)
    c = pred[pred["modelo"] == "c"]
    ol = np.log((c["y"] + 0.5) / (c["n"] - c["y"] + 0.5))
    pl = np.log(c["pred"] / (1 - c["pred"]))
    assert s.loc["c", "pendiente"] == pytest.approx(np.polyfit(pl, ol, 1)[0])
    assert not s.loc["c", "calibrado"]


def test_calibrado_flag_limits() -> None:
    """Calibrated needs slope in 0.8-1.2 and coverage in 0.80-0.97."""
    rng = np.random.default_rng(1)
    n = np.full(200, 5000)
    eta = rng.normal(-3.2, 0.6, 200)
    y = rng.binomial(n, expit(eta))
    pred = pd.concat([pd.DataFrame({"pred": expit(eta), "lo": expit(eta - w), "hi": expit(eta + w), "modelo": m,
                                    "departamento": np.repeat(np.arange(1, 11), 20), "muni_2002": np.arange(200),
                                    "y": y, "n": n}) for m in cp.MODELS for w in [0.12]])
    s = cp.scores(pred).set_index("modelo")
    assert 0.9 < s.loc["a", "pendiente"] < 1.1
    assert 0.8 <= s.loc["a", "cobertura_90"] <= 0.97 and s.loc["a", "calibrado"]


def test_compare_rule_and_interval() -> None:
    """Improvement over (b) in pooled municipality MAE; beats (b) only with >= 0.5 points and interval above 0."""
    out = cp.compare(_pred(), 20261208).set_index("modelo")
    assert list(out.index) == ["a", "c", "d", "e", "e_lineal"]
    assert list(out.columns) == ["mejora_vs_b", "ic_inf", "ic_sup", "supera_b"]
    assert out.loc["c", "mejora_vs_b"] == pytest.approx(1.5) and out.loc["a", "mejora_vs_b"] == pytest.approx(1.0)
    assert out.loc["c", "ic_inf"] == pytest.approx(1.5) and bool(out.loc["c", "supera_b"])
    assert out["supera_b"].tolist() == [True, True, True, True, True]


def test_compare_bootstraps_whole_departments() -> None:
    """A gain only in one department gives a wide interval; the draws resample departments, reproducibly."""
    pred = _pred()
    keep = (pred["modelo"] == "c") & (pred["departamento"] != 1)
    pred.loc[keep, "pred"] = pred.loc[keep, "y"] / pred.loc[keep, "n"] + 0.02
    out = cp.compare(pred, 20261208).set_index("modelo")
    assert out.loc["c", "mejora_vs_b"] == pytest.approx(0.375)
    # 97.5% quantile: draws with department 1 three times of four (probability 0.051) give 1.125
    assert out.loc["c", "ic_inf"] == pytest.approx(0.0) and out.loc["c", "ic_sup"] == pytest.approx(1.125)
    assert not out.loc["c", "supera_b"]
    again = cp.compare(pred, 20261208).set_index("modelo")
    pd.testing.assert_frame_equal(out, again)


def _uneven(seed: int) -> pd.DataFrame:
    """6 departments of uneven size (2 to 12 municipalities) with random errors per model."""
    rng = np.random.default_rng(seed)
    dep = np.repeat(np.arange(1, 7), [2, 4, 6, 8, 10, 12])
    k = len(dep)
    n = rng.integers(2000, 20000, k)
    y = rng.binomial(n, 0.04)
    rows = []
    for m in cp.MODELS:
        pred = y / n + rng.normal(0, 0.02 if m == "b" else 0.01, k)
        rows.append(pd.DataFrame({"pred": pred, "lo": pred - 0.02, "hi": pred + 0.02, "modelo": m, "departamento": dep,
                                  "muni_2002": np.arange(k) + 101, "y": y, "n": n}))
    return pd.concat(rows, ignore_index=True)


def test_compare_pooled_over_municipalities_with_pinned_interval() -> None:
    """Uneven folds: the estimate pools municipalities (not a mean of fold means); interval pinned for the seed."""
    pred = _uneven(3)
    out = cp.compare(pred, 20261208).set_index("modelo")
    e = pred.assign(e=(100 * (pred["pred"] - pred["y"] / pred["n"])).abs())
    diff = e[e["modelo"] == "b"]["e"].to_numpy() - e[e["modelo"] == "d"]["e"].to_numpy()
    assert out.loc["d", "mejora_vs_b"] == pytest.approx(diff.mean())
    assert (out.loc["d", "ic_inf"], out.loc["d", "ic_sup"]) == pytest.approx(D_IC, rel=1e-9)


def test_gain_at_threshold_needs_interval_above_zero() -> None:
    """A 0.5-point gain that comes from one department only does not beat (b): its interval reaches 0."""
    pred = _pred()
    one = (pred["modelo"] == "c") & (pred["departamento"] == 1)
    rest = (pred["modelo"] == "c") & (pred["departamento"] != 1)
    pred.loc[one, "pred"] = pred.loc[one, "y"] / pred.loc[one, "n"]
    pred.loc[rest, "pred"] = pred.loc[rest, "y"] / pred.loc[rest, "n"] + 0.02
    out = cp.compare(pred, 20261208).set_index("modelo")
    assert out.loc["c", "mejora_vs_b"] == pytest.approx(0.5) and out.loc["c", "ic_inf"] == pytest.approx(0.0)
    assert not out.loc["c", "supera_b"]


D_IC = (0.5819941238718034, 1.1827207163471298)


@pytest.mark.parametrize("column", ["y", "n", "pred", "lo", "hi"])
def test_scores_refuse_a_missing_value(column: str) -> None:
    """The published predictions leave out hidden counts: coverage would count each one as outside its interval."""
    pred = _pred().astype({"y": float, "n": float})
    pred.loc[pred.index[0], column] = np.nan
    with pytest.raises(ValueError, match="run it on the complete predictions"):
        cp.scores(pred)


@pytest.mark.parametrize("column", ["y", "n", "pred"])
def test_compare_refuses_a_missing_value(column: str) -> None:
    """A municipality without a count would drop out of the gain in silence; the bounds are not used here."""
    pred = _pred().astype({"y": float, "n": float})
    whole = cp.compare(pred, 20261208)
    pd.testing.assert_frame_equal(cp.compare(pred.drop(columns=["lo", "hi"]), 20261208), whole)
    pred.loc[pred.index[0], column] = np.nan
    with pytest.raises(ValueError, match="run it on the complete predictions"):
        cp.compare(pred, 20261208)


def test_the_published_predictions_are_refused() -> None:
    """The committed file has blank counts (D-35); the published scores come from the complete one."""
    pred = pd.read_csv(Path(__file__).resolve().parents[1] / "reports/prediccion/predicciones.csv")
    for score in (cp.scores, lambda p: cp.compare(p, 20261208)):
        with pytest.raises(ValueError, match="run it on the complete predictions"):
            score(pred)
