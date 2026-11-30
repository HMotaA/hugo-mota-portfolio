"""Acceptance tests for brief B-013b (decision A cell statistics from the message history).
Written before implementation; the coder may not edit them."""

import ast
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from spike.src.simulator import cells as C

ROOT = Path(__file__).resolve().parents[2]
HISTORY = ROOT / "generated" / "spike-v0.7" / "history.csv.gz"
MEMBERSHIPS = ROOT / "generated" / "simulator" / "memberships.csv.gz"


def toy() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Two customers, two types. Customer 0 is all type 0; customer 1 is half and half."""
    memberships = pd.DataFrame({"customer_id": [1, 0], "type_00": [0.5, 1.0], "type_01": [0.5, 0.0]})
    rows = [  # customer, channel, timing, clarity, lock-in, rate, opened, accepted
        (0, "app", "before_payday", "plain", 3, 2.0, True, True),
        (0, "app", "before_payday", "plain", 3, 2.0, True, False),
        (1, "app", "before_payday", "plain", 3, 2.0, True, True),
        (1, "call", "after_payday", "jargon", 12, 3.0, False, True),   # yes by call-back
        (0, "call", "after_payday", "jargon", 12, 3.0, False, False),
    ]
    history = pd.DataFrame(rows, columns=["customer_id", "channel", "timing", "clarity",
                                          "lock_in_months", "rate_pct", "opened", "accepted"])
    return history, memberships


# ---------- constants ----------

def test_constants():
    assert C.OPEN_KEYS == ["channel", "timing"]
    assert C.CALLBACK_KEYS == ["channel"]
    assert C.ACCEPT_KEYS == ["channel", "timing", "clarity", "lock_in_months", "rate_pct"]
    assert C.COARSE_KEYS == ["clarity", "lock_in_months", "rate_pct"]
    assert C.SHRINK_M == 50.0  # simulator design section 3
    assert C.FLAT_PRIOR == 1.0


# ---------- message weights ----------

def test_message_weights_follow_each_message_customer():
    history, memberships = toy()
    W = C.message_weights(history, memberships)
    assert W.shape == (5, 2)
    np.testing.assert_array_equal(W, [[1, 0], [1, 0], [0.5, 0.5], [0.5, 0.5], [1, 0]])


def test_message_weights_reject_unknown_customer():
    history, memberships = toy()
    history.loc[0, "customer_id"] = 7
    with pytest.raises(ValueError):
        C.message_weights(history, memberships)


# ---------- weighted cells and posteriors ----------

def test_weighted_cells_values_and_order():
    history, memberships = toy()
    W = C.message_weights(history, memberships)
    cells = C.weighted_cells(history, W, ["channel"], "opened", np.ones(5, bool))
    assert list(cells.columns) == ["type", "channel", "n_w", "yes_w"]
    assert cells["type"].tolist() == [0, 0, 1, 1]
    assert cells["channel"].tolist() == ["app", "call", "app", "call"]
    np.testing.assert_allclose(cells["n_w"], [2.5, 1.5, 0.5, 0.5])
    np.testing.assert_allclose(cells["yes_w"], [2.5, 0.0, 0.5, 0.0])
    assert list(cells.index) == [0, 1, 2, 3]


def test_weighted_cells_respects_mask():
    history, memberships = toy()
    W = C.message_weights(history, memberships)
    mask = np.array([True, False, False, False, True])
    cells = C.weighted_cells(history, W, ["channel"], "accepted", mask)
    np.testing.assert_allclose(cells["n_w"], [1.0, 1.0, 0.0, 0.0])
    np.testing.assert_allclose(cells["yes_w"], [1.0, 0.0, 0.0, 0.0])


def test_beta_posterior_adds_prior_and_counts():
    cells = pd.DataFrame({"n_w": [2.5, 0.0], "yes_w": [1.5, 0.0]})
    out = C.beta_posterior(cells, np.array([6.0, 1.0]), np.array([4.0, 1.0]))
    np.testing.assert_allclose(out["alpha"], [7.5, 1.0])
    np.testing.assert_allclose(out["beta"], [5.0, 1.0])
    np.testing.assert_allclose(out["mean"], [0.6, 0.5])
    assert "alpha" not in cells.columns  # input not changed


def test_open_cells():
    history, memberships = toy()
    out = C.open_cells(history, C.message_weights(history, memberships))
    assert list(out.columns) == ["type", "channel", "timing", "n_w", "yes_w", "alpha", "beta", "mean"]
    np.testing.assert_allclose(out["alpha"], [3.5, 1.0, 1.5, 1.0])
    np.testing.assert_allclose(out["beta"], [1.0, 2.5, 1.0, 1.5])
    np.testing.assert_allclose(out["mean"], [3.5 / 4.5, 1 / 3.5, 0.6, 0.4])


def test_callback_cells_use_unopened_messages_only():
    history, memberships = toy()
    out = C.callback_cells(history, C.message_weights(history, memberships))
    assert list(out.columns) == ["type", "channel", "n_w", "yes_w", "alpha", "beta", "mean"]
    assert out["channel"].tolist() == ["call", "call"]
    np.testing.assert_allclose(out["n_w"], [1.5, 0.5])
    np.testing.assert_allclose(out["alpha"], [1.5, 1.5])
    np.testing.assert_allclose(out["beta"], [2.0, 1.0])


def test_accept_cells_shrink_toward_the_coarse_cell():
    history, memberships = toy()
    out = C.accept_cells(history, C.message_weights(history, memberships), m=10.0)
    assert list(out.columns) == ["type", "channel", "timing", "clarity", "lock_in_months", "rate_pct",
                                 "n_w", "yes_w", "coarse_rate", "alpha", "beta", "mean"]
    assert len(out) == 2  # only opened messages: one offer cell per type
    np.testing.assert_allclose(out["coarse_rate"], [0.6, 1.0])
    np.testing.assert_allclose(out["alpha"], [10 * 0.6 + 1.5, 10 * 1.0 + 0.5])
    np.testing.assert_allclose(out["beta"], [10 * 0.4 + 1.0, 0.0])


def test_accept_cells_coarse_rate_pools_channel_and_timing():
    history, memberships = toy()
    history.loc[1, ["channel", "timing"]] = ["sms", "after_payday"]  # same coarse cell, new fine cell
    out = C.accept_cells(history, C.message_weights(history, memberships), m=10.0)
    type0 = out[out["type"] == 0]
    assert len(type0) == 2
    np.testing.assert_allclose(type0["coarse_rate"], [0.6, 0.6])
    np.testing.assert_allclose(type0["n_w"], [1.5, 1.0])


def test_cell_tables_keys():
    history, memberships = toy()
    tables = C.cell_tables(history, memberships, m=10.0)
    assert set(tables) == {"open", "callback", "accept"}
    np.testing.assert_allclose(tables["accept"]["alpha"], [7.5, 10.5])


# ---------- real history (generator v0.6 and the exported memberships) ----------

@pytest.fixture(scope="module")
def real():
    if not (HISTORY.exists() and MEMBERSHIPS.exists()):
        pytest.skip("generated data not present (run the generator and the simulator export)")
    history, memberships = pd.read_csv(HISTORY), pd.read_csv(MEMBERSHIPS)
    return history, memberships, C.cell_tables(history, memberships)


def test_real_tables_cover_every_cell(real):
    _, memberships, tables = real
    n_types = memberships.shape[1] - 1
    assert len(tables["open"]) == n_types * 8
    assert len(tables["callback"]) == n_types * 4
    assert len(tables["accept"]) == n_types * 64


def test_real_weights_add_up(real):
    history, memberships, tables = real
    W = C.message_weights(history, memberships)
    opened = history["opened"].to_numpy(bool)
    for t in range(W.shape[1]):
        assert tables["open"].query("type == @t")["n_w"].sum() == pytest.approx(W[:, t].sum())
        assert tables["accept"].query("type == @t")["n_w"].sum() == pytest.approx(W[opened, t].sum())
        assert tables["callback"].query("type == @t")["n_w"].sum() == pytest.approx(W[~opened, t].sum())
    assert tables["open"]["n_w"].sum() == pytest.approx(len(history))


def test_real_means_are_probabilities(real):
    _, _, tables = real
    for table in tables.values():
        assert ((table["mean"] > 0) & (table["mean"] < 1)).all()


def test_cells_never_import_the_generator_or_sealed():
    tree = ast.parse((ROOT / "spike" / "src" / "simulator" / "cells.py").read_text())
    names = [n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    names += [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
    assert not any("generator" in (n or "") for n in names)
    assert "sealed" not in (ROOT / "spike" / "src" / "simulator" / "cells.py").read_text()
