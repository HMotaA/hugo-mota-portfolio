"""Acceptance tests for brief B-007 (part a: switch-off effects and history replay).
Written before implementation; the coder may not edit them."""

import copy
from pathlib import Path

import numpy as np
import pytest

from spike.src.generator.effects import (
    SWITCH_OFF_EFFECTS,
    SWITCHES,
    history_exact,
    states_of,
    switch_off,
    switch_off_effects,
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
    base = {"late_payments_12m": 0, "revolving": False, "debt_to_income": 0.0, "n_debts": 0, "caution": 0.0,
            "customer_id": 0, "buffer_months": 2.0, "loan": "no", "payday_dom": 27, "digital": True,
            "active_hours": "evening", "literacy": 0.6, "trust": 0.5, "liquidity_need": 0.3,
            "income_eur": 1000.0}
    base.update(changes)
    return base


# ---------- constants (part a) ----------

def test_constants_part_a():
    assert set(SWITCHES) == {"P1_before", "P1_after", "P2", "P3", "P4", "P6", "CB"}
    assert len(SWITCHES["P4"]) == 16
    assert [e[0] for e in SWITCH_OFF_EFFECTS] == ["P1_before", "P1_after", "P2", "P3", "P4_not_digital_call",
                                                  "P4_not_digital_app", "P6", "CB"]


# ---------- switch_off ----------

def test_switch_off_is_a_deep_copy(params):
    before = copy.deepcopy(params)
    off = switch_off(params, "P2")
    assert off["understand"]["P2_low_literacy_jargon"] == 0.0
    assert params == before
    assert switch_off(params, "P6")["understand"]["P6_jargon_multiplier"] == 1.0
    p4 = switch_off(params, "P4")
    assert all(v == 0.0 for table in ("channel_fit", "hour_fit") for row in p4["read"][table].values()
               for v in row.values())
    assert switch_off(params, "CB")["callback"]["probability"] == 0.0


def test_switch_off_effects_on_hand_built_states(catalogue, params):
    states = [state(customer_id=1, literacy=0.3), state(customer_id=2, liquidity_need=0.8),
              state(customer_id=3, buffer_months=0.6, loan="yes"), state(customer_id=4, digital=False,
                                                                         active_hours="morning")]
    eff = switch_off_effects(states, catalogue, params)
    assert set(eff) == {"P1_before", "P1_after", "P2", "P3", "P4_not_digital_call", "P4_not_digital_app",
                        "P6", "CB", "D1", "D2"}
    assert eff["P2"]["n"] == 32 and eff["P2"]["effect_pp"] < -1
    assert eff["P3"]["n"] == 32 and eff["P3"]["effect_pp"] < -3
    assert eff["P1_before"]["n"] == 32 and eff["P1_before"]["effect_pp"] < -1
    assert eff["P1_after"]["effect_pp"] > 0
    assert eff["P4_not_digital_app"]["effect_pp"] < 0
    assert eff["P6"] == {"effect_pp": 0.0, "n": 0}  # nobody is trusting and low-literacy here
    assert eff["D1"] == {"effect_pp": 0.0, "n": 0} and eff["D2"] == {"effect_pp": 0.0, "n": 0}


# ---------- history_exact ----------

def test_history_exact_aligns_with_history(small):
    _, _, history, _, exact = small
    assert list(exact.columns) == ["customer_id", "msg_id", "p_accept", "p_open"]
    assert len(exact) == len(history)
    assert (exact[["customer_id", "msg_id"]].to_numpy() == history[["customer_id", "msg_id"]].to_numpy()).all()
    assert exact["p_accept"].between(0.01, 1).all() and exact["p_open"].between(0, 1).all()
    n = len(history)
    assert abs(history["accepted"].mean() - exact["p_accept"].mean()) < 4 * np.sqrt(0.1 / n) * 4
    assert abs(history["opened"].mean() - exact["p_open"].mean()) < 0.02

