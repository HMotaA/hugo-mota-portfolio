"""Acceptance tests for spike/src/persona_types.py. Written before implementation; the coder may not edit them."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import adjusted_rand_score

from spike.src.persona_types import (
    AGE_LABELS,
    N_INIT,
    N_TYPES,
    TYPE_COLUMNS,
    add_type_columns,
    build_persona_types,
    encode,
    fit_model,
    fit_vocabulary,
    order_by_yes_rate,
    profile_types,
)
from spike.src.profile import add_period, load_raw

RAW = Path(__file__).resolve().parents[2] / "data" / "raw" / "bank-additional-full.csv"
PROFILE_KEYS = {
    "type", "size", "share", "yes_rate", "median_age", "top_job", "top_job_share",
    "married_share", "university_share", "previous_success_share", "mean_membership",
}


def customers(ages: list[int], pdays: list[int] | None = None) -> pd.DataFrame:
    n = len(ages)
    return pd.DataFrame({
        "age": ages, "pdays": pdays or [999] * n, "job": ["admin."] * n, "marital": ["married"] * n,
        "education": ["basic.4y"] * n, "default": ["no"] * n, "housing": ["yes"] * n,
        "loan": ["no"] * n, "poutcome": ["nonexistent"] * n, "y": ["no"] * n,
    })


# ---------- constants ----------

def test_constants_match_the_selection_rule():
    assert N_TYPES == 10  # amendment 2 to the clustering selection rule (2026-11-30)
    assert N_INIT == 10
    assert TYPE_COLUMNS == ["job", "marital", "education", "default", "housing", "loan",
                            "poutcome", "age_band", "never_contacted"]


# ---------- add_type_columns ----------

def test_age_bands_have_exact_edges():
    out = add_type_columns(customers([17, 24, 25, 34, 35, 54, 55, 64, 65, 98]))
    assert list(out["age_band"]) == ["17-24", "17-24", "25-34", "25-34", "35-44",
                                     "45-54", "55-64", "55-64", "65+", "65+"]
    assert set(out["age_band"]) <= set(AGE_LABELS)


def test_never_contacted_is_text_yes_no():
    out = add_type_columns(customers([30, 30], pdays=[999, 6]))
    assert list(out["never_contacted"]) == ["yes", "no"]


def test_add_type_columns_does_not_mutate_input():
    df = customers([30])
    add_type_columns(df)
    assert "age_band" not in df.columns


# ---------- vocabulary and encode ----------

def test_encode_uses_fixed_sorted_vocabulary():
    df = add_type_columns(customers([20, 70]))
    vocab = fit_vocabulary(df)
    assert vocab["age_band"] == ["17-24", "65+"]
    codes = encode(df, vocab)
    assert codes.shape == (2, len(TYPE_COLUMNS))
    assert np.issubdtype(codes.dtype, np.integer)
    assert list(codes[:, TYPE_COLUMNS.index("age_band")]) == [0, 1]


def test_encode_rejects_unseen_values():
    vocab = fit_vocabulary(add_type_columns(customers([20])))
    other = add_type_columns(customers([70]))
    with pytest.raises(ValueError, match="age_band"):
        encode(other, vocab)


# ---------- fit_model: known answer ----------

def test_fit_model_recovers_three_planted_classes():
    rng = np.random.default_rng(0)
    truth = rng.integers(0, 3, size=1500)
    # 9 categorical columns, each strongly tied to the planted class (85% agreement).
    cols = []
    for _ in range(9):
        noise = rng.integers(0, 3, size=1500)
        cols.append(np.where(rng.random(1500) < 0.85, truth, noise))
    codes = np.column_stack(cols)
    model = fit_model(codes, n_types=3, seed=0, n_init=3)
    found = model.predict_proba(codes).argmax(1)
    assert adjusted_rand_score(truth, found) > 0.9


# ---------- order_by_yes_rate ----------

def test_order_by_yes_rate_sorts_types_low_to_high():
    probs = np.array([[0.9, 0.1, 0.0], [0.8, 0.2, 0.0], [0.1, 0.9, 0.0], [0.0, 0.1, 0.9]])
    y = np.array([1, 1, 0, 0])  # old type 0 has rate 1.0; types 1 and 2 have rate 0.0
    out = order_by_yes_rate(probs, y)
    assert out.shape == probs.shape
    np.testing.assert_allclose(out.sum(1), 1.0)
    assert list(out.argmax(1)) == [2, 2, 0, 1]  # stable order among ties: old 1 then old 2


# ---------- profile_types ----------

def test_profile_types_values():
    df = pd.DataFrame({
        "age": [30, 40, 50, 60], "job": ["admin.", "admin.", "retired", "retired"],
        "marital": ["married", "single", "married", "married"],
        "education": ["university.degree", "basic.4y", "basic.4y", "basic.4y"],
        "poutcome": ["success", "nonexistent", "nonexistent", "nonexistent"],
        "y": ["yes", "no", "no", "yes"],
    })
    probs = np.array([[0.9, 0.1], [0.7, 0.3], [0.2, 0.8], [0.4, 0.6]])
    rows = profile_types(df, probs)
    assert [r["type"] for r in rows] == [0, 1]
    first = rows[0]
    assert set(first) == PROFILE_KEYS
    assert first["size"] == 2 and first["share"] == 0.5
    assert first["yes_rate"] == 0.5 and first["median_age"] == 35.0
    assert first["top_job"] == "admin." and first["top_job_share"] == 1.0
    assert first["married_share"] == 0.5 and first["university_share"] == 0.5
    assert first["previous_success_share"] == 0.5
    assert first["mean_membership"] == pytest.approx(0.8)
    assert rows[1]["top_job"] == "retired"
    assert rows[1]["mean_membership"] == pytest.approx(0.7)


# ---------- build_persona_types on real data (small and fast settings) ----------

@pytest.fixture(scope="module")
def report() -> dict:
    return build_persona_types(add_period(load_raw(RAW)), n_types=4, seed=0, n_init=1)


def test_report_is_json_and_complete(report):
    json.dumps(report)
    assert report["n_types"] == 4 and report["n_init"] == 1 and report["seed"] == 0
    assert report["dev_rows"] == 31304
    assert set(report["membership"]) == {"mean_top_probability", "share_blended"}
    assert 0.25 <= report["membership"]["mean_top_probability"] <= 1.0
    assert 0.0 <= report["membership"]["share_blended"] <= 1.0


def test_report_types_cover_dev_and_are_ordered(report):
    types = report["types"]
    assert all(set(t) == PROFILE_KEYS for t in types)
    assert sum(t["size"] for t in types) == report["dev_rows"]
    assert sum(t["share"] for t in types) == pytest.approx(1.0)
    rates = [t["yes_rate"] for t in types]
    assert rates == sorted(rates)
    jobs = {"admin.", "blue-collar", "entrepreneur", "housemaid", "management", "retired",
            "self-employed", "services", "student", "technician", "unemployed", "unknown"}
    assert all(t["top_job"] in jobs for t in types)
    # Even 4 types must separate acceptance: the top type has well above the overall share of
    # previous successes (2.5% in 2008-09) and at least twice the lowest type's yes-rate.
    assert types[-1]["previous_success_share"] > 0.10
    assert types[-1]["yes_rate"] >= 2 * types[0]["yes_rate"]
