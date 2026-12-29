"""Tests for scripts/m1_review_score.py: the Amendment 3 verdicts."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import m1_review_score as rs  # noqa: E402

ITEM = {"truth": 1234, "reader_value": 1284, "candidates": [1284, 1234], "control": False}
CTRL = {"truth": 50, "reader_value": 80, "candidates": [50, 80], "control": True}


def test_item_verdicts() -> None:
    """Truth chosen, reader value with and without own agreement, both wrong, unreadable, a bad choice."""
    assert rs.verdict(ITEM, None, "B") == "reader wrong"
    assert rs.verdict(ITEM, 1284, "A") == "truth wrong"
    assert rs.verdict(ITEM, None, "A") == "unresolved"
    assert rs.verdict(ITEM, 1234, "A") == "unresolved"
    assert rs.verdict(ITEM, None, "both wrong") == "both wrong"
    assert rs.verdict(ITEM, None, "unreadable") == "unreadable"
    assert rs.verdict(ITEM, None, "") == "no valid choice"


def test_control_verdicts() -> None:
    """A control counts as agreement only when the truth is chosen."""
    assert rs.verdict(CTRL, None, "A") == "chose truth"
    assert rs.verdict(CTRL, 80, "B") == "chose planted value"


def test_own_value() -> None:
    """Numbers with commas parse; '?' and malformed text do not."""
    assert rs.own_value("12,345") == 12345
    assert rs.own_value("7") == 7
    assert rs.own_value("?") is None
    assert rs.own_value("12,34") is None
