"""B-013e2: simulator checks 1-3 (spike/src/checks/checks.py) on hand-built arrays."""

import numpy as np
import pytest

from spike.src.checks.checks import (
    MAX_BIAS,
    MIN_ROBUST,
    contrasts,
    estimation_check,
    label_check,
    logit,
    structural_acceptance,
    structural_check,
)

SHAPE = (2, 4, 2, 2, 2, 2)          # 2 types x channel, timing, clarity, lock-in, rate


def cells(rng):
    R = rng.uniform(0.2, 0.6, (2, 4, 2))
    S = rng.uniform(0.02, 0.2, SHAPE)
    B = rng.uniform(0.0, 0.02, (2, 4))
    return R, S, B


def test_structural_acceptance_formula():
    R, S, B = cells(np.random.default_rng(0))
    A = structural_acceptance(R, S, B)
    assert A.shape == SHAPE
    assert A[1, 2, 1, 0, 1, 0] == pytest.approx(R[1, 2, 1] * S[1, 2, 1, 0, 1, 0] + (1 - R[1, 2, 1]) * B[1, 2])


def test_structural_check_zero_bias_when_the_model_is_exact():
    R, S, B = cells(np.random.default_rng(1))
    out = structural_check({"R": R, "S": S, "B": B, "truth": structural_acceptance(R, S, B)})
    assert out["max_abs_bias"] == pytest.approx(0, abs=1e-9) and out["passed"]
    assert out["n_cells"] == 128 and out["sigma_model"] == pytest.approx(0, abs=1e-9)


def test_structural_check_fails_and_sets_sigma_from_the_largest_bias():
    R, S, B = cells(np.random.default_rng(2))
    A = structural_acceptance(R, S, B)
    truth = 1 / (1 + np.exp(-(logit(A) - 0.3)))           # every cell biased by +0.3 logit
    out = structural_check({"R": R, "S": S, "B": B, "truth": truth})
    assert out["max_abs_bias"] == pytest.approx(0.3, abs=1e-6) and out["max_abs_bias"] > MAX_BIAS
    assert not out["passed"]
    assert out["sigma_model"] == pytest.approx(0.3 / 1.645, abs=1e-6)


def test_contrasts_are_marginal_differences():
    A = np.zeros(SHAPE)
    A[:, 1] = 0.05                                          # channel level 1 is 5 points higher everywhere
    c = contrasts(A)
    assert len(c) == 6 + 1 + 1 + 1 + 1                      # 6 channel pairs, then one per binary key
    np.testing.assert_allclose(c["channel:0-1"], [-0.05, -0.05])
    np.testing.assert_allclose(c["timing:0-1"], [0.0, 0.0])
    assert contrasts(np.zeros((7, *SHAPE)))["rate_pct:0-1"].shape == (7, 2)


def test_estimation_check_passes_on_well_calibrated_draws():
    rng = np.random.default_rng(3)
    truth = structural_acceptance(*cells(rng))
    draws = truth[None] + rng.normal(0, 0.004, (400, *SHAPE))
    out = estimation_check(draws, truth)
    assert out["n_contrasts"] == 20 and out["sign_agreement"] == 1.0
    assert 0.80 <= out["coverage_90"] <= 1.0


def test_estimation_check_fails_when_overconfident():
    rng = np.random.default_rng(4)
    truth = structural_acceptance(*cells(rng))
    draws = truth[None] + 0.01 + rng.normal(0, 1e-5, (200, *SHAPE))   # shifted and far too narrow
    draws[:, :, 0] += 0.02
    out = estimation_check(draws, truth)
    assert out["coverage_90"] < 0.80 and not out["passed"]


def test_label_check_no_evidence_below_ten_robust_calls():
    rng = np.random.default_rng(5)
    truth = structural_acceptance(*cells(rng))
    draws = np.repeat(truth[None], 50, axis=0)              # no uncertainty: every call Robust and right
    out = label_check(draws, truth)
    assert out["by_label"]["Robust"]["calls"] == 8 < MIN_ROBUST   # 2 types x 4 decisions
    assert out["status"] == "no evidence" and not out["passed"]


def test_label_check_counts_wrong_robust_calls():
    rng = np.random.default_rng(6)
    truth = np.tile(structural_acceptance(*cells(rng)), (3, 1, 1, 1, 1, 1))   # 6 types: 24 calls
    draws = np.repeat(truth[None], 50, axis=0)
    draws[:, :, 0] += 0.2                                   # the draws now wrongly favour channel "app"
    truth[:, 1] += 0.1                                      # while channel "call" is truly best
    out = label_check(draws, truth)
    chan = [c for c in out["calls"] if c["decision"] == "channel"]
    assert all(c["label"] == "Robust" and not c["right"] for c in chan)
    assert out["by_label"]["Robust"]["calls"] == 24
    assert out["status"] == "fail"
