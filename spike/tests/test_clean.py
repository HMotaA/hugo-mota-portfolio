"""Acceptance tests for brief B-010a (data contract, validation, exact duplicates, prepared data).
Written before implementation; the coder may not edit them."""

from pathlib import Path

import pandas as pd
import pytest

from spike.src.clean import (
    EXPECTED_COLUMNS,
    FLOAT_COLUMNS,
    INTEGER_RANGES,
    TEXT_COLUMNS,
    UNITS,
    drop_exact_duplicates,
    file_sha256,
    prepared_data,
    validate,
)
from spike.src.profile import load_raw

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "bank-additional-full.csv"
DROPPED = [1266, 12261, 14234, 16956, 18465, 20216, 20534, 25217, 28477, 32516, 36951, 38281]


@pytest.fixture(scope="module")
def raw() -> pd.DataFrame:
    return load_raw(RAW)


def test_contract_constants():
    assert len(EXPECTED_COLUMNS) == 21 and EXPECTED_COLUMNS[0] == "age" and EXPECTED_COLUMNS[-1] == "y"
    assert TEXT_COLUMNS["job"][-1] == "unknown" and len(TEXT_COLUMNS["job"]) == 12
    assert TEXT_COLUMNS["month"][0] == "jan" and len(TEXT_COLUMNS["month"]) == 12
    assert INTEGER_RANGES["pdays"] == (0, 999) and INTEGER_RANGES["campaign"][0] == 1
    assert FLOAT_COLUMNS == ["emp.var.rate", "cons.price.idx", "cons.conf.idx", "euribor3m", "nr.employed"]
    assert UNITS["duration"] == "seconds" and set(UNITS) <= set(EXPECTED_COLUMNS)


def test_real_file_passes_validation(raw):
    assert validate(raw) == []


@pytest.mark.parametrize("change,needle", [
    (lambda d: d.assign(job=d["job"].where(d.index != 0, "astronaut")), "job"),
    (lambda d: d.assign(age=d["age"].where(d.index != 0, 150)), "age"),
    (lambda d: d.assign(pdays=d["pdays"].where(d.index != 0, 500)), "pdays"),
    (lambda d: d.assign(poutcome=d["poutcome"].where(d.index != 0, "success")), "previous"),
    (lambda d: d.assign(duration=d["duration"].where(d.index != 0, 0), y=d["y"].where(d.index != 0, "yes")),
     "duration"),
    (lambda d: d.drop(columns=["contact"]), "columns"),
    (lambda d: d.assign(age=d["age"].astype(float).where(d.index != 0, float("nan"))), "missing"),
])
def test_validation_catches_each_problem(raw, change, needle):
    problems = validate(change(raw.iloc[:2000].copy()))
    assert problems and any(needle in p for p in problems)


def test_drop_exact_duplicates(raw):
    clean, dropped = drop_exact_duplicates(raw)
    assert dropped == DROPPED
    assert len(clean) == len(raw) - 12
    assert not clean.duplicated(subset=EXPECTED_COLUMNS).any()
    assert list(clean.index[:3]) == [0, 1, 2]  # original row positions are kept as ids


def test_look_alikes_are_kept(raw):
    clean, _ = drop_exact_duplicates(raw)
    attributes = ["age", "job", "marital", "education", "default", "housing", "loan"]
    assert clean.duplicated(subset=attributes, keep=False).sum() > 20000


def test_file_sha256():
    digest = file_sha256(RAW)
    assert len(digest) == 64 and digest == file_sha256(str(RAW))


def test_prepared_data(raw):
    df = prepared_data(RAW)
    assert len(df) == 41176
    assert df["year"].value_counts().to_dict() == {2008: 27682, 2009: 11436, 2010: 2058}
    assert {"year", "period", "campaign_type"} <= set(df.columns)
    assert not set(DROPPED) & set(df.index)
    # the year is rebuilt before rows are dropped, so it matches the full file's reconstruction
    from spike.src.profile import add_period
    full = add_period(raw)
    assert (df["year"] == full.loc[df.index, "year"]).all()


def test_prepared_data_refuses_invalid_files(tmp_path, raw):
    bad = raw.copy()
    bad.loc[0, "job"] = "astronaut"
    path = tmp_path / "bad.csv"
    bad.to_csv(path, sep=";", index=False)
    with pytest.raises(ValueError, match="validation"):
        prepared_data(path)
