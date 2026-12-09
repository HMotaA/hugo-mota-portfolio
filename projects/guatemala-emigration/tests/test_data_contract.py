"""Data contract for data/derived/dataset_dev.csv (data-audit). Fails the build if the dataset stops matching it."""

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent.parent
DATA = HERE / "data/derived/dataset_dev.csv"
TARGET_COLS = [
    "muni_2002", "departamento", "hogares", "hogares_pei1", "hogares_emig_2008_2018", "hogares_emig_2009_2018",
    "hogares_emig_cota_sup", "emigrantes_2008_2018", "emigrantes_9999", "emigrantes_sin_detalle",
    "emig_previa_1992_2002_pct",
]
TEST_DEPTS = {2, 10, 12, 15}
NAN_COLS = {"a3__esposo_companero": 11, "a3__hijo_hijastro": 16, "a3__jefe_hogar": 21, "a3__nieto": 15,
            "a3__padre_madre": 11}


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    """Load the development dataset."""
    return pd.read_csv(DATA)


def test_hash_matches_report() -> None:
    """The file is the one the audit report describes."""
    report = json.loads((HERE / "reports/data_quality.json").read_text(encoding="utf-8"))
    entry = next(f for f in report["source"]["files"] if f["name"] == "data/derived/dataset_dev.csv")
    assert hashlib.sha256(DATA.read_bytes()).hexdigest() == entry["sha256"]


def test_schema(df: pd.DataFrame) -> None:
    """266 rows, 239 columns, target block first, 2002 columns named '<table>__<variable>' and sorted."""
    assert df.shape == (266, 239)
    assert df.columns[:11].tolist() == TARGET_COLS
    inputs = df.columns[11:].tolist()
    assert inputs == sorted(inputs) and all("__" in c for c in inputs)
    assert df["muni_2002"].is_unique


def test_no_test_department(df: pd.DataFrame) -> None:
    """No row of a locked test department is in the development data."""
    assert not df["departamento"].isin(TEST_DEPTS).any()
    assert sorted(df["departamento"].unique()) == sorted(set(range(1, 23)) - TEST_DEPTS)


def test_missing_cells_exactly_as_audited(df: pd.DataFrame) -> None:
    """Only the 74 doubtful A3 cells are empty, in 26 municipalities of Izabal (18), Zacapa (19) and Chiquimula (20)."""
    na = df.isna().sum()
    assert {k: int(v) for k, v in na.items() if v} == NAN_COLS
    rows = df.loc[df[list(NAN_COLS)].isna().any(axis=1), "departamento"]
    assert rows.value_counts().to_dict() == {19: 10, 20: 11, 18: 5}


def test_ranges(df: pd.DataFrame) -> None:
    """Counts are non-negative whole numbers; the earlier rate is a percentage."""
    counts = df.drop(columns=["emig_previa_1992_2002_pct"])
    assert (counts.fillna(0) >= 0).all().all()
    assert (counts.fillna(0) % 1 == 0).all().all()
    assert df["emig_previa_1992_2002_pct"].between(0, 100).all()
    assert (df["hogares"] > 0).all() and (df["a1__poblacion_total"] > 0).all()


def test_target_chain(df: pd.DataFrame) -> None:
    """2009-2018 <= 2008-2018 <= upper bound <= households that said yes <= households."""
    assert (df["hogares_emig_2009_2018"] <= df["hogares_emig_2008_2018"]).all()
    assert (df["hogares_emig_2008_2018"] <= df["hogares_emig_cota_sup"]).all()
    assert (df["hogares_emig_cota_sup"] <= df["hogares_pei1"]).all()
    assert (df["hogares_pei1"] <= df["hogares"]).all()
    assert (df["emigrantes_2008_2018"] >= df["hogares_emig_2008_2018"]).all()


def test_household_growth_plausible(df: pd.DataFrame) -> None:
    """2018 households over 2002 households stay within 0.9-3.0 (assumption: no municipality shrank or tripled)."""
    growth = df["hogares"] / df["c2__total_hogares"]
    assert growth.between(0.9, 3.0).all()


def test_2002_identities(df: pd.DataFrame) -> None:
    """Exact identities between 2002 tables hold for every development municipality."""
    pop7 = df["a1__poblacion_total"] - df["a1__edad_0_6"]
    assert (df["a2__indigena"] + df["a2__no_indigena"] == df["a1__poblacion_total"]).all()
    assert (df["a4__pob_7mas_total"] == pop7).all()
    assert (df["a7__activa_total"] + df["a7__inactiva_total"] == pop7).all()
    assert (df["b1__total_hogares"] == df["c2__total_hogares"]).all()
    assert (df["d1__poblacion_particulares"] == df["a3__poblacion_locales_particulares"]).all()
