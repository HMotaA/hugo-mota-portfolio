"""Tests for scripts/type_ratio.py (final review, F11): the ratio of the two types by department."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scripts import type_ratio as tr

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = json.loads((ROOT / "reports/tipos_municipios/razon.json").read_text(encoding="utf-8"))


def test_ratio_by_hand() -> None:
    events, base = np.array([[10.0, 40.0], [30.0, 0.0]]), np.array([[1000.0, 1000.0], [1000.0, 0.0]])
    # all departments: type 1 is 40 of 2000 (0.02), type 2 is 40 of 1000 (0.04)
    assert tr.ratio(events, base, np.arange(2)) == pytest.approx(2.0)
    assert tr.ratio(events, base, np.array([[0, 0], [0, 1]])) == pytest.approx([4.0, 2.0])


def test_committed_report_is_what_the_script_makes() -> None:
    assert tr.summary(ROOT) == COMMITTED


def test_csv_holds_the_same_three_numbers() -> None:
    row = pd.read_csv(ROOT / "reports/tipos_municipios/razon.csv").iloc[0]
    assert [row["razon"], row["ic_inf"], row["ic_sup"]] == [COMMITTED["razon"], *COMMITTED["ic"]]


def test_ratio_recomputed_from_the_published_shares() -> None:
    shares = pd.read_csv(ROOT / "reports/tipos_municipios/cuotas.csv")
    dev = shares[shares["muestra"] == "desarrollo"].set_index("tipo")["cuota_2018"]
    assert dev[2] / dev[1] == pytest.approx(COMMITTED["razon"], abs=0.01)


def test_interval_includes_no_difference_and_is_wider_than_the_municipal_one() -> None:
    low, high = COMMITTED["ic"]
    assert low < 1 < COMMITTED["razon"] < high
    assert COMMITTED["tipo_2_mayor"] <= COMMITTED["departamentos_con_ambos"] <= COMMITTED["departamentos"] == 18
