"""Acceptance tests for brief B-012c (planted-rule numbers live in sealed/params.json).
Written before implementation; the coder may not edit them."""

import copy

import pytest

from spike.src.generator import effects
from spike.src.generator.inputs import load_params
from spike.src.generator.offers import load_offers, send_context
from spike.src.generator.response import p1_phase, p_fit


@pytest.fixture(scope="module")
def params() -> dict:
    return load_params()


@pytest.fixture(scope="module")
def catalogue() -> dict:
    return load_offers()


def state(**changes) -> dict:
    base = {"late_payments_12m": 0, "revolving": False, "debt_to_income": 0.0, "n_debts": 0, "caution": 0.0,
            "customer_id": 0, "buffer_months": 0.6, "loan": "yes", "payday_dom": 27, "digital": True,
            "active_hours": "evening", "literacy": 0.6, "trust": 0.5, "liquidity_need": 0.8, "income_eur": 1000.0}
    base.update(changes)
    return base


def offer(catalogue, **want):
    defaults = {"rate_pct": 2.0, "clarity": "plain", "lock_in_months": 3, "timing": "before_payday", "channel": "app"}
    defaults.update(want)
    return next(o for o in catalogue["offers"] if all(o[k] == v for k, v in defaults.items()))


def test_params_hold_the_planted_numbers(params):
    assert params["P1_payday_window"]["days_before_max"] == 5
    assert params["P1_payday_window"]["days_after_max"] == 3
    assert params["fit"]["P3_lock_in_months"] == 12


def test_p1_window_comes_from_params(params, catalogue):
    s = state()
    ctx = send_context(s, offer(catalogue), catalogue)  # 3 days before payday
    assert p1_phase(s, ctx, params) == "before"
    narrow = copy.deepcopy(params)
    narrow["P1_payday_window"]["days_before_max"] = 2
    assert p1_phase(s, ctx, narrow) == "none"
    after = send_context(s, offer(catalogue, timing="after_payday"), catalogue)  # 2 days after
    assert p1_phase(s, after, params) == "after"
    short = copy.deepcopy(params)
    short["P1_payday_window"]["days_after_max"] = 1
    assert p1_phase(s, after, short) == "none"


def test_lock_in_dealbreaker_comes_from_params(params, catalogue):
    s = state()
    o3 = offer(catalogue, lock_in_months=3, timing="after_payday")
    ctx = send_context(s, o3, catalogue)
    normal = p_fit(s, o3, ctx, params)
    moved = copy.deepcopy(params)
    moved["fit"]["P3_lock_in_months"] = 3
    assert p_fit(s, o3, ctx, moved) < normal / 2


def test_check_constants():
    assert effects.LONG_LOCK_IN_MONTHS == 12
    assert effects.FEW_APP_LOGINS_PER_MONTH == 2
