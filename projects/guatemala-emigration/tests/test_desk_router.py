"""Acceptance tests for src/desk_router.py (M3, T-302, brief B-064). Judge-written; the coder may not edit them."""

from __future__ import annotations

import inspect
from pathlib import Path

import numpy as np

from src import desk_router as dr
from src import eval_extraction as ev

ORDER = ["vision_ocr", "qwen", "claude_blind"]
ROOT = Path(__file__).resolve().parents[1]


def test_agreed_needs_two_matching_readings() -> None:
    assert dr.agreed([12, 12, 7]) == {12}
    assert dr.agreed([12, 7, None]) == set()
    assert dr.agreed([None, None, None]) == set()
    assert dr.agreed([5]) == set()
    assert dr.agreed([]) == set()
    assert dr.agreed([3, 4, 3, 4]) == {3, 4}
    assert dr.agreed([0, 0]) == {0}


def test_unique_sum_finds_exactly_one_combination() -> None:
    assert dr.unique_sum([{10}, {20}, {5}], 35) == [10, 20, 5]
    assert dr.unique_sum([{10}, {20}, {5}], 36) is None
    assert dr.unique_sum([{1, 2}, {3}], 5) == [2, 3]
    assert dr.unique_sum([{1, 2}, {2, 1}], 3) is None  # two combinations sum: not unique
    assert dr.unique_sum([{1}, set()], 1) is None
    assert dr.unique_sum([{0}, {0}], 0) == [0, 0]


def test_column_accepted_after_two_readers_and_claude_reads_nothing() -> None:
    reads = {"vision_ocr": {"a": 10, "b": 20}, "qwen": {"a": 10, "b": 20}, "claude_blind": {"a": 99, "b": 99}}
    res = dr.run_column(["a", "b"], reads, 30, ORDER)
    assert res == {
        "accepted": True,
        "step": "qwen",
        "values": {"a": 10, "b": 20},
        "read": {"vision_ocr": ["a", "b"], "qwen": ["a", "b"], "claude_blind": []},
    }


def test_claude_reads_only_cells_without_an_agreed_value() -> None:
    reads = {
        "vision_ocr": {"a": 10, "b": 21, "c": 5},
        "qwen": {"a": 10, "b": 20, "c": 5},
        "claude_blind": {"a": 11, "b": 20, "c": 6},
    }
    res = dr.run_column(["a", "b", "c"], reads, 35, ORDER)
    assert res["accepted"] is True
    assert res["step"] == "claude_blind"
    assert res["values"] == {"a": 10, "b": 20, "c": 5}
    assert res["read"] == {"vision_ocr": ["a", "b", "c"], "qwen": ["a", "b", "c"], "claude_blind": ["b"]}


def test_all_agreed_but_wrong_sum_is_doubtful_at_once() -> None:
    reads = {"vision_ocr": {"a": 10, "b": 20}, "qwen": {"a": 10, "b": 20}, "claude_blind": {"a": 10, "b": 21}}
    res = dr.run_column(["a", "b"], reads, 31, ORDER)
    assert res == {
        "accepted": False,
        "step": None,
        "values": {},
        "read": {"vision_ocr": ["a", "b"], "qwen": ["a", "b"], "claude_blind": []},
    }


def test_cell_without_agreement_after_claude_is_doubtful() -> None:
    reads = {"vision_ocr": {"a": 1, "b": 2}, "qwen": {"a": 1, "b": 3}, "claude_blind": {"a": 1, "b": 4}}
    res = dr.run_column(["a", "b"], reads, 3, ORDER)
    assert res["accepted"] is False
    assert res["step"] is None
    assert res["values"] == {}
    assert res["read"]["claude_blind"] == ["b"]


def test_missing_and_masked_readings_count_as_no_reading() -> None:
    reads = {"vision_ocr": {"a": 7}, "qwen": {"a": None, "b": 8}, "claude_blind": {"a": 7, "b": 8}}
    res = dr.run_column(["a", "b"], reads, 15, ORDER)
    assert res["accepted"] is True
    assert res["values"] == {"a": 7, "b": 8}
    assert res["read"]["claude_blind"] == ["a", "b"]
    res = dr.run_column(["a"], {"vision_ocr": {"a": 7}}, 7, ORDER)
    assert res["accepted"] is False
    assert res["read"] == {"vision_ocr": ["a"], "qwen": ["a"], "claude_blind": ["a"]}


def test_run_desk_keys_and_order() -> None:
    cols = [
        {"cuadro": "A10", "departamento": "Escuintla", "variable": "v1", "printed_check": 3, "cell_ids": ["x", "y"]},
        {"cuadro": "B2", "departamento": "Petén", "variable": "v2", "printed_check": 9, "cell_ids": ["z"]},
    ]
    reads = {r: {"x": 1, "y": 2, "z": 9} for r in ORDER}
    out = dr.run_desk(cols, reads, ORDER)
    assert [o["key"] for o in out] == ["A10|Escuintla|v1", "B2|Petén|v2"]
    assert [o["accepted"] for o in out] == [True, True]
    assert out[0]["values"] == {"x": 1, "y": 2}
    assert set(out[0]) == {"key", "accepted", "step", "values", "read"}


def test_desk_equals_m1_vote_and_column_check_on_random_columns() -> None:
    """With three readers the desk must accept exactly M1's columns, with M1's vote values (rule D2)."""
    rng = np.random.default_rng(20261218)
    accepted = 0
    for _ in range(3000):
        n = int(rng.integers(1, 7))
        cells = [f"c{i}" for i in range(n)]
        truth = [int(rng.integers(0, 40)) for _ in cells]
        reads: dict[str, dict[str, int | None]] = {}
        for r in ORDER:
            vals: dict[str, int | None] = {}
            for c, t in zip(cells, truth, strict=True):
                u = rng.random()
                vals[c] = t if u < 0.75 else (None if u < 0.82 else t + int(rng.integers(1, 3)))
            reads[r] = vals
        printed = sum(truth) if rng.random() < 0.9 else sum(truth) + 1
        res = dr.run_column(cells, reads, printed, ORDER)
        old = ev.column_accepted(cells, {r: reads[r] for r in ORDER}, printed)
        assert res["accepted"] is old
        if old:
            accepted += 1
            assert res["values"] == {c: ev.vote3([reads[r][c] for r in ORDER])[0] for c in cells}
        claude_cells = res["read"]["claude_blind"]
        assert all(not dr.agreed([reads["vision_ocr"][c], reads["qwen"][c]]) for c in claude_cells)
    assert accepted > 500


def test_router_takes_no_labels_and_reads_no_files() -> None:
    src = (ROOT / "src" / "desk_router.py").read_text(encoding="utf-8")
    for word in ("open(", "read_text", "index.jsonl", "truth", "label", "value_published", "subprocess"):
        assert word not in src
    assert list(inspect.signature(dr.run_desk).parameters) == ["columns", "reads", "order"]
    assert list(inspect.signature(dr.run_column).parameters) == ["cells", "reads", "printed", "order"]
