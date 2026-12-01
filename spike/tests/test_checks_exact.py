"""B-013e1: exact answer-key tables (spike/src/checks/exact.py)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from spike.src.checks.exact import (
    LEVELS,
    components,
    customer_components,
    exact_tables,
    offer_index,
    states_and_weights,
)
from spike.src.generator.inputs import load_params, select_inputs
from spike.src.generator.offers import late_context, load_offers, send_context
from spike.src.generator.response import p_accept

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "generated" / "spike-v0.9"


@pytest.fixture(scope="module")
def few():
    """Ten real customers of world v0.9 with their states and membership weights."""
    from spike.src.generator.cli import development_block
    memberships = pd.read_csv(ROOT / "generated/simulator/memberships.csv.gz").head(10)
    dev = development_block(ROOT / "data/raw/bank-additional-full.csv")
    inputs = select_inputs(dev.loc[memberships["customer_id"]])
    traits = pd.read_csv(WORLD / "traits.csv.gz")
    traits = traits[traits["customer_id"].isin(memberships["customer_id"])]
    return states_and_weights(inputs, traits, memberships)


def test_levels_match_the_engine_sort_order():
    for key, levels in LEVELS.items():
        assert levels == sorted(levels), key


def test_offer_index_covers_the_catalogue_once():
    catalogue = load_offers()
    idx = {offer_index(o) for o in catalogue["offers"]}
    assert len(idx) == len(catalogue["offers"]) == 64


def test_components_split_p_accept_exactly(few):
    states, _ = few
    params, catalogue = load_params(), load_offers()
    for s in states[:5]:
        for o in catalogue["offers"]:
            ctx = send_context(s, o, catalogue)
            late = late_context(s, ctx)
            p_open, opened, unopened = components(s, o, ctx, late, params)
            assert 0 <= p_open <= 1 and opened >= 0 and unopened >= 0
            assert opened + unopened == pytest.approx(p_accept(s, o, ctx, late, params), abs=1e-12)


def test_states_and_weights_follow_membership_order(few):
    states, W = few
    assert [s["customer_id"] for s in states] == sorted(s["customer_id"] for s in states)
    assert W.shape == (10, 10)
    np.testing.assert_allclose(W.sum(axis=1), 1.0, atol=1e-6)


def test_customer_components_shape(few):
    states, _ = few
    comp = customer_components(states[:3], load_offers(), load_params())
    assert comp.shape == (3, 4, 2, 2, 2, 2, 3)
    assert (comp[..., 0] > 0).all()


def test_exact_tables_on_a_hand_built_case():
    # two customers, each fully in both types (weights 1): R, S, B and truth by hand
    comp = np.zeros((2, 4, 2, 2, 2, 2, 3))
    comp[..., 0] = np.array([0.5, 0.3]).reshape(2, 1, 1, 1, 1, 1)       # p_open
    comp[..., 1] = np.array([0.10, 0.06]).reshape(2, 1, 1, 1, 1, 1)     # accept and opened
    comp[..., 2] = np.array([0.02, 0.01]).reshape(2, 1, 1, 1, 1, 1)     # accept and unopened
    W = np.array([[1.0, 1.0], [1.0, 1.0]])
    T = exact_tables(comp, W)
    assert T["R"].shape == (2, 4, 2) and T["S"].shape == (2, 4, 2, 2, 2, 2) and T["B"].shape == (2, 4)
    assert T["R"][0, 0, 0] == pytest.approx(0.4)
    assert T["S"][0, 0, 0, 0, 0, 0] == pytest.approx(0.16 / 0.8)
    assert T["B"][0, 0] == pytest.approx(0.03 / 1.2)
    assert T["truth"][0, 0, 0, 0, 0, 0] == pytest.approx(0.095)


def test_exact_tables_weight_by_membership():
    comp = np.zeros((2, 4, 2, 2, 2, 2, 3))
    comp[0, ..., 0], comp[1, ..., 0] = 0.2, 0.6
    W = np.array([[0.75, 0.25], [0.25, 0.75]])
    T = exact_tables(comp, W)
    assert T["R"][0, 0, 0] == pytest.approx(0.75 * 0.2 + 0.25 * 0.6)
    assert T["R"][1, 0, 0] == pytest.approx(0.25 * 0.2 + 0.75 * 0.6)


def test_checks_package_is_outside_the_simulator():
    assert not (ROOT / "spike" / "src" / "simulator" / "exact.py").exists()
