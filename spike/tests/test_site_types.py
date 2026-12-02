"""B-020b: the ten persona types with 100 real customers each, stratified by real outcome (M3 plan, section 5)."""

import json

import numpy as np
import pandas as pd
import pytest

from spike.src.site_export import types as T
from spike.tests.test_site_contract import validator


@pytest.fixture(scope="module")
def inputs() -> tuple:
    return T.load_inputs()


@pytest.fixture(scope="module")
def doc(inputs: tuple) -> dict:
    return T.to_site(*inputs)


@pytest.mark.parametrize("rate, k", [(0.0543, 5), (0.5478, 55), (0.125, 13), (0.0, 0), (1.0, 100), (0.1087, 11)])
def test_yes_count_rounds_half_up(rate: float, k: int) -> None:
    assert T.yes_count(rate) == k


def test_sample_type_draws_yes_then_no_and_sorts() -> None:
    rows_yes, rows_no = np.arange(0, 40), np.arange(1000, 1500)
    picked = T.sample_type(rows_yes, rows_no, 7, np.random.default_rng(1))
    rng = np.random.default_rng(1)
    expected = np.sort(np.concatenate([rng.choice(rows_yes, 7, replace=False), rng.choice(rows_no, 93, replace=False)]))
    np.testing.assert_array_equal(picked, expected)
    assert len(set(picked.tolist())) == 100 and (picked < 40).sum() == 7


def test_sample_type_refuses_too_few_people() -> None:
    with pytest.raises(ValueError):
        T.sample_type(np.arange(3), np.arange(100, 300), 5, np.random.default_rng(0))


def test_load_inputs_lines_up_with_memberships(inputs: tuple) -> None:
    ids, main_type, said_yes, report = inputs
    assert len(ids) == len(main_type) == len(said_yes) == 31294
    assert said_yes.dtype == np.uint8 and int(said_yes.sum()) == 2853
    assert [r["type"] for r in report] == list(range(10))
    assert np.bincount(main_type, minlength=10).tolist() == [r["size"] for r in report]


def test_document_is_schema_valid(doc: dict) -> None:
    validator("types").validate(doc)


def test_header_and_names(doc: dict) -> None:
    assert list(doc) == ["contract", "sampling", "types"]
    assert doc["sampling"] == {"seed": 20261202, "rule": T.RULE}
    assert [t["type_id"] for t in doc["types"]] == list(range(1, 11))
    assert [t["name"] for t in doc["types"]] == T.NAMES
    assert doc["types"][9]["name"] == "Previous responders"


def test_filled_figures_match_the_printed_rate(doc: dict) -> None:
    for t in doc["types"]:
        assert sum(c["real"]["said_yes"] for c in t["customers"]) == T.yes_count(t["yes_rate"])
    assert [sum(c["real"]["said_yes"] for c in t["customers"]) for t in doc["types"]] == \
        [5, 6, 6, 7, 8, 8, 11, 13, 19, 55]


def test_every_customer_is_real_and_in_their_type(doc: dict, inputs: tuple) -> None:
    ids, main_type, said_yes, report = inputs
    for t in doc["types"]:
        rows = [c["galaxy_index"] for c in t["customers"]]
        assert rows == sorted(rows) and len(set(rows)) == 100
        assert (main_type[rows] == t["type_id"] - 1).all()
        assert [c["customer_id"] for c in t["customers"]] == ids[rows].tolist()
        assert [c["real"]["said_yes"] for c in t["customers"]] == (said_yes[rows] == 1).tolist()
        assert t["size"] == report[t["type_id"] - 1]["size"]
        assert t["yes_rate"] == report[t["type_id"] - 1]["yes_rate"]


def test_no_2010_customer_reaches_the_site(doc: dict) -> None:
    sealed = set(pd.read_csv(T.REPO / "reports/e8/predictions_2010.csv", usecols=["customer_id"]).customer_id)
    shown = {c["customer_id"] for t in doc["types"] for c in t["customers"]}
    assert len(sealed) == 2058 and not shown & sealed


def test_sampling_is_reproducible(inputs: tuple, doc: dict) -> None:
    assert T.to_site(*inputs) == doc


def test_a_report_that_disagrees_is_refused(inputs: tuple) -> None:
    ids, main_type, said_yes, report = inputs
    wrong = [dict(r) for r in report]
    wrong[3]["size"] += 1
    with pytest.raises(ValueError):
        T.to_site(ids, main_type, said_yes, wrong)
    shuffled = [dict(r) for r in report][::-1]
    with pytest.raises(ValueError):
        T.to_site(ids, main_type, said_yes, shuffled)


def test_committed_file_is_fresh_and_compact(doc: dict) -> None:
    assert T.OUT.read_text() == json.dumps(doc, separators=(",", ":")) + "\n"


def test_main_writes_the_file(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(T, "OUT", tmp_path / "v1" / "types.json")
    assert T.main([]) == 0
    assert len(json.loads((tmp_path / "v1" / "types.json").read_text())["types"]) == 10
