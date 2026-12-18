"""Tests for scripts/m1_score.py pieces added by prereg Amendment 4."""

import sys
from pathlib import Path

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
