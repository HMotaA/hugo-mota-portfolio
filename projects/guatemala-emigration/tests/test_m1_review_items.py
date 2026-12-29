"""Tests for scripts/m1_review_items.py: the control's second candidate."""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import m1_review_items as mr  # noqa: E402


def test_changed_digit_differs_in_exactly_one_place() -> None:
    """Every draw keeps the length and changes exactly one digit (never a leading zero)."""
    g = np.random.default_rng(3)
    for value in (7, 10, 1234, 98765, 100000):
        for _ in range(200):
            new = mr.changed_digit(value, g)
            assert new != value
            a, b = str(value), str(new)
            assert len(a) == len(b)
            assert sum(x != y for x, y in zip(a, b, strict=True)) == 1


def test_constants() -> None:
    """Seed, packet size and control share as the amendment fixes them."""
    assert (mr.SEED, mr.PACKET, mr.CONTROL_SHARE) == (20261221, 25, 0.10)
