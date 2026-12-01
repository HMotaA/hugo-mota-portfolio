"""Acceptance tests for brief B-006 (sampling with common random numbers, history, responses).
Written before implementation; the coder may not edit them."""

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from spike.src.generator.inputs import customer_rng, load_params, select_inputs
from spike.src.generator.offers import late_context, load_offers, send_context
from spike.src.generator.response import p_accept
from spike.src.generator.sampling import (
    HISTORY_COLUMNS,
    HISTORY_MESSAGES,
    RESPONSE_COLUMNS,
    UNIFORM_KEYS,
    draw_uniforms,
    generate_history,
    generate_responses,
    make_state,
    sample_offer,
)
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
def frames(params):
    raw = load_raw(RAW).iloc[:400]
    inputs = select_inputs(raw)
    return raw, inputs, generate_traits(inputs, params)


@pytest.fixture(scope="module")
def responses(frames, catalogue, params) -> pd.DataFrame:
    _, inputs, traits = frames
    return generate_responses(inputs, traits, catalogue, params)


@pytest.fixture(scope="module")
def history(frames, catalogue, params) -> pd.DataFrame:
    _, inputs, traits = frames
    return generate_history(inputs, traits, catalogue, params)


def state(**changes) -> dict:
    base = {"late_payments_12m": 0, "revolving": False, "debt_to_income": 0.0, "n_debts": 0, "caution": 0.0,
            "customer_id": 0, "buffer_months": 2.0, "loan": "no", "payday_dom": 27, "digital": True,
            "active_hours": "evening", "literacy": 0.6, "trust": 0.5, "liquidity_need": 0.3,
            "income_eur": 1000.0}
    base.update(changes)
    return base


def u(**changes) -> dict:
    """Uniforms that let everything pass, unless changed."""
    base = dict.fromkeys(UNIFORM_KEYS, 0.0)
    base["u_noise"] = 0.99
    base.update(changes)
    return base


# ---------- constants and state ----------

def test_constants():
    assert UNIFORM_KEYS == ["u_read", "u_late", "u_und", "u_fit", "u_dec", "u_cb", "u_noise", "u_noise_draw"]
    assert HISTORY_MESSAGES == 32   # amendment v0.6b: more history at realistic response rates
    assert RESPONSE_COLUMNS == ["customer_id", "offer_id", "p_accept", "read_state", "via_callback",
                                "accepted", "reason_codes"]
    assert HISTORY_COLUMNS == ["customer_id", "msg_id", "send_date", "channel", "clarity",
                               "lock_in_months", "rate_pct", "timing", "opened", "opened_late", "accepted"]


def test_draw_uniforms_order():
    rng = customer_rng(5, "responses", 20251129)
    got = draw_uniforms(rng)
    expected = np.random.default_rng(np.random.SeedSequence([20251129, 5, 4])).random(8)
    assert list(got) == UNIFORM_KEYS
    np.testing.assert_allclose([got[k] for k in UNIFORM_KEYS], expected)


def test_make_state(frames):
    _, inputs, traits = frames
    s = make_state(inputs.iloc[0], traits.iloc[0])
    assert set(s) == {"customer_id", "loan", "buffer_months", "payday_dom", "digital", "active_hours",
                      "literacy", "trust", "liquidity_need", "income_eur",
                      "late_payments_12m", "revolving", "debt_to_income", "n_debts",   # amendment v0.7
                      "caution"}                                                        # amendment v0.8
    assert isinstance(s["digital"], bool) and isinstance(s["customer_id"], int)
    irregular = traits.index[traits["payday_dom"].isna()][0]
    assert make_state(inputs.loc[irregular], traits.loc[irregular])["payday_dom"] is None


# ---------- sample_offer: each branch ----------

def test_sample_offer_branches(catalogue, params):
    o = catalogue["offers"][4]  # r2-plain-3m-after_payday-app
    s = state()
    ctx = send_context(s, o, catalogue)
    late = late_context(s, ctx)
    ok = sample_offer(s, o, ctx, late, params, u())
    assert ok == {"read_state": "full", "via_callback": False, "accepted": True, "reason_codes": "accepted"}
    assert sample_offer(s, o, ctx, late, params, u(u_read=0.999, u_late=0.5))["reason_codes"] == "not_read"
    assert sample_offer(s, o, ctx, late, params, u(u_read=0.999, u_late=0.0))["read_state"] == "late"
    assert sample_offer(s, o, ctx, late, params, u(u_und=0.999))["reason_codes"] == "not_understood"
    assert sample_offer(s, o, ctx, late, params, u(u_fit=0.999))["reason_codes"] == "no_fit"
    assert sample_offer(s, o, ctx, late, params, u(u_dec=0.999))["reason_codes"] == "inertia"   # v0.6: u_dec >= 0.7
    assert sample_offer(s, o, ctx, late, params, u(u_dec=0.5))["reason_codes"] == "declined"    # 0.7 * p_decide <= 0.5 < 0.7
    noisy = sample_offer(s, o, ctx, late, params, u(u_noise=0.0, u_noise_draw=0.5))
    assert noisy["accepted"] is False and noisy["reason_codes"] == "accepted|noise"


def test_sample_offer_reason_codes_for_patterns(catalogue, params):
    o12 = next(x for x in catalogue["offers"] if x["code"] == "r2-plain-12m-before_payday-sms")
    s = state(buffer_months=0.6, loan="yes", liquidity_need=0.8)
    ctx = send_context(s, o12, catalogue)
    out = sample_offer(s, o12, ctx, late_context(s, ctx), params, u(u_fit=0.999))
    assert out["reason_codes"] == "p1_before|dealbreaker_lockin"
    poor = state(income_eur=200.0, buffer_months=0.5)
    ctx_poor = send_context(poor, o12, catalogue)
    out = sample_offer(poor, o12, ctx_poor, late_context(poor, ctx_poor), params, u(u_fit=0.999))
    assert out["reason_codes"].endswith("below_minimum")


def test_callback_route(catalogue, params):
    o = next(x for x in catalogue["offers"] if x["code"] == "r2-plain-3m-after_payday-email")
    trusting = state(trust=0.8)
    ctx = send_context(trusting, o, catalogue)
    late = late_context(trusting, ctx)
    out = sample_offer(trusting, o, ctx, late, params, u(u_read=0.999, u_late=0.5, u_cb=0.01))
    assert out["read_state"] == "none" and out["via_callback"] is True and out["accepted"] is True
    sceptic = state(trust=0.5)
    out = sample_offer(sceptic, o, ctx, late, params, u(u_read=0.999, u_late=0.5, u_cb=0.01))
    assert out["via_callback"] is False and out["accepted"] is False


@pytest.mark.parametrize("code,changes", [
    ("r2-plain-3m-before_payday-app", {"buffer_months": 0.6, "loan": "yes", "literacy": 0.3, "trust": 0.8}),
    ("r3-plain-3m-after_payday-sms", {}),
    ("r3-jargon-12m-after_payday-call", {"payday_dom": None, "digital": False, "active_hours": "morning",
                                         "trust": 0.75, "income_eur": 700.0}),
])
def test_sampling_matches_p_accept(catalogue, params, code, changes):
    """Fresh uniforms each draw: the sampled acceptance rate must match the closed-form p_accept."""
    o = next(x for x in catalogue["offers"] if x["code"] == code)
    s = state(**changes)
    ctx = send_context(s, o, catalogue)
    late = late_context(s, ctx)
    p = p_accept(s, o, ctx, late, params)
    n = 60000
    rng = np.random.default_rng(1)
    draws = rng.random((n, len(UNIFORM_KEYS)))
    hits = sum(sample_offer(s, o, ctx, late, params, dict(zip(UNIFORM_KEYS, row, strict=True)))["accepted"]
               for row in draws)
    assert abs(hits / n - p) < 4 * np.sqrt(p * (1 - p) / n)


# ---------- generate_responses ----------

def test_responses_shape_and_values(responses, frames, catalogue, params):
    _, inputs, traits = frames
    assert list(responses.columns) == RESPONSE_COLUMNS
    assert len(responses) == 400 * 64
    assert list(responses["offer_id"].iloc[:64]) == list(range(64))
    assert responses["p_accept"].between(0.01, 1).all()
    assert set(responses["read_state"]) <= {"none", "partial", "full", "late"}
    assert responses["accepted"].dtype == bool
    s = make_state(inputs.iloc[3], traits.iloc[3])
    o = catalogue["offers"][10]
    ctx = send_context(s, o, catalogue)
    row = responses[(responses["customer_id"] == s["customer_id"]) & (responses["offer_id"] == 10)].iloc[0]
    assert row["p_accept"] == pytest.approx(p_accept(s, o, ctx, late_context(s, ctx), params))


def test_common_random_numbers_make_better_offers_weakly_better(responses, catalogue):
    """Same uniforms for all 64 variants: a customer who accepts at 2% also accepts at 3%."""
    codes = {o["offer_id"]: o["code"] for o in catalogue["offers"]}
    by_code = {o["code"]: o["offer_id"] for o in catalogue["offers"]}
    r = responses.set_index(["customer_id", "offer_id"])["accepted"]
    noise_free = ~responses.set_index(["customer_id", "offer_id"])["reason_codes"].str.contains("noise")
    for oid, code in codes.items():
        if not code.startswith("r2-"):
            continue
        better = by_code["r3-" + code[3:]]
        for cid in responses["customer_id"].unique()[:200]:
            if noise_free[(cid, oid)] and noise_free[(cid, better)] and r[(cid, oid)]:
                assert r[(cid, better)]


def test_responses_reproducible_and_batch_invariant(responses, frames, catalogue, params):
    _, inputs, traits = frames
    sub = generate_responses(inputs.iloc[[7, 2]], traits.iloc[[7, 2]], catalogue, params)
    full = responses.set_index(["customer_id", "offer_id"]).sort_index()
    part = sub.set_index(["customer_id", "offer_id"]).sort_index()
    pd.testing.assert_frame_equal(part, full.loc[part.index])


# ---------- generate_history ----------

def test_history_shape_and_design(history, frames):
    assert list(history.columns) == HISTORY_COLUMNS
    assert len(history) == 400 * HISTORY_MESSAGES
    assert list(history["msg_id"].iloc[:16]) == list(range(16))
    dates = pd.to_datetime(history["send_date"])
    assert dates.min() >= pd.Timestamp("2024-12-01") and dates.max() <= pd.Timestamp("2025-10-31")
    months = pd.Series([d.month for d in history["send_date"]])
    assert set(months) <= set(range(1, 11)) | {12}
    assert (~history["opened"] <= ~history["opened_late"]).all()  # late reads are opened
    for col, values in [("channel", 4), ("clarity", 2), ("lock_in_months", 2), ("rate_pct", 2), ("timing", 2)]:
        shares = history[col].value_counts(normalize=True)
        assert len(shares) == values and (shares - 1 / values).abs().max() < 0.05


def test_history_is_independent_of_traits(history, frames):
    """Who got which channel must not depend on the customer's traits (randomized design)."""
    _, _, traits = frames
    merged = history.merge(traits[["customer_id", "digital"]], on="customer_id")
    app_share = merged.groupby("digital")["channel"].apply(lambda c: (c == "app").mean())
    assert abs(app_share[True] - app_share[False]) < 0.05


def test_history_reproducible_and_first_message(history, frames, catalogue, params):
    _, inputs, traits = frames
    again = generate_history(inputs.iloc[[0]], traits.iloc[[0]], catalogue, params)
    pd.testing.assert_frame_equal(again.reset_index(drop=True), history.iloc[:32].reset_index(drop=True))
    rng = customer_rng(int(inputs["customer_id"].iloc[0]), "history", params["global_seed"])
    month = int(rng.integers(1, 10))
    first = history.iloc[0]["send_date"]
    assert isinstance(first, dt.date)
    assert first.month in {month, month - 1, month + 1}
