"""Acceptance tests for brief B-013c (the decision A scenario engine).
Written before implementation; the coder may not edit them."""

import ast
import itertools
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from spike.src.simulator import engine as E
from spike.src.simulator.cells import cell_tables

ROOT = Path(__file__).resolve().parents[2]
HISTORY = ROOT / "generated" / "spike-v0.8" / "history.csv.gz"
MEMBERSHIPS = ROOT / "generated" / "simulator" / "memberships.csv.gz"
LEVELS = {"channel": ["app", "call", "email", "sms"], "timing": ["after_payday", "before_payday"],
          "clarity": ["jargon", "plain"], "lock_in_months": [3, 12], "rate_pct": [2.0, 3.0]}


@pytest.fixture(scope="module")
def tables():
    return cell_tables(pd.read_csv(HISTORY), pd.read_csv(MEMBERSHIPS))


def toy_tables(p_open: float, p_yes: float, p_cb: float, n_w: float = 1e6) -> dict[str, pd.DataFrame]:
    """One type; every cell has the same near-certain posterior (alpha + beta = 1e9)."""
    def table(keys, p):
        rows = [dict(zip(keys, combo)) for combo in itertools.product(*[LEVELS[k] for k in keys])]
        df = pd.DataFrame(rows)
        df.insert(0, "type", 0)
        return df.assign(n_w=n_w, alpha=p * 1e9, beta=(1 - p) * 1e9)
    return {"open": table(["channel", "timing"], p_open), "callback": table(["channel"], p_cb),
            "accept": table(list(LEVELS), p_yes)}


# ---------- constants ----------

def test_constants():
    assert E.N_SCENARIOS == 200 and E.SEED == 20251130 and E.DELTA == 0.01
    assert E.THIN_N == 100 and E.THIN_FLOOR_SD == pytest.approx(0.5 / 1.645)
    assert E.ROBUST == 0.8 and E.LEANING == 0.5
    assert E.DECISIONS == ["channel", "timing", "clarity", "lock_in_months"]


# ---------- posterior arrays ----------

def test_posterior_arrays_shapes_and_levels(tables):
    post = E.posterior_arrays(tables)
    assert post["levels"] == LEVELS and post["n_types"] == 10
    assert post["R"]["alpha"].shape == (10, 4, 2)
    assert post["B"]["beta"].shape == (10, 4)
    assert post["S"]["n_w"].shape == (10, 4, 2, 2, 2, 2)


def test_posterior_arrays_put_each_cell_in_its_place(tables):
    post = E.posterior_arrays(tables)
    a = tables["accept"]
    row = a[(a.type == 8) & (a.channel == "call") & (a.timing == "after_payday") & (a.clarity == "plain")
            & (a.lock_in_months == 3) & (a.rate_pct == 2.0)].iloc[0]
    assert post["S"]["alpha"][8, 1, 0, 1, 0, 0] == row["alpha"]
    o = tables["open"]
    row = o[(o.type == 3) & (o.channel == "sms") & (o.timing == "before_payday")].iloc[0]
    assert post["R"]["beta"][3, 3, 1] == row["beta"]


def test_posterior_arrays_reject_a_missing_cell(tables):
    broken = dict(tables, accept=tables["accept"].iloc[1:])
    with pytest.raises(ValueError):
        E.posterior_arrays(broken)


# ---------- drawing ----------

def test_draw_cells_shape_and_reproducibility():
    cell = {"alpha": np.full((2, 3), 20.0), "beta": np.full((2, 3), 80.0), "n_w": np.full((2, 3), 500.0)}
    a = E.draw_cells(cell, np.random.default_rng(1), 50, 0.0)
    b = E.draw_cells(cell, np.random.default_rng(1), 50, 0.0)
    assert a.shape == (50, 2, 3)
    np.testing.assert_array_equal(a, b)
    assert ((a > 0) & (a < 1)).all()


def test_draw_cells_beta_then_normal_order():
    cell = {"alpha": np.array([3.0, 7.0]), "beta": np.array([9.0, 2.0]), "n_w": np.array([500.0, 50.0])}
    got = E.draw_cells(cell, np.random.default_rng(5), 4, 0.2)
    rng = np.random.default_rng(5)
    p = np.clip(rng.beta(cell["alpha"], cell["beta"], size=(4, 2)), 1e-9, 1 - 1e-9)
    z = rng.standard_normal(size=(4, 2))
    sd = np.array([0.2, max(0.2, E.THIN_FLOOR_SD)])
    np.testing.assert_allclose(got, 1 / (1 + np.exp(-(np.log(p / (1 - p)) + sd * z))), rtol=1e-12)


def test_thin_cells_get_the_floor_and_thick_cells_none():
    cell = {"alpha": np.array([2e8, 2e8]), "beta": np.array([8e8, 8e8]), "n_w": np.array([1000.0, 10.0])}
    d = E.draw_cells(cell, np.random.default_rng(2), 4000, 0.0)
    logit = np.log(d / (1 - d))
    assert logit[:, 0].std() < 1e-3                                   # thick: no noise with sigma_model = 0
    assert logit[:, 1].std() == pytest.approx(E.THIN_FLOOR_SD, rel=0.06)   # thin: the floor


def test_sigma_model_applies_to_every_cell():
    cell = {"alpha": np.array([2e8]), "beta": np.array([8e8]), "n_w": np.array([1000.0])}
    d = E.draw_cells(cell, np.random.default_rng(3), 4000, 0.4)
    assert np.log(d / (1 - d))[:, 0].std() == pytest.approx(0.4, rel=0.06)


# ---------- acceptance and decisions ----------

def test_acceptance_matches_the_formula_cell_by_cell():
    rng = np.random.default_rng(0)
    R, B, S = rng.random((3, 2, 4, 2)), rng.random((3, 2, 4)), rng.random((3, 2, 4, 2, 2, 2, 2))
    A = E.acceptance(R, S, B)
    assert A.shape == S.shape
    for idx in [(0, 1, 2, 1, 0, 1, 0), (2, 0, 3, 0, 1, 1, 1), (1, 1, 0, 1, 1, 0, 1)]:
        n, t, c, tau = idx[:4]
        assert A[idx] == pytest.approx(R[n, t, c, tau] * S[idx] + (1 - R[n, t, c, tau]) * B[n, t, c])


def test_decision_values_take_the_best_over_other_dimensions():
    rng = np.random.default_rng(4)
    A = rng.random((5, 2, 4, 2, 2, 2, 2))
    v = E.decision_values(A, "clarity")
    assert v.shape == (5, 2, 2)
    assert v[3, 1, 0] == A[3, 1, :, :, 0, :, :].max()
    assert E.decision_values(A, "channel")[0, 0, 2] == A[0, 0, 2].max()


def test_regret_summary_hand_example():
    values = np.array([[0.10, 0.105], [0.10, 0.12], [0.10, 0.08], [0.10, 0.115]])[:, None, :]
    s = E.regret_summary(values, 0.01)[0]
    assert s["best"] == 1 and s["mean"] == pytest.approx([0.10, 0.105])
    assert s["expected_regret"] == pytest.approx(0.005)       # only scenario 3 has regret (0.02)
    assert s["p_within"] == 0.75 and s["label"] == "Leaning"
    assert s["equivalent"] == []                               # option 0 is within 1 pt in 2 of 4 only


def test_regret_summary_marks_near_ties_equivalent():
    values = np.array([[0.100, 0.105]] * 10)[:, None, :]
    s = E.regret_summary(values, 0.01)[0]
    assert s["best"] == 1 and s["p_within"] == 1.0 and s["label"] == "Robust" and s["equivalent"] == [0]


def test_regret_summary_depends_label():
    # option 0 has the higher mean (0.118 vs 0.116) but is within 1 pt of the best in only 2 of 5 scenarios
    values = np.array([[0.10, 0.13], [0.14, 0.10], [0.10, 0.12], [0.15, 0.11], [0.10, 0.12]])[:, None, :]
    s = E.regret_summary(values, 0.01)[0]
    assert s["best"] == 0 and s["p_within"] == pytest.approx(0.4) and s["label"] == "Depends on assumptions"


# ---------- run ----------

def test_run_on_a_toy_world_gives_the_exact_acceptance():
    res = E.run(toy_tables(0.6, 0.2, 0.03), n=20)
    s = res["decisions"]["channel"][0]
    assert s["mean"] == pytest.approx([0.6 * 0.2 + 0.4 * 0.03] * 4, abs=1e-4)
    assert s["expected_regret"] == pytest.approx(0, abs=1e-4)


def test_run_on_real_tables(tables):
    start = time.perf_counter()
    res = E.run(tables)
    assert time.perf_counter() - start < 2.0                  # budget: all types x 64 offers x 200 scenarios
    json.dumps(res)
    assert res["n_scenarios"] == 200 and res["seed"] == E.SEED and res["levels"] == LEVELS
    assert set(res["decisions"]) == set(E.DECISIONS)
    for d, rows in res["decisions"].items():
        assert len(rows) == 10
        for r in rows:
            assert r["label"] in {"Robust", "Leaning", "Depends on assumptions"}
            assert r["best_option"] == LEVELS[d][r["best"]]
            assert 0 <= r["p_within"] <= 1 and r["expected_regret"] >= 0
    retirees = res["decisions"]["channel"][8]
    assert retirees["best_option"] == "call" and retirees["label"] == "Robust"
    assert res["decisions"]["channel"][1]["best_option"] == "app"
    assert E.run(tables) == res                                # reproducible


def test_engine_never_imports_the_generator_or_sealed():
    source = (ROOT / "spike" / "src" / "simulator" / "engine.py").read_text()
    tree = ast.parse(source)
    names = [n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    names += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
    assert not any("generator" in (n or "") for n in names)
    assert "sealed" not in source
