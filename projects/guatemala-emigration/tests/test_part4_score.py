"""Acceptance tests for src/part4_score.py (brief B-031): scores, calibration and the pre-registered winner rule."""

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit

from src import part4_score as sc


def test_constants() -> None:
    """Values from prereg-part4 §3-§4."""
    assert (sc.CLIP, sc.N_COMPARE, sc.MARGIN, sc.INTERCEPT) == (1e-12, 2000, 0.01, 0.1)
    assert sc.ORDER == ["logistica", "boosting", "mlp"] and sc.SLOPE == (0.9, 1.1)


def test_loss_terms_and_clip() -> None:
    """Binomial log-loss numerator per cell; p = 0 or 1 clipped, never infinite."""
    got = sc.loss_terms(np.array([0.1, 0.0, 1.0]), np.array([10.0, 5.0, 5.0]), np.array([2.0, 1.0, 0.0]))
    assert got[0] == pytest.approx(-(2 * np.log(0.1) + 8 * np.log(0.9)))
    assert got[1] == pytest.approx(-np.log(1e-12)) and got[2] == pytest.approx(-5 * np.log(1e-12), rel=1e-6)


def test_scores_perfect_and_miscalibrated() -> None:
    """Expected counts give slope 1, intercept 0; doubling the logit gives slope 0.5; a shift gives the intercept."""
    p = expit(np.linspace(-5, -1, 40))
    py = np.full(40, 1e6)
    ev = p * py
    s = sc.scores(p, py, ev)
    assert s["pendiente"] == pytest.approx(1, abs=1e-6) and s["intercepto"] == pytest.approx(0, abs=1e-6)
    assert s["calibrado"] is True
    assert s["log_loss"] == pytest.approx(sc.loss_terms(p, py, ev).sum() / py.sum())
    assert s["brier"] == pytest.approx(((ev * (1 - p) ** 2) + (py - ev) * p**2).sum() / py.sum())
    lp = np.log(p / (1 - p))
    twice = sc.scores(expit(2 * lp), py, ev)
    assert twice["pendiente"] == pytest.approx(0.5, abs=1e-4) and twice["calibrado"] is False
    shift = sc.scores(expit(lp - 0.2), py, ev)
    assert shift["intercepto"] == pytest.approx(0.2, abs=1e-4) and shift["calibrado"] is False
    edge = sc.scores(expit(lp - 0.099), py, ev)
    assert edge["calibrado"] is True


def test_by_department() -> None:
    """Sums per department, sorted by code."""
    d = sc.by_department(np.array([0.5, 0.5, 0.1]), np.array([2.0, 2.0, 1.0]), np.array([1.0, 1.0, 0.0]),
                         np.array([7, 3, 7]))
    assert d["dep"].tolist() == [3, 7] and d["py"].tolist() == [2.0, 3.0]
    assert d["num"].tolist() == pytest.approx([2 * np.log(2), 2 * np.log(2) - np.log(0.9)])


def test_draws() -> None:
    """N_COMPARE successive integers(0, n, n) calls on the given generator."""
    got = sc.draws(np.random.default_rng(3), 18)
    rng = np.random.default_rng(3)
    assert got.shape == (2000, 18)
    assert np.array_equal(got[0], rng.integers(0, 18, 18)) and np.array_equal(got[1], rng.integers(0, 18, 18))


def _dept(nums: list[float], pys: list[float]) -> pd.DataFrame:
    """Build a by-department frame."""
    return pd.DataFrame({"dep": range(len(nums)), "num": nums, "py": pys})


def test_compare_ratio_of_sums_and_rule() -> None:
    """Resample L is a ratio of sums; the challenger needs lower bound > 0 and D >= 1% of the incumbent's L."""
    idx = np.array([[0, 0, 1], [1, 2, 2], [0, 1, 2]])
    inc, ch = _dept([10.0, 20.0, 30.0], [100.0, 100.0, 200.0]), _dept([9.0, 19.0, 29.0], [100.0, 100.0, 200.0])
    got = sc.compare(inc, ch, idx)
    boot = [(40 - 37) / 300, (80 - 77) / 500, (60 - 57) / 400]
    assert got["d"] == pytest.approx(60 / 400 - 57 / 400)
    assert (got["ic_inf"], got["ic_sup"]) == pytest.approx(tuple(np.percentile(boot, [2.5, 97.5])))
    assert got["gana"] is (got["ic_inf"] > 0 and got["d"] >= 0.01 * 60 / 400)
    small = sc.compare(inc, _dept([9.95, 19.95, 29.95], [100.0, 100.0, 200.0]), idx)
    assert small["ic_inf"] > 0 and small["gana"] is False
    # better on departments 0-1, worse on 2: D clears the 1% margin but a resample of only department 2 is negative
    mixed = sc.compare(inc, _dept([5.0, 10.0, 31.0], [100.0, 100.0, 200.0]),
                       np.array([[2, 2, 2], [0, 1, 2], [0, 0, 1]]))
    assert mixed["d"] >= 0.01 * 60 / 400 and mixed["ic_inf"] < 0 and mixed["gana"] is False
    worse = sc.compare(inc, _dept([12.0, 22.0, 32.0], [100.0, 100.0, 200.0]), idx)
    assert worse["ic_sup"] < 0 and worse["gana"] is False


def test_winner_order_and_qualification() -> None:
    """Incumbent starts at logistic; a winning challenger becomes the incumbent; disqualified models are skipped."""
    idx = sc.draws(np.random.default_rng(0), 3)
    py = [100.0, 100.0, 200.0]
    dept = {"logistica": _dept([10.0, 20.0, 30.0], py), "boosting": _dept([9.0, 18.0, 27.0], py),
            "mlp": _dept([8.95, 17.95, 26.95], py)}
    w, steps = sc.winner(dept, {"logistica": True, "boosting": True, "mlp": True}, idx)
    assert w == "boosting" and [(s["titular"], s["retador"]) for s in steps] == [("logistica", "boosting"),
                                                                              ("boosting", "mlp")]
    w2, steps2 = sc.winner(dept, {"logistica": True, "boosting": False, "mlp": True}, idx)
    assert w2 == "mlp" and [(s["titular"], s["retador"]) for s in steps2] == [("logistica", "mlp")]
    w3, steps3 = sc.winner(dept, {"logistica": False, "boosting": False, "mlp": True}, idx)
    assert (w3, steps3) == ("mlp", [])
    with pytest.raises(ValueError, match="no qualified model"):
        sc.winner(dept, {"logistica": False, "boosting": False, "mlp": False}, idx)


def test_predictions_that_are_too_high_are_not_calibrated_either() -> None:
    """The intercept's limit holds on both sides: a shift of +0.2 fails as one of -0.2 does, +0.099 passes."""
    lp = np.linspace(-5, -1, 40)
    py = np.full(40, 1e6)
    high = sc.scores(expit(lp + 0.2), py, expit(lp) * py)
    assert high["intercepto"] == pytest.approx(-0.2, abs=1e-4)
    assert high["calibrado"] is False
    assert sc.scores(expit(lp + 0.099), py, expit(lp) * py)["calibrado"] is True
