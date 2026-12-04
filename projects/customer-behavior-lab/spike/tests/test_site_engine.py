"""B-031: engine.json, the decision-A engine's cell posteriors and constants for the browser (M4 plan, section 4)."""

import hashlib
import json

import numpy as np
import pandas as pd
import pytest

from spike.src.simulator import engine as E
from spike.src.simulator.cells import cell_tables
from spike.src.site_export import engine as X
from spike.tests.test_site_contract import validator


@pytest.fixture(scope="module")
def inputs() -> tuple[pd.DataFrame, pd.DataFrame, str, pd.DataFrame]:
    return pd.read_csv(X.HISTORY), pd.read_csv(X.MEMBERSHIPS), X.PILOT.read_text(), pd.read_csv(X.STANDARDIZED)


@pytest.fixture(scope="module")
def doc(inputs: tuple) -> dict:
    return X.to_site(*inputs)


@pytest.fixture(scope="module")
def post(inputs: tuple) -> dict:
    return E.posterior_arrays(cell_tables(inputs[0], inputs[1]))


def test_document_is_schema_valid(doc: dict) -> None:
    validator("engine").validate(doc)
    assert list(doc) == ["contract", "n_types", "levels", "cells", "constants", "example_offer", "decision_b"]


def test_levels_in_the_engine_order(doc: dict) -> None:
    assert doc["levels"] == {"channel": ["app", "call", "email", "sms"], "timing": ["after_payday", "before_payday"],
                             "clarity": ["jargon", "plain"], "lock_in_months": [3, 12], "rate_pct": [2.0, 3.0]}
    assert isinstance(doc["levels"]["lock_in_months"][0], int)
    assert isinstance(doc["levels"]["rate_pct"][0], float)


@pytest.mark.parametrize("name, keys, shape", [
    ("R", ["type", "channel", "timing"], [10, 4, 2]),
    ("B", ["type", "channel"], [10, 4]),
    ("S", ["type", "channel", "timing", "clarity", "lock_in_months", "rate_pct"], [10, 4, 2, 2, 2, 2]),
])
def test_tables_are_flat_row_major_copies_of_the_engine(doc: dict, post: dict, name: str, keys: list, shape: list) -> None:
    table = doc["cells"][name]
    assert table["keys"] == keys and table["shape"] == shape
    for field in ("alpha", "beta", "n_w"):
        assert len(table[field]) == int(np.prod(shape))
        np.testing.assert_array_equal(np.array(table[field]).reshape(shape), post[name][field])


def test_a_named_cell_matches_the_cell_table(doc: dict, inputs: tuple) -> None:
    """Contract: type 3, sms, before payday (R) has the same posterior mean in the file and in the cell table."""
    open_cells = cell_tables(inputs[0], inputs[1])["open"]
    row = open_cells[(open_cells.type == 3) & (open_cells.channel == "sms") & (open_cells.timing == "before_payday")]
    i = ((3 * 4) + 3) * 2 + 1
    a, b = doc["cells"]["R"]["alpha"][i], doc["cells"]["R"]["beta"][i]
    assert a / (a + b) == pytest.approx(float(row["mean"].iloc[0]), rel=1e-12)


def test_constants_are_the_engine_s(doc: dict, inputs: tuple) -> None:
    c = doc["constants"]
    assert (c["n_scenarios"], c["seed"], c["delta"], c["robust"], c["leaning"]) == (200, 20251130, 0.01, 0.8, 0.5)
    assert (c["thin_n"], c["thin_floor_sd"], c["clip"], c["tie_eps"]) == (100, 0.5 / 1.645, 1e-9, 1e-12)
    pilot = json.loads(inputs[2])
    assert c["sigma_model"] == pilot["check_1_structural"]["sigma_model"]
    assert c["sigma_model_source"] == {"file": "reports/simulator_pilot.json",
                                       "sha256": hashlib.sha256(inputs[2].encode()).hexdigest()}


def test_example_offer(doc: dict) -> None:
    assert doc["example_offer"] == {"timing": "after_payday", "clarity": "plain", "lock_in_months": 3, "rate_pct": 2.0}
    assert doc["n_types"] == 10 and doc["contract"] == "site-data/v1"


def test_decision_b_block_is_the_type_rates(doc: dict, inputs: tuple) -> None:
    """B-066: decision B's 20 x 10 rates, type 1 first, from the standardized forests (not the raw bootstrap file)."""
    from spike.src.simulator import decision_b as D
    rates = D.type_rates(inputs[1], inputs[3])
    block = doc["decision_b"]
    assert np.allclose(np.array(block["rates"]), rates, atol=5e-7)
    assert np.array(block["rates"]).shape == (20, 10)
    assert (block["robust"], block["leaning"]) == (0.8, 0.6)
    assert block["source"] == "generated/simulator/standardized_forest.csv.gz"


def test_size_budget(doc: dict) -> None:
    import gzip
    assert len(gzip.compress((json.dumps(doc, separators=(",", ":")) + "\n").encode(), 9)) <= 60 * 1024


def test_committed_file_is_fresh_and_compact(doc: dict) -> None:
    assert X.OUT.read_text() == json.dumps(doc, separators=(",", ":")) + "\n"


def test_main_writes_the_file(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(X, "OUT", tmp_path / "v1" / "engine.json")
    assert X.main([]) == 0
    assert json.loads((tmp_path / "v1" / "engine.json").read_text())["n_types"] == 10
