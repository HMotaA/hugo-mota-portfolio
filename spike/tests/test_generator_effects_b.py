"""Acceptance tests for brief B-007 (part b: contrasts, bootstrap, report).
Written before implementation; the coder may not edit them."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from spike.src.generator.effects import (
    BOOT_CHUNK,
    BOOT_SEED,
    CONTRASTS,
    N_BOOT,
    _did,
    add_flags,
    contrast,
    history_exact,
    judge,
    public_report,
    recoverability,
    states_of,
)
from spike.src.generator.inputs import load_params, select_inputs
from spike.src.generator.offers import load_offers
from spike.src.generator.sampling import generate_history
from spike.src.generator.traits import generate_traits
from spike.src.profile import load_raw

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bank-additional-full.csv"


@pytest.fixture(scope="module")
def params() -> dict:
    return load_params()


@pytest.fixture(scope="module")
def catalogue() -> dict:
    return load_offers()


@pytest.fixture(scope="module")
def small(params, catalogue):
    inputs = select_inputs(load_raw(RAW).iloc[:3000])
    traits = generate_traits(inputs, params)
    history = generate_history(inputs, traits, catalogue, params)
    states = states_of(inputs, traits)
    exact = history_exact(states, catalogue, params)
    return inputs, traits, history, states, exact


def state(**changes) -> dict:
    base = {"customer_id": 0, "buffer_months": 2.0, "loan": "no", "payday_dom": 27, "digital": True,
            "active_hours": "evening", "literacy": 0.6, "trust": 0.5, "liquidity_need": 0.3,
            "income_eur": 1000.0}
    base.update(changes)
    return base


# ---------- constants (part b) ----------

def test_constants_part_b():
    assert (N_BOOT, BOOT_CHUNK, BOOT_SEED) == (1000, 100, 0)
    assert [c[0] for c in CONTRASTS] == ["P1", "P2", "P3", "P4", "P6", "P1_observable", "P2_observable",
                                         "P3_observable", "P4_observable", "D1", "D2"]
    assert {c[1] for c in CONTRASTS} == {"pattern", "observable", "decoy"}


# ---------- add_flags ----------

def test_add_flags(small, params):
    inputs, traits, history, _, exact = small
    f = add_flags(history, exact, inputs, traits, params)
    needed = {"exposed", "before", "low_literacy", "jargon", "liquidity_high", "lock_12", "not_digital", "call",
              "trusting", "loan_yes", "basic_education", "loan_or_irregular", "few_app_logins", "married",
              "housing_yes", "p_accept", "p_open", "accepted", "opened"}
    assert needed <= set(f.columns)
    assert len(f) == len(history)
    assert f["jargon"].equals(f["clarity"] == "jargon")
    assert not f.loc[f["payday_dom"].isna(), "exposed"].any()


# ---------- _did, contrast, judge ----------

def test_did_formula():
    sums = np.array([1.0, 3.0, 2.0, 8.0])
    counts = np.array([10.0, 10.0, 10.0, 10.0])
    assert _did(sums, counts) == pytest.approx((0.8 - 0.2) - (0.3 - 0.1))


def toy_frame(n_customers=400, effect=0.3, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for cid in range(n_customers):
        cond = cid % 2 == 0
        for m in range(8):
            treat = m % 2 == 0
            p = 0.2 + (effect if cond and treat else 0.0)
            rows.append({"customer_id": cid, "cond": cond, "treat": treat,
                         "obs": float(rng.random() < p), "exact": p})
    return pd.DataFrame(rows)


def test_contrast_recovers_a_known_interaction():
    c = contrast(toy_frame(), "cond", "treat", "obs", "exact")
    assert set(c) == {"sampled", "exact", "lo_99", "hi_99", "lo_999", "hi_999", "cell"}
    assert c["exact"] == pytest.approx(0.3)
    assert c["lo_999"] <= c["lo_99"] <= c["sampled"] <= c["hi_99"] <= c["hi_999"]
    assert c["lo_99"] > 0
    assert c["cell"] == 200 * 4
    again = contrast(toy_frame(), "cond", "treat", "obs", "exact")
    assert again == c  # fixed bootstrap seed


def test_contrast_null_effect_includes_zero():
    c = contrast(toy_frame(effect=0.0), "cond", "treat", "obs", "exact")
    assert c["lo_99"] <= 0 <= c["hi_99"]


def test_judge_rules():
    real = {"exact": 0.05, "lo_999": 0.01, "hi_999": 0.09, "lo_99": 0.02, "hi_99": 0.08}
    assert judge("pattern", real)["passed"] is True
    assert judge("decoy", real)["passed"] is False
    null = {"exact": 0.0, "lo_999": -0.03, "hi_999": 0.03, "lo_99": -0.02, "hi_99": 0.02}
    assert judge("decoy", null)["passed"] is True
    assert judge("observable", null)["passed"] is False
    off = {"exact": 0.2, "lo_999": 0.01, "hi_999": 0.09, "lo_99": 0.02, "hi_99": 0.08}
    assert judge("pattern", off) == {"passed": False, "contains_exact": False, "excludes_zero": True}


# ---------- recoverability and the public report ----------

def test_recoverability_on_a_small_sample(small, params):
    inputs, traits, history, _, exact = small
    results = recoverability(add_flags(history, exact, inputs, traits, params), n_boot=200)
    assert list(results) == [c[0] for c in CONTRASTS]
    assert results["P4"]["passed"] and results["P4"]["sampled"] > 0.4      # strong even at 3,000 customers
    assert results["D1"]["passed"] and results["D2"]["passed"]
    for r in results.values():
        assert r["lo_999"] <= r["hi_999"]


def test_public_report_hides_effect_sizes(small, params):
    inputs, traits, history, _, exact = small
    results = recoverability(add_flags(history, exact, inputs, traits, params), n_boot=50)
    pub = public_report(results)
    assert set(pub) == set(results)
    for row in pub.values():
        assert set(row) == {"kind", "passed", "contains_exact", "excludes_zero", "cell", "verdict"}
        assert all(isinstance(v, (bool, str, int)) for v in row.values())  # flags and counts only
        assert not any(isinstance(v, float) for v in row.values())
    json.dumps(pub)


# ---------- amendment v0.6b: an observable that is real but not visible is reported, not failed ----------

def _r(kind, passed, contains=True, excludes=True):
    return {"kind": kind, "passed": passed, "contains_exact": contains, "excludes_zero": excludes}


def test_verdicts():
    from spike.src.generator.effects import NOT_VISIBLE, verdict
    assert NOT_VISIBLE == "real but not visible in the data"
    assert verdict(_r("observable", True)) == "visible"
    assert verdict(_r("observable", False, excludes=False)) == NOT_VISIBLE
    assert verdict(_r("observable", False, contains=False)) == "estimate wrong"
    assert verdict(_r("pattern", True)) == "real"
    assert verdict(_r("pattern", False, excludes=False)) == "not detectable"
    assert verdict(_r("decoy", True, excludes=False)) == "decoy silent"
    assert verdict(_r("decoy", False)) == "decoy shows an effect"


def test_build_passed():
    from spike.src.generator.effects import build_passed
    ok = {"P1": _r("pattern", True), "P1_observable": _r("observable", True), "D1": _r("decoy", True)}
    assert build_passed(ok, True) is True
    assert build_passed(ok, False) is False                                                    # leak alarm
    assert build_passed({**ok, "P2_observable": _r("observable", False, excludes=False)}, True) is True
    assert build_passed({**ok, "P2_observable": _r("observable", False, contains=False)}, True) is False
    assert build_passed({**ok, "P6": _r("pattern", False, excludes=False)}, True) is False
    assert build_passed({**ok, "D2": _r("decoy", False)}, True) is False
