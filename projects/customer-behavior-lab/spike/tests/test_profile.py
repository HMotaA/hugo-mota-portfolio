"""Acceptance tests for spike/src/profile.py. Written before implementation; the coder may not edit them."""

import json
from pathlib import Path

import pandas as pd
import pytest

from spike.src.profile import add_period, base_rates, load_raw, profile_report

RAW = Path(__file__).resolve().parents[2] / "data" / "raw" / "bank-additional-full.csv"


def frame(months: list[str], ys: list[str] | None = None) -> pd.DataFrame:
    ys = ys or ["no"] * len(months)
    return pd.DataFrame({"month": months, "y": ys})


# ---------- add_period (unit) ----------

def test_add_period_starts_in_2008_and_keeps_order():
    out = add_period(frame(["may", "may", "jun"]))
    assert list(out["year"]) == [2008, 2008, 2008]
    assert list(out["period"]) == ["2008-05", "2008-05", "2008-06"]


def test_add_period_increments_year_when_month_goes_back():
    out = add_period(frame(["nov", "dec", "mar", "apr", "dec", "mar"]))
    assert list(out["year"]) == [2008, 2008, 2009, 2009, 2009, 2010]
    assert list(out["period"]) == ["2008-11", "2008-12", "2009-03", "2009-04", "2009-12", "2010-03"]


def test_add_period_does_not_mutate_input():
    df = frame(["may", "jun"])
    add_period(df)
    assert list(df.columns) == ["month", "y"]


def test_add_period_rejects_unknown_month():
    with pytest.raises(ValueError, match="month"):
        add_period(frame(["may", "maybe"]))


# ---------- base_rates (unit) ----------

def test_base_rates_per_period_in_chronological_order():
    df = add_period(frame(["nov", "nov", "mar", "mar", "mar"], ["yes", "no", "yes", "yes", "no"]))
    rates = base_rates(df)
    assert list(rates.columns) == ["period", "customers", "yes", "yes_rate"]
    assert list(rates["period"]) == ["2008-11", "2009-03"]
    assert list(rates["customers"]) == [2, 3]
    assert list(rates["yes"]) == [1, 2]
    assert rates["yes_rate"].round(4).tolist() == [0.5, 0.6667]


# ---------- real data (integration) ----------

@pytest.fixture(scope="module")
def real():
    if not RAW.exists():
        pytest.skip("raw dataset not downloaded")
    return add_period(load_raw(RAW))


def test_real_row_count_and_years(real):
    assert len(real) == 41188
    assert real["year"].value_counts().sort_index().to_dict() == {2008: 27690, 2009: 11440, 2010: 2058}


def test_real_base_rates_add_up(real):
    rates = base_rates(real)
    assert rates["customers"].sum() == 41188
    assert rates["yes"].sum() == int((real["y"] == "yes").sum())
    assert rates["period"].is_monotonic_increasing


def test_profile_report_contents(real, tmp_path):
    report = profile_report(real)
    assert report["rows"] == 41188
    assert report["years"] == {"2008": 27690, "2009": 11440, "2010": 2058}
    assert 0.11 < report["yes_rate"] < 0.12
    assert report["leakage_columns"] == ["duration"]
    assert 0.9 < report["pdays_never_contacted_share"] < 1.0
    assert set(report["unknown_counts"]) >= {"job", "marital", "education", "default", "housing", "loan"}
    assert len(report["base_rates"]) == 26
    json.dumps(report)  # must be JSON-serializable
