"""Acceptance tests for spike/src/generator/ (brief B-004). Written before implementation; the coder may not edit them."""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from spike.src.generator.inputs import (
    ALLOWED_COLUMNS,
    SEALED_PARAMS,
    STREAMS,
    customer_rng,
    load_params,
    params_sha256,
    require_synthetic,
    select_inputs,
    write_meta,
)
from spike.src.generator.traits import TRAIT_COLUMNS, age_band, generate_traits
from spike.src.profile import load_raw

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bank-additional-full.csv"
FORBIDDEN = ["y", "duration", "campaign", "pdays", "month", "day_of_week", "contact",
             "emp.var.rate", "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed"]


@pytest.fixture(scope="module")
def params() -> dict:
    return load_params()


@pytest.fixture(scope="module")
def raw() -> pd.DataFrame:
    return load_raw(RAW)


def population(n: int, **fixed) -> pd.DataFrame:
    """n identical customers (ids 0..n-1) for source-match tests on large simulated groups."""
    base = {"age": 40, "job": "admin.", "marital": "married", "education": "high.school",
            "default": "no", "housing": "no", "loan": "no", "previous": 0, "poutcome": "nonexistent",
            "pdays": 999}
    base.update(fixed)
    return pd.DataFrame({k: [v] * n for k, v in base.items()})


# ---------- inputs: allowed columns, ids, seeding, params, meta ----------

def test_constants():
    assert ALLOWED_COLUMNS == ["customer_id", "age", "job", "marital", "education", "default",
                               "housing", "loan", "previous", "poutcome", "never_contacted"]
    assert STREAMS == {"traits": 1, "calendar": 2, "history": 3, "responses": 4, "finance": 5, "caution": 6,
                       "notes": 7}   # v0.8
    assert SEALED_PARAMS == ROOT / "sealed" / "params.json"


def test_select_inputs_keeps_only_allowed_columns(raw):
    inp = select_inputs(raw.iloc[:10])
    assert list(inp.columns) == ALLOWED_COLUMNS
    assert list(inp["customer_id"]) == list(range(10))
    assert inp["never_contacted"].dtype == bool
    assert bool(inp["never_contacted"].iloc[0]) == (raw["pdays"].iloc[0] == 999)


def test_select_inputs_uses_the_index_as_customer_id(raw):
    inp = select_inputs(raw.iloc[[5, 100, 7]])
    assert list(inp["customer_id"]) == [5, 100, 7]


def test_select_inputs_rejects_duplicate_ids(raw):
    with pytest.raises(ValueError, match="customer_id"):
        select_inputs(raw.iloc[[3, 3]])


def test_customer_rng_is_seeded_per_customer_and_stream():
    a = customer_rng(42, "traits", 20251129).random()
    assert a == customer_rng(42, "traits", 20251129).random()
    assert a != customer_rng(43, "traits", 20251129).random()
    assert a != customer_rng(42, "calendar", 20251129).random()
    expected = np.random.default_rng(np.random.SeedSequence([20251129, 42, 1])).random()
    assert a == expected


def test_params_and_hash(params):
    assert params["global_seed"] == 20251129
    assert "traits" in params
    digest = params_sha256()
    assert len(digest) == 64 and digest == params_sha256(SEALED_PARAMS)


def test_meta_round_trip_and_refusal(tmp_path):
    meta = write_meta(tmp_path, SEALED_PARAMS, 1.0, 10, 20251129)
    assert meta["synthetic"] is True and meta["n_customers"] == 10
    assert set(meta) == {"synthetic", "params_sha256", "noise_scale", "n_customers", "global_seed",
                         "generator_version"}
    assert require_synthetic(tmp_path)["params_sha256"] == params_sha256()
    bad = tmp_path / "bad"
    bad.mkdir()
    with pytest.raises(ValueError, match="meta.json"):
        require_synthetic(bad)
    (bad / "meta.json").write_text(json.dumps({"synthetic": False}))
    with pytest.raises(ValueError, match="synthetic"):
        require_synthetic(bad)


# ---------- traits: shape, rules, invariance ----------

@pytest.fixture(scope="module")
def sample_traits(raw, params) -> pd.DataFrame:
    return generate_traits(select_inputs(raw.iloc[:3000]), params)


def test_trait_table_shape_and_types(sample_traits):
    t = sample_traits
    assert list(t.columns) == TRAIT_COLUMNS
    assert len(t) == 3000
    assert t["digital"].dtype == bool
    assert str(t["payday_dom"].dtype) == "Int64"
    for col in ["literacy", "liquidity_need", "trust"]:
        assert t[col].between(0, 1).all()
    assert (t["income_eur"] > 0).all() and (t["buffer_months"] > 0).all()
    assert set(t["pay_calendar"]) <= {"salary", "pension", "irregular", "transfer", "benefit"}
    assert set(t["active_hours"]) <= {"morning", "evening"}


def test_calendar_rules(raw, sample_traits):
    jobs = raw["job"].iloc[:3000].to_numpy()
    t = sample_traits
    cal = t["pay_calendar"].to_numpy()
    assert set(cal[jobs == "retired"]) == {"pension"}
    assert set(cal[jobs == "student"]) == {"transfer"}
    assert set(cal[jobs == "unemployed"]) == {"benefit"}
    assert set(cal[np.isin(jobs, ["self-employed", "entrepreneur"])]) == {"irregular"}
    assert set(cal[np.isin(jobs, ["admin.", "blue-collar", "management", "technician"])]) == {"salary"}
    days = t["payday_dom"]
    assert days[t["pay_calendar"] == "salary"].between(25, 28).all()
    assert (days[t["pay_calendar"] == "pension"] == 8).all()
    assert (days[t["pay_calendar"] == "benefit"] == 10).all()
    assert days[t["pay_calendar"] == "transfer"].between(1, 5).all()
    assert days[t["pay_calendar"] == "irregular"].isna().all()
    morning = t["pay_calendar"].isin(["pension", "benefit"])
    assert (t.loc[morning, "active_hours"] == "morning").all()
    assert (t.loc[~morning, "active_hours"] == "evening").all()


def test_reproducible(raw, params, sample_traits):
    again = generate_traits(select_inputs(raw.iloc[:3000]), params)
    pd.testing.assert_frame_equal(sample_traits, again)


def test_batch_and_order_invariant(raw, params, sample_traits):
    shuffled = raw.iloc[:3000].sample(frac=1.0, random_state=7)
    out = generate_traits(select_inputs(shuffled), params).set_index("customer_id").sort_index()
    pd.testing.assert_frame_equal(out, sample_traits.set_index("customer_id"))
    alone = generate_traits(select_inputs(raw.iloc[[1234]]), params)
    pd.testing.assert_frame_equal(alone.reset_index(drop=True),
                                  sample_traits.iloc[[1234]].reset_index(drop=True))


def test_scrambling_forbidden_columns_changes_nothing(raw, params, sample_traits):
    scrambled = raw.iloc[:3000].copy()
    rng = np.random.default_rng(0)
    for col in FORBIDDEN:
        if col == "pdays":
            continue  # pdays feeds never_contacted; it is checked through that column only
        scrambled[col] = rng.permutation(scrambled[col].to_numpy())
    out = generate_traits(select_inputs(scrambled), params)
    pd.testing.assert_frame_equal(out, sample_traits)


def test_noise_scale_zero_removes_noise(params):
    """With noise off, traits depend only on hard inputs and income: no individual noise left."""
    pop = select_inputs(population(200, age=50, job="technician", loan="yes"))
    t = generate_traits(pop, params, noise_scale=0.0)
    assert t["trust"].nunique() == 1
    assert t["trust"].iloc[0] == pytest.approx(0.5)
    z_inc = np.log(t["income_eur"] / 1200)
    # v0.7: loan payments are exact shares of income with noise off; revolving is a random event, so it's read back
    np.testing.assert_allclose(t["personal_loan_eur"], 0.08 * t["income_eur"])
    expected_buffer = np.exp(np.log(1.5) + 0.5 * z_inc + 0.02 * 10 - 0.4 - 0.8 * t["revolving"]
                             - 1.0 * np.maximum(0, t["debt_to_income"] - 0.3))
    np.testing.assert_allclose(t["buffer_months"], expected_buffer)
    expected_literacy = np.clip(0.63 + 0.0 + 0.04 + 0.03 + 0.05 * z_inc, 0, 1)   # technician +0.04 (v0.7)
    np.testing.assert_allclose(t["literacy"], expected_literacy)
    noisy = generate_traits(pop, params, noise_scale=1.0)
    assert noisy["trust"].nunique() > 100


def test_exact_formulas_for_one_customer(params):
    """A hand-checked customer: admin., 40, high school, no loans, previous success, noise off."""
    pop = select_inputs(population(1, poutcome="success", pdays=6))
    t = generate_traits(pop, params, noise_scale=0.0).iloc[0]
    tp = params["traits"]
    rng = customer_rng(0, "traits", params["global_seed"])
    z = rng.standard_normal()
    gross = math.exp(math.log(1198) - 0.045 + 0.3 * z)
    assert t["income_eur"] == pytest.approx(gross * 0.75)
    z_inc = math.log(t["income_eur"] / 1200)
    assert t["buffer_months"] == pytest.approx(math.exp(math.log(1.5) + 0.5 * z_inc - 0.8 * t["revolving"]
                                                        - 1.0 * max(0.0, t["debt_to_income"] - 0.3)))
    assert t["literacy"] == pytest.approx(0.63 + 0.0 + 0.04 + 0.03 + 0.05 * z_inc)   # admin. +0.04 (v0.7)
    low = 1.0 if t["buffer_months"] < 1.0 else 0.0
    assert t["liquidity_need"] == pytest.approx(1 / (1 + math.exp(-(-1.0 + 1.5 * low))))
    assert t["trust"] == pytest.approx(0.8)
    assert tp["digital_share_by_age_band"]["35-44"] == 0.85


def test_age_bands():
    assert [age_band(a) for a in [17, 24, 25, 34, 35, 44, 45, 54, 55, 64, 65, 74, 75, 98]] == [
        "17-24", "17-24", "25-34", "25-34", "35-44", "35-44", "45-54", "45-54",
        "55-64", "55-64", "65-74", "65-74", "75+", "75+"]


# ---------- match the sources on large simulated groups ----------

@pytest.mark.parametrize("age,share", [(20, 0.62), (30, 0.87), (40, 0.85), (50, 0.76), (60, 0.56),
                                       (70, 0.29), (80, 0.15)])
def test_digital_share_matches_s3(params, age, share):
    t = generate_traits(select_inputs(population(20000, age=age)), params)
    assert abs(t["digital"].mean() - share) < 0.01


@pytest.mark.parametrize("job,mean", [("admin.", 1198), ("technician", 1723), ("housemaid", 929)])
def test_mean_gross_pay_matches_s8(params, job, mean):
    t = generate_traits(select_inputs(population(50000, job=job)), params)
    if job == "housemaid":
        t = t[t["pay_calendar"] == "salary"]  # irregular earners share the same pay draw
    gross = t["income_eur"] / 0.75
    assert abs(gross.mean() / mean - 1) < 0.02


def test_pension_matches_s9(params):
    t = generate_traits(select_inputs(population(50000, job="retired", age=70)), params)
    assert abs(t["income_eur"].median() / 462 - 1) < 0.02
    assert abs(t["income_eur"].mean() / 645 - 1) < 0.02


def test_literacy_direction_matches_s9(params):
    uni = generate_traits(select_inputs(population(5000, education="university.degree")), params)
    basic = generate_traits(select_inputs(population(5000, education="basic.4y")), params)
    young = generate_traits(select_inputs(population(5000, age=22)), params)
    mid = generate_traits(select_inputs(population(5000, age=45)), params)
    assert uni["literacy"].mean() > basic["literacy"].mean() + 0.15
    assert mid["literacy"].mean() > young["literacy"].mean()


# ---------- amendment v0.7: the financial background ----------

def test_financial_background_is_coherent(params):
    pop = select_inputs(population(3000, age=40, job="blue-collar", loan="yes"))
    t = generate_traits(pop, params)
    assert (~t["has_card"] <= ~t["revolving"]).all()                        # no card -> not revolving
    assert (t.loc[~t["revolving"], "card_balance_eur"] == 0).all()
    np.testing.assert_allclose(t["card_min_payment_eur"], 0.05 * t["card_balance_eur"])
    np.testing.assert_allclose(t["debt_to_income"], (t["mortgage_eur"] + t["personal_loan_eur"]
                                                     + t["card_min_payment_eur"]) / t["income_eur"])
    assert ((t["mortgage_eur"] + t["personal_loan_eur"]) <= 0.5 * t["income_eur"] + 1e-9).all()   # BdP 50% cap
    assert (t["late_payments_12m"] >= 0).all()
    assert set(t["why_short"]) <= {"none", "structural", "behavioural", "both"}
    assert (t["n_debts"] == (pop["housing"] == "yes").astype(int).to_numpy() + 1 + t["revolving"].astype(int)).all()


def test_finance_stream_leaves_other_traits_unchanged(params):
    import copy
    pop = select_inputs(population(300))
    moved = copy.deepcopy(params)
    moved["traits"]["finance"]["card_intercept"] = 50.0                     # everyone gets a card
    a, b = generate_traits(pop, params), generate_traits(pop, moved)
    for col in ["income_eur", "pay_calendar", "payday_dom", "digital", "literacy", "trust", "app_logins_month"]:
        pd.testing.assert_series_equal(a[col], b[col])
    assert b["has_card"].all()


def test_literacy_and_late_payments_follow_the_story(params):
    t = generate_traits(select_inputs(population(6000, job="management")), params)
    u = generate_traits(select_inputs(population(6000, job="blue-collar")), params)
    assert t["literacy"].mean() > u["literacy"].mean()
    assert (t["late_payments_12m"] > 0).mean() < (u["late_payments_12m"] > 0).mean()
    rev = pd.concat([t, u])
    assert (rev.loc[rev["revolving"], "late_payments_12m"] > 0).mean() > (rev.loc[~rev["revolving"], "late_payments_12m"] > 0).mean()


# ---------- amendment v0.8: caution tier ----------

def test_caution_follows_generation_and_behaviour(params):
    from spike.src.generator.traits import caution_tier
    c = params["traits"]["caution"]
    assert [caution_tier(x, c) for x in (-1.5, -1.0, -0.5, 0.0, 0.4, 1.0, 1.5)] == [
        "impulsive", "impulsive", "open", "balanced", "balanced", "cautious", "ultra cautious"]
    young = generate_traits(select_inputs(population(3000, age=22, marital="single")), params)
    old = generate_traits(select_inputs(population(3000, age=70, job="retired")), params)
    assert young["caution"].mean() < old["caution"].mean()
    assert (old["caution_tier"] == "ultra cautious").mean() > 0.6
    assert young["caution_tier"].isin(["impulsive", "open"]).mean() > 0.6
    quiet = generate_traits(select_inputs(population(200, age=50)), params, noise_scale=0.0)
    np.testing.assert_allclose(quiet["caution"], quiet["caution_visible"])   # visible = hidden without noise


def test_caution_exact_terms(params):
    t = generate_traits(select_inputs(population(1, age=67, job="retired", poutcome="success", pdays=6)), params,
                        noise_scale=0.0).iloc[0]
    expected = 1.4 + 0.4 - 0.6
    expected += 0.3 if t["buffer_months"] < 0.5 else 0.0
    expected += 0.3 if t["late_payments_12m"] >= 2 else 0.0
    expected += -0.8 if (t["revolving"] and t["card_balance_eur"] / (1.5 * t["income_eur"]) > 0.5) else 0.0
    assert t["caution_visible"] == pytest.approx(expected)
