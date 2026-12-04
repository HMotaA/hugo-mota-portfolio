"""Acceptance tests for brief B-013d (decision B: whom to contact, real data only).
Written before implementation; the coder may not edit them."""

import ast
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from spike.src.simulator import decision_b as D

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "spike" / "src" / "simulator" / "decision_b.py"
MEMBERSHIPS = ROOT / "generated" / "simulator" / "memberships.csv.gz"
FOREST = ROOT / "generated" / "simulator" / "standardized_forest.csv.gz"


def toy() -> tuple[pd.DataFrame, pd.DataFrame]:
    """3 customers, 2 types, 2 forests; customer 1 is in-bag (NaN) for forest 0."""
    m = pd.DataFrame({"customer_id": [0, 1, 2], "type_00": [1.0, 0.5, 0.0], "type_01": [0.0, 0.5, 1.0]})
    f = pd.DataFrame({"customer_id": [0, 1, 2], "forest_00": [0.1, np.nan, 0.3],
                      "forest_01": [0.2, 0.4, 0.6]})
    return m, f


def test_constants():
    assert D.ROBUST == 0.8 and D.LEANING == 0.6


def test_type_rates_toy_exact():
    F = D.type_rates(*toy())
    # forest 0: type 0 sees only customer 0 (weight 1) -> 0.1; type 1 sees only customer 2 -> 0.3
    # forest 1: type 0 = (1*0.2 + 0.5*0.4) / 1.5; type 1 = (0.5*0.4 + 1*0.6) / 1.5
    expected = np.array([[0.1, 0.3], [0.4 / 1.5, 0.8 / 1.5]])
    assert F.shape == (2, 2)
    np.testing.assert_allclose(F, expected, rtol=0, atol=1e-12)


def test_type_rates_ignores_row_order():
    m, f = toy()
    shuffled = D.type_rates(m.iloc[[2, 0, 1]], f.iloc[[1, 2, 0]])
    np.testing.assert_allclose(shuffled, D.type_rates(m, f), rtol=0, atol=1e-12)


def test_type_rates_refuses_different_customers():
    m, f = toy()
    with pytest.raises(ValueError):
        D.type_rates(m, f.assign(customer_id=[0, 1, 5]))


def test_break_even_ratio():
    F = np.array([[0.1, 0.25], [0.3, 0.25]])
    np.testing.assert_allclose(D.break_even_ratio(F), [5.0, 4.0], rtol=0, atol=1e-12)


def test_decide_labels_and_fields():
    # 10 forests; type 0 always pays at ratio 10 (rate 0.2), type 1 pays in 6 of 10, type 2 never (rate 0.05)
    F = np.column_stack([np.full(10, 0.2), np.r_[np.full(6, 0.15), np.full(4, 0.05)], np.full(10, 0.05)])
    out = D.decide(F, 10.0)
    assert [r["type"] for r in out] == [0, 1, 2]
    assert set(out[0]) == {"type", "rate", "rate_p05", "rate_p95", "contact", "agree", "label"}
    assert out[0]["contact"] is True and out[0]["agree"] == 1.0 and out[0]["label"] == "Robust"
    assert out[1]["contact"] is True and out[1]["agree"] == pytest.approx(0.6) and out[1]["label"] == "Leaning"
    assert out[2]["contact"] is False and out[2]["agree"] == 1.0 and out[2]["label"] == "Robust"
    assert out[1]["rate"] == pytest.approx(0.11)
    assert out[1]["rate_p05"] == pytest.approx(np.quantile(F[:, 1], 0.05))
    assert out[1]["rate_p95"] == pytest.approx(np.quantile(F[:, 1], 0.95))


def test_decide_can_say_depends_on_assumptions():
    """B-066: with LEANING at 0.5 the label could never be "Depends on assumptions" (the majority is at least half)."""
    F = np.array([[0.2], [0.2], [0.2], [0.2], [0.2], [0.2], [0.05], [0.05], [0.05], [0.05]])   # 6 of 10 pay at ratio 10
    assert D.decide(F, 10.0)[0]["label"] == "Leaning"
    F55 = np.vstack([np.full((11, 1), 0.2), np.full((9, 1), 0.05)])                            # 11 of 20: 0.55
    out = D.decide(F55, 10.0)[0]
    assert out["contact"] is True and out["agree"] == pytest.approx(0.55) and out["label"] == "Depends on assumptions"


def test_decide_exact_break_even_does_not_pay():
    out = D.decide(np.full((4, 1), 0.1), 10.0)       # 0.1 * 10 == 1: no profit, so don't contact
    assert out[0]["contact"] is False


def test_decide_python_types():
    out = D.decide(np.full((4, 1), 0.2), 10.0)
    assert type(out[0]["contact"]) is bool and type(out[0]["rate"]) is float and type(out[0]["agree"]) is float


def test_real_data():
    F = D.type_rates(pd.read_csv(MEMBERSHIPS), pd.read_csv(FOREST))
    assert F.shape == (20, 10)
    means = F.mean(axis=0)
    assert means.min() == pytest.approx(0.0627, abs=5e-4)       # the export's reported range: 6.3%-31.7%
    assert means.max() == pytest.approx(0.3172, abs=5e-4)
    assert np.all((F > 0) & (F < 1))


def test_imports_only_numpy_pandas_typing():
    tree = ast.parse(SOURCE.read_text())
    names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert names <= {"numpy", "pandas", "typing"}
