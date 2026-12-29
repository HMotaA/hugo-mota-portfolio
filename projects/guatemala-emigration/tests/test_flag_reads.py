"""Tests for scripts/flag_reads.py: each run plan's own examples must be flagged, look-alikes must not."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import flag_reads as fr  # noqa: E402


def row(raw: str, value: int | None, cid: str = "c") -> dict:
    """One synthetic read row."""
    return {"cell_id": cid, "raw": raw, "value": value}


def test_vision_plan_examples() -> None:
    """'8,7g' text without value, ink 35 with no text and value 0, and two numbers are flagged."""
    rows = [
        row("8,7g", None, "a"),
        row("", 0, "b"),
        row("1,203 4,510", None, "c"),
        row("1,203", 1203, "d"),
        row("", 0, "e"),
    ]
    ink = {"b": {"ink": 35}, "e": {"ink": 40}}
    got = fr.vision_flags(rows, ink)
    assert ("a", "text but no value", "8,7g") in got
    assert ("b", "zero from ink near threshold", "ink 35") in got
    assert ("c", "more than one number", "1,203 4,510") in got
    assert not [f for f in got if f[0] in ("d", "e")]


def test_qwen_plan_examples() -> None:
    """Words, a long reply and an empty reply are flagged; a plain number is not."""
    got = fr.qwen_flags(
        [
            row("The number is 1,203", None, "a"),
            row("1,203,445,201", 1203445201, "b"),
            row("", None, "c"),
            row("12,345", 12345, "d"),
        ]
    )
    assert {(f[0], f[1]) for f in got} == {
        ("a", "not just a number"),
        ("a", "reply over 12 characters"),
        ("b", "reply over 12 characters"),
        ("c", "empty reply"),
    }


def test_claude_plan_examples() -> None:
    """'1,2O3' and '12,34' are flagged, '?' is not, and a sheet with 4 '?' is."""
    got = fr.claude_flags(
        [row("1,2O3", None, "a"), row("12,34", None, "b"), row("?", None, "c"), row("7", 7, "d")],
        [{"sheet": "s1", "unreadable": 4}, {"sheet": "s2", "unreadable": 3}],
    )
    assert sorted(got) == [
        ("a", "not digits and commas", "1,2O3"),
        ("b", "misplaced commas", "12,34"),
        ("s1", "more than 3 ?", "4"),
    ]


def test_row_counts() -> None:
    """A reply count that differs from the cell count is flagged with its signed difference."""
    usage = [
        {"row": "r1", "numbers_in_reply": 5, "cells_in_row": 6},
        {"row": "r2", "numbers_in_reply": 6, "cells_in_row": 6},
    ]
    assert fr.row_flags(usage) == [("r1", "count differs", "-1")]
