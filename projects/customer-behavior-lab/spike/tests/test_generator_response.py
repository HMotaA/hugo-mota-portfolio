"""Acceptance tests for brief B-005 (offers, send context, pure response probabilities).
Written before implementation; the coder may not edit them."""

import copy
import datetime as dt
import itertools
import math
from pathlib import Path

import numpy as np
import pytest

from spike.src.generator.inputs import load_params
from spike.src.generator.offers import (
    LATE_READ_DAYS,
    OFFERS_FILE,
    SPENDING_SHARE,
    actual_payday,
    late_context,
    load_offers,
    payday_distances,
    send_context,
)
from spike.src.generator.response import (
    p1_phase,
    p_accept,
    p_callback,
    p_consolidation_fit,
    p_consolidation_interest,
    p_decide,
    p_fit,
    p_inertia,
    p_read,
    p_understand,
    p_understand_partial,
)

ROOT = Path(__file__).resolve().parents[2]


def sig(x: float) -> float:
    return 1 / (1 + math.exp(-x))


@pytest.fixture(scope="module")
def params() -> dict:
    return load_params()


@pytest.fixture(scope="module")
def catalogue() -> dict:
    return load_offers()


def state(**changes) -> dict:
    base = {"late_payments_12m": 0, "revolving": False, "debt_to_income": 0.0, "n_debts": 0, "caution": 0.0,
            "buffer_months": 2.0, "loan": "no", "payday_dom": 27, "digital": True,
            "active_hours": "evening", "literacy": 0.6, "trust": 0.5, "liquidity_need": 0.3,
            "income_eur": 1000.0}
    base.update(changes)
    return base


def offer(catalogue, **want) -> dict:
    defaults = {"rate_pct": 2.0, "clarity": "plain", "lock_in_months": 3,
                "timing": "after_payday", "channel": "app"}
    defaults.update(want)
    matches = [o for o in catalogue["offers"] if all(o[k] == v for k, v in defaults.items())]
    assert len(matches) == 1
    return matches[0]


def accept(s, o, catalogue, params) -> float:
    ctx = send_context(s, o, catalogue)
    return p_accept(s, o, ctx, late_context(s, ctx), params)


# ---------- offers.json ----------

def test_offer_catalogue(catalogue):
    assert OFFERS_FILE == ROOT / "config" / "offers.json"
    offers = catalogue["offers"]
    assert len(offers) == 64
    assert [o["offer_id"] for o in offers] == list(range(64))
    combos = {(o["rate_pct"], o["clarity"], o["lock_in_months"], o["timing"], o["channel"]) for o in offers}
    assert combos == set(itertools.product([2.0, 3.0], ["plain", "jargon"], [3, 12],
                                           ["before_payday", "after_payday"],
                                           ["app", "sms", "email", "call"]))
    assert all(o["fees_eur"] == 0 and o["min_amount_eur"] == 500 for o in offers)
    assert catalogue["reference_month"] == "2025-10"


# ---------- calendar ----------

def test_actual_payday_moves_weekends_back_to_friday():
    assert actual_payday(2025, 10, 25) == dt.date(2025, 10, 24)  # Saturday -> Friday
    assert actual_payday(2025, 10, 26) == dt.date(2025, 10, 24)  # Sunday -> Friday
    assert actual_payday(2025, 10, 27) == dt.date(2025, 10, 27)  # Monday stays
    assert actual_payday(2025, 10, 4) == dt.date(2025, 10, 3)
    assert actual_payday(2025, 9, 28) == dt.date(2025, 9, 26)
    assert actual_payday(2025, 2, 31) == dt.date(2025, 2, 28)    # clamped to the month's last day


def test_payday_distances():
    assert payday_distances(dt.date(2025, 10, 21), 25) == (26, 3)  # Sep 25 (Thu) .. Oct 24 (Fri)
    assert payday_distances(dt.date(2025, 10, 27), 27) == (0, 31)  # payday itself counts as day 0


def test_send_context_salary(catalogue):
    s = state(payday_dom=27, buffer_months=0.6)
    before = send_context(s, offer(catalogue, timing="before_payday"), catalogue)
    after = send_context(s, offer(catalogue, timing="after_payday", channel="call"), catalogue)
    assert before["send_date"] == dt.date(2025, 10, 24)
    assert (before["days_since_payday"], before["days_to_payday"]) == (28, 3)
    assert before["balance_ratio"] == pytest.approx(0.6 + max(0.0, 1 - 28 / 30))
    assert before["balance_eur"] == pytest.approx(before["balance_ratio"] * SPENDING_SHARE * 1000.0)
    assert before["hour"] == 19
    assert after["send_date"] == dt.date(2025, 10, 29)
    assert after["days_since_payday"] == 2
    assert after["balance_ratio"] == pytest.approx(0.6 + 1 - 2 / 30)
    assert after["hour"] == 10


def test_send_context_pension_and_irregular(catalogue):
    p = send_context(state(payday_dom=8), offer(catalogue, timing="before_payday"), catalogue)
    assert p["send_date"] == dt.date(2025, 10, 5)
    irr = state(payday_dom=None, buffer_months=1.2)
    b = send_context(irr, offer(catalogue, timing="before_payday"), catalogue)
    a = send_context(irr, offer(catalogue, timing="after_payday"), catalogue)
    assert b["send_date"] == dt.date(2025, 10, 12) and a["send_date"] == dt.date(2025, 10, 17)
    assert b["days_since_payday"] is None and b["days_to_payday"] is None
    assert b["balance_ratio"] == pytest.approx(1.7)


def test_late_context_moves_two_days(catalogue):
    s = state(payday_dom=27)
    ctx = send_context(s, offer(catalogue, timing="after_payday"), catalogue)
    late = late_context(s, ctx)
    assert LATE_READ_DAYS == 2
    assert late["send_date"] == ctx["send_date"] + dt.timedelta(days=2)
    assert late["days_since_payday"] == ctx["days_since_payday"] + 2
    assert late["balance_eur"] == ctx["balance_eur"]  # balance is taken at the send date


# ---------- P1 phase ----------

def test_p1_phase(catalogue, params):
    exposed = state(buffer_months=0.6, loan="yes", payday_dom=27)
    before = send_context(exposed, offer(catalogue, timing="before_payday"), catalogue)
    after = send_context(exposed, offer(catalogue, timing="after_payday"), catalogue)
    assert p1_phase(exposed, before, params) == "before"
    assert p1_phase(exposed, after, params) == "after"
    assert p1_phase(exposed, late_context(exposed, after), params) == "none"  # 4 days after
    for safe in [state(buffer_months=1.5, loan="yes"), state(buffer_months=0.6, loan="no"),
                 state(buffer_months=0.6, loan="yes", payday_dom=None)]:
        ctx = send_context(safe, offer(catalogue, timing="before_payday"), catalogue)
        assert p1_phase(safe, ctx, params) == "none"


# ---------- stage probabilities: exact values ----------

def test_p_read_exact(catalogue, params):
    o_app = offer(catalogue, channel="app")
    ctx = send_context(state(), o_app, catalogue)
    assert p_read(state(), o_app, ctx, params) == pytest.approx(sig(-0.8 + 1.0 + 0.3))  # a_read -0.8 (v0.6)
    o_call = offer(catalogue, channel="call")
    s = state(digital=False, active_hours="morning")
    assert p_read(s, o_call, send_context(s, o_call, catalogue), params) == pytest.approx(sig(-0.8 + 0.8 + 0.6))
    exposed = state(buffer_months=0.6, loan="yes")
    o_b = offer(catalogue, timing="before_payday")
    ctx_b = send_context(exposed, o_b, catalogue)
    assert p_read(exposed, o_b, ctx_b, params) == pytest.approx(sig(-0.8 + 1.3 - 1.5))


def test_p_understand_exact(catalogue, params):
    plain, jargon = offer(catalogue, clarity="plain"), offer(catalogue, clarity="jargon")
    assert p_understand(state(), plain, params) == pytest.approx(sig(1.5))
    assert p_understand(state(literacy=0.6), jargon, params) == pytest.approx(sig(1.0))
    assert p_understand(state(literacy=0.3), jargon, params) == pytest.approx(sig(1.5 - 3.0))
    assert p_understand(state(literacy=0.3, trust=0.8), jargon, params) == pytest.approx(sig(1.5 - 3.0 * 0.2))  # P6 (v0.4)
    assert p_understand_partial(offer(catalogue, rate_pct=2.0), params) == 0.5
    assert p_understand_partial(offer(catalogue, rate_pct=3.0), params) == 0.75


def test_p_fit_exact(catalogue, params):
    o3, o12 = offer(catalogue, lock_in_months=3), offer(catalogue, lock_in_months=12)
    s = state(liquidity_need=0.8)
    ctx = send_context(s, o12, catalogue)
    assert p_fit(s, o12, ctx, params) == pytest.approx(sig(1.0 - 3.0))   # a_fit 1.0 (v0.6)
    assert p_fit(s, o3, ctx, params) == pytest.approx(sig(1.0))
    # v0.6: a personal loan and a savings buffer under one month each lower fit
    for changes, logit in [({"loan": "yes"}, 1.0 - 0.8), ({"buffer_months": 0.9, "income_eur": 3000.0}, 1.0 - 0.8),
                           ({"loan": "yes", "buffer_months": 0.9, "income_eur": 3000.0}, 1.0 - 1.6)]:
        s2 = state(**changes)
        ctx2 = send_context(s2, o3, catalogue)
        assert ctx2["balance_eur"] >= 500
        assert p_fit(s2, o3, ctx2, params) == pytest.approx(sig(logit))
    poor = state(income_eur=200.0, buffer_months=0.5)
    ctx_poor = send_context(poor, o3, catalogue)
    assert ctx_poor["balance_eur"] < 500
    assert p_fit(poor, o3, ctx_poor, params) == 0.02


def test_p_decide_and_callback_exact(catalogue, params):
    o2, o3 = offer(catalogue, rate_pct=2.0), offer(catalogue, rate_pct=3.0)
    s = state(trust=0.7)
    ctx = send_context(s, o2, catalogue)
    assert p_decide(s, o2, ctx, params) == pytest.approx(sig(-1.2 + 1.5 * 0.2))
    assert p_decide(s, o3, ctx, params) == pytest.approx(sig(-1.2 + 1.0 + 1.5 * 0.2))
    assert p_callback(state(trust=0.7), offer(catalogue, channel="email"), params) == 0.08
    assert p_callback(state(trust=0.69), offer(catalogue, channel="email"), params) == 0.0
    assert p_callback(state(trust=0.9), offer(catalogue, channel="call"), params) == 0.0


def test_parameters_and_inertia(params):
    assert params["version"] == "0.8"
    assert p_inertia(params) == pytest.approx(0.7, abs=1e-6)
    assert params["fit"]["debt_penalty"] == 0.8 and params["fit"]["thin_buffer_penalty"] == 0.8
    assert params["fit"]["thin_buffer_months"] == 1.0


def test_p_accept_closed_form(catalogue, params):
    s = state(trust=0.8)
    o = offer(catalogue, channel="sms", rate_pct=3.0)
    ctx = send_context(s, o, catalogue)
    late = late_context(s, ctx)
    pr, pu = p_read(s, o, ctx, params), p_understand(s, o, params)
    pf = p_fit(s, o, ctx, params) * p_inertia(params)   # v0.6: the inertia gate follows fit
    pd = p_decide(s, o, ctx, params)
    pd_late = p_decide(s, o, late, params)
    core = (0.75 * pr * pu * pf * pd + 0.25 * pr * 0.75 * pf * pd
            + 0.10 * (1 - pr) * pu * pf * pd_late + 0.90 * (1 - pr) * 0.08 * pu * pf * pd)
    assert p_accept(s, o, ctx, late, params) == pytest.approx(0.9 * core + 0.1 * 0.1)


# ---------- logic: monotonicity, patterns, purity ----------

def grid_states():
    rng = np.random.default_rng(0)
    for _ in range(150):
        yield state(buffer_months=float(rng.uniform(0.1, 4)), loan=str(rng.choice(["yes", "no"])),
                    payday_dom=[None, 8, 10, 3, 25, 26, 27, 28][int(rng.integers(0, 8))],
                    digital=bool(rng.random() < 0.6), active_hours=str(rng.choice(["morning", "evening"])),
                    literacy=float(rng.uniform(0, 1)), trust=float(rng.uniform(0, 1)),
                    liquidity_need=float(rng.uniform(0, 1)), income_eur=float(rng.uniform(150, 4000)))


def test_better_offer_never_lowers_acceptance(catalogue, params):
    for s in grid_states():
        for o in catalogue["offers"]:
            if o["rate_pct"] == 2.0:
                better = offer(catalogue, rate_pct=3.0, clarity=o["clarity"], lock_in_months=o["lock_in_months"],
                               timing=o["timing"], channel=o["channel"])
                assert accept(s, better, catalogue, params) >= accept(s, o, catalogue, params) - 1e-12
            if o["clarity"] == "jargon":
                plain = offer(catalogue, rate_pct=o["rate_pct"], clarity="plain", lock_in_months=o["lock_in_months"],
                              timing=o["timing"], channel=o["channel"])
                assert accept(s, plain, catalogue, params) >= accept(s, o, catalogue, params) - 1e-12


def test_acceptance_is_a_probability(catalogue, params):
    for s in grid_states():
        for o in catalogue["offers"][::7]:
            p = accept(s, o, catalogue, params)
            assert 0.01 <= p <= 1.0


def test_planted_patterns_move_acceptance(catalogue, params):
    base = offer(catalogue)
    p = lambda s, **o: accept(s, offer(catalogue, **o), catalogue, params)
    low_lit = state(literacy=0.3)
    assert p(low_lit, clarity="jargon") < 0.5 * p(low_lit, clarity="plain")            # P2
    liquid = state(liquidity_need=0.8)
    assert p(liquid, lock_in_months=12) < 0.4 * p(liquid, lock_in_months=3)             # P3
    old = state(digital=False, active_hours="morning")
    assert p(old, channel="call") > 3 * p(old, channel="app")                           # P4
    trusting = state(literacy=0.3, trust=0.8)
    assert p(trusting, clarity="jargon") > 2 * p(low_lit, clarity="jargon")             # P6
    exposed = state(buffer_months=0.6, loan="yes")
    # P1, compared without the fixed 1% noise floor: after v0.6 lowered acceptance overall, the floor (0.1 x 0.1)
    # dominates this customer's small probabilities and would hide the planted effect (it is a floor, not a pattern)
    floor = params["noise"]["replace_probability"] * params["noise"]["replacement_rate"]
    assert p(exposed, timing="before_payday") - floor < 0.3 * (p(exposed, timing="after_payday") - floor)  # P1
    assert accept(state(), base, catalogue, params) == pytest.approx(p(state()))


def test_decoy_marital_is_not_an_input(catalogue, params):
    s = state()
    o = offer(catalogue)
    with_marital = dict(s, marital="single")
    assert accept(with_marital, o, catalogue, params) == accept(s, o, catalogue, params)


def test_functions_are_pure(catalogue, params):
    s = state(buffer_months=0.6, loan="yes")
    o = offer(catalogue, timing="before_payday")
    s_copy, o_copy, p_copy = copy.deepcopy(s), copy.deepcopy(o), copy.deepcopy(params)
    first = accept(s, o, catalogue, params)
    assert accept(s, o, catalogue, params) == first
    assert s == s_copy and o == o_copy and params == p_copy


# ---------- amendment v0.7: late payments and debt consolidation ----------

def test_p_fit_late_payment_penalty(catalogue, params):
    o3 = offer(catalogue, lock_in_months=3)
    for late, logit in [(0, 1.0), (1, 1.0 - 0.3), (3, 1.0 - 0.9), (7, 1.0 - 0.9)]:   # capped at 3
        s = state(late_payments_12m=late)
        assert p_fit(s, o3, send_context(s, o3, catalogue), params) == pytest.approx(sig(logit))


def test_consolidation_answer_key(params):
    assert p_consolidation_fit(state(n_debts=1), params) == 0.02            # one debt: not relevant
    assert p_consolidation_fit(state(n_debts=2), params) == pytest.approx(sig(1.0))
    s = state(n_debts=2, debt_to_income=0.3, revolving=True, late_payments_12m=2)
    assert p_consolidation_interest(s, params) == pytest.approx(sig(-1.0 + 2.0 * 0.3 + 1.0 + 0.5))
    assert p_consolidation_interest(state(debt_to_income=1.7), params) == pytest.approx(sig(-1.0 + 2.0 * 1.0))


def test_p7_overspender_vs_squeezed(catalogue, params):
    """P7: at the same income, an overspender (revolving, late payments, low debt-to-income) wants consolidation
    more than a careful squeezed customer, and both fit deposits worse than a solvent customer."""
    overspender = state(revolving=True, late_payments_12m=2, debt_to_income=0.15, n_debts=2, buffer_months=0.5)
    squeezed = state(revolving=False, late_payments_12m=0, debt_to_income=0.45, n_debts=2, buffer_months=0.5, loan="yes")
    solvent = state()
    assert p_consolidation_interest(overspender, params) > p_consolidation_interest(squeezed, params)
    o3 = offer(catalogue, lock_in_months=3, timing="after_payday")
    fits = {n: p_fit(s, o3, send_context(dict(s, income_eur=3000.0), o3, catalogue), params)
            for n, s in [("over", overspender), ("squeezed", squeezed), ("solvent", solvent)]}
    assert fits["over"] < fits["solvent"] and fits["squeezed"] < fits["solvent"]


def test_caution_lowers_fit_decision_and_interest(catalogue, params):
    o3 = offer(catalogue, lock_in_months=3)
    calm, careful = state(caution=0.0), state(caution=1.0)
    ctx = send_context(calm, o3, catalogue)
    assert p_fit(careful, o3, ctx, params) == pytest.approx(sig(1.0 - 0.4))
    assert p_decide(careful, o3, ctx, params) < p_decide(calm, o3, ctx, params)
    debts = {"n_debts": 2, "debt_to_income": 0.3}
    assert (p_consolidation_interest(state(caution=-1.0, **debts), params)
            > p_consolidation_interest(state(caution=1.0, **debts), params))
    assert p_consolidation_fit(state(caution=-2.0, n_debts=1), params) == 0.02     # impulsive, still no second debt
