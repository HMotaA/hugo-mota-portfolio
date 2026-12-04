"""Tests for the synthetic CRM notes (amendment v0.8). Written before the coder's implementation."""

import pandas as pd
import pytest

from spike.src.generator.inputs import load_params
from spike.src.generator.notes import (
    CATEGORIES,
    NOTE_COLUMNS,
    SOURCE_COLUMNS,
    _ordinal,
    customer_notes,
    generate_notes,
    member_categories,
    note_features,
)


@pytest.fixture(scope="module")
def params():
    return load_params()


def trait_row(**changes) -> pd.Series:
    base = {"customer_id": 7, "debt_to_income": 0.1, "income_eur": 1500.0, "revolving": False, "late_payments_12m": 0,
            "liquidity_need": 0.2, "caution_tier": "balanced", "payday_dom": 28}
    base.update(changes)
    return pd.Series(base)


def test_constants():
    assert NOTE_COLUMNS == ["customer_id", "note_id", "text"]
    assert SOURCE_COLUMNS == ["customer_id", "note_id", "category", "kind"]
    assert CATEGORIES == ["structural", "behavioural", "upcoming_expense", "cautious", "open"]
    assert [_ordinal(d) for d in (1, 2, 3, 4, 11, 12, 13, 21, 22, 28)] == [
        "1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "28th"]


def test_member_categories(params):
    n, f = params["notes"], params["traits"]["finance"]
    assert member_categories(trait_row(), n, f) == []
    assert member_categories(trait_row(debt_to_income=0.5), n, f) == ["structural"]
    assert member_categories(trait_row(income_eur=600.0), n, f) == ["structural"]
    assert member_categories(trait_row(revolving=True, late_payments_12m=1), n, f) == ["behavioural"]
    assert member_categories(trait_row(revolving=True, late_payments_12m=0), n, f) == []
    assert member_categories(trait_row(liquidity_need=0.7), n, f) == ["upcoming_expense"]
    assert member_categories(trait_row(caution_tier="ultra cautious"), n, f) == ["cautious"]
    assert member_categories(trait_row(caution_tier="impulsive"), n, f) == ["open"]


def test_customer_notes_are_seeded_and_well_formed(params):
    row = trait_row(debt_to_income=0.6, caution_tier="cautious")
    a, b = customer_notes(row, params), customer_notes(row, params)
    assert a == b
    for _, text, cat, kind in a:
        assert kind in ("informative", "neutral", "misleading")
        assert (cat == "neutral") == (kind == "neutral")
        assert "{payday}" not in text
        if kind == "informative":
            assert cat in ("structural", "cautious")
        if kind == "misleading":
            assert cat not in ("structural", "cautious")
    assert [x[0] for x in a] == list(range(len(a)))


def test_rates_on_a_population(params):
    rows = pd.DataFrame([trait_row(customer_id=i, debt_to_income=0.6) for i in range(4000)])
    notes, sources = generate_notes(rows, params)
    assert list(notes.columns) == NOTE_COLUMNS and list(sources.columns) == SOURCE_COLUMNS
    per = len(notes) / 4000
    assert 1.85 < per < 2.15                                # Poisson(2), capped at 5
    kinds = sources["kind"].value_counts(normalize=True)
    assert abs(kinds["informative"] - 0.5) < 0.03 and abs(kinds["neutral"] - 0.4) < 0.03
    assert abs(kinds["misleading"] - 0.1) < 0.02
    assert sources.groupby("customer_id").size().max() <= 5


def test_note_features_counts_cues():
    sources = pd.DataFrame({"customer_id": [1, 1, 2, 2], "note_id": [0, 1, 0, 1],
                            "category": ["structural", "neutral", "open", "open"],
                            "kind": ["informative", "neutral", "misleading", "informative"]})
    f = note_features(sources, pd.Series([1, 2, 3]).to_numpy())
    assert list(f.columns) == [f"note_{c}" for c in CATEGORIES]
    assert f.loc[0, "note_structural"] == 1 and f.loc[1, "note_open"] == 2 and f.loc[2].sum() == 0
