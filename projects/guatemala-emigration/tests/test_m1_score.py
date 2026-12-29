"""Tests for scripts/m1_score.py pieces added by prereg Amendment 4."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import m1_score as ms  # noqa: E402


def test_counting_reads_masks_failed_rounds_and_uncounted_sheets() -> None:
    """A failed machine round and a Claude cell outside a counting sheet become None; the rest are kept."""
    reads = {"vision_ocr": {"a": 1, "b": 2}, "qwen": {"a": 1, "b": 2}, "claude_blind": {"a": 1, "b": 2}}
    rounds = {
        "vision_ocr": {"hard": {"counts": False}, "representative": {"counts": True}},
        "qwen": {"hard": {"counts": True}, "representative": {"counts": True}},
    }
    got = ms.counting_reads(reads, rounds, {"b"}, {"a": "hard", "b": "representative"})
    assert got["vision_ocr"] == {"a": None, "b": 2}
    assert got["qwen"] == {"a": 1, "b": 2}
    assert got["claude_blind"] == {"a": None, "b": 2}


def test_wall_speed() -> None:
    """2 h 50 min over 6,891 cells is 1,480.2 s per 1,000; offsets are honoured."""
    run = {"started": "2026-12-18T05:00:30Z", "ended": "2026-12-18T07:50:30Z"}
    assert ms.wall_speed(run, 6891) == 1480.2
    assert ms.wall_speed({"started": "2026-12-17T20:00:00-06:00", "ended": "2026-12-18T02:00:10Z"}, 1000) == 10.0


def test_coverage_counts_only_confident_answers() -> None:
    """Abstentions leave coverage; a confident null is covered and wrong."""
    got = ms.coverage([5, None, 7, None], [5, 6, 8, 9], [True, False, True, True])
    assert got == {"n": 4, "covered": 3, "right": 1}


def _pair(rep: float | None, hard: float | None) -> dict:
    return {"rep_n": int(rep is not None), "rep_high": rep, "hard_n": int(hard is not None), "hard_high": hard}


def test_h3_does_not_hold_on_a_pair_without_cells() -> None:
    """A pair with no shared cells got a bound of 0.0, under every bar, so H3 could hold on no data."""
    good = {"qwen": _pair(0.001, 0.01)}
    assert ms.h3_verdict("pass", good) == "holds"
    assert ms.h3_verdict("pass", good | {"vote3": _pair(None, 0.01)}) == "not testable"
    assert ms.h3_verdict("pass", good | {"vote3": _pair(None, 0.03)}) == "does not hold"
    assert ms.h3_verdict("miss", good) == "does not hold"


def test_h2_breaks_a_tie_for_the_reader_without_errors() -> None:
    """An error of exactly 0 was read as 1 (`error or 1`), so the perfect reader lost its ties."""
    results = {
        "qwen": {"hard": {"accuracy": 0.8}, "error": 0.02},
        "claude_blind": {"hard": {"accuracy": 0.8}, "error": 0.0},
        "row_qwen": {"hard": {"accuracy": 0.8}},
    }
    assert ms.best_single(results) == "claude_blind"


def test_main_never_confirms_h3_on_a_pair_without_cells(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Vision OCR reads everything right and no other reader's round counts: H3 held on pairs that share no cell."""
    index = {r["cell_id"]: r["value"] for r in ms.jl("data/cells/index.jsonl")}
    hard = {r["cell_id"]: r["truth"] for r in ms.jl("data/eval/hard_set.jsonl")}
    decoys = {d["cell_id"] for d in ms.jl("data/eval/decoys.jsonl")}
    right = index | {c: v for c, v in hard.items() if c not in decoys}
    wrong = {c: (-1 if c in decoys else v) for c, v in right.items()}
    reads = {"vision_ocr": right, "qwen": wrong, "claude_blind": {}}
    monkeypatch.setattr(ms, "RAW", {r: {} for r in reads})
    monkeypatch.setattr(ms, "load_reads", lambda: reads)
    monkeypatch.setattr(ms.ev, "eligible", lambda _readers, _reader: True)  # OCR supplied every published label
    assert ms.main([str(tmp_path)]) == 0
    h3 = json.loads((tmp_path / "results/extraction/run_result.json").read_text(encoding="utf-8"))["H3"]
    assert h3["vision_ocr_h1"] == "pass"
    assert h3["pairs"]["qwen"]["rep_n"] == h3["pairs"]["qwen"]["hard_n"] == 0
    assert h3["verdict"] == "not testable"
