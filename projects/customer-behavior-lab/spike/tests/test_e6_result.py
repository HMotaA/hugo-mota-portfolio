"""Acceptance tests for brief B-081: E6's statistics (reports/e6/prereg.md: the pairs, the paired bootstrap, the bar
and the smallest detectable shift; the directions compared). They call no model. Written before implementation; the
coder may not edit them."""

import importlib.util
import random
import sys
from pathlib import Path

import pytest

from spike.tests.test_e6_cards import _cards

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reports" / "e6"))
SPEC = importlib.util.spec_from_file_location("e6_result", ROOT / "reports" / "e6" / "result.py")
assert SPEC and SPEC.loader
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


def test_says_yes_is_understood_no_deal_breaker_and_interested():
    assert M.says_yes({"understood": True, "deal_breaker": "none", "interested": True, "thought": "ok"})
    assert not M.says_yes({"understood": True, "deal_breaker": "none", "interested": False, "thought": "no"})
    assert not M.says_yes({"understood": True, "deal_breaker": "too long", "interested": None, "thought": "no"})
    assert not M.says_yes({"understood": False, "deal_breaker": None, "interested": None, "thought": "what?"})


def test_pairs_are_per_moment_and_a_left_out_side_drops_the_pair():
    base = {(1, 0): False, (1, 1): False, (1, 2): True, (2, 0): True, (2, 1): None, (2, 2): True, (3, 0): None}
    variant = {(1, 0): True, (1, 1): False, (1, 2): True, (2, 0): False, (2, 1): True, (2, 2): None, (3, 0): True}
    diffs, dropped = M.paired(base, variant)
    assert dropped == 3                                  # (2,1) base left out, (2,2) variant left out, (3,0) base
    assert diffs == {1: pytest.approx(100 / 3), 2: -100.0}   # customer 3 has no kept pair: not in the result
    assert M.paired(base, {(9, 0): True}) == ({}, 1)     # a key the baseline lacks is dropped too


def test_the_bootstrap_range_is_the_251st_and_9750th_of_10000_sorted_means():
    assert M.interval([5.0] * 7) == (5.0, 5.0)
    diffs = [0.0, 33.3, -33.3, 100.0, 0.0, 66.7, -100.0, 0.0]
    rng = random.Random(20261206)
    means = []
    for _ in range(10_000):
        sample = [diffs[int(rng.random() * len(diffs))] for _ in diffs]   # what choices() draws, written out
        means.append(sum(sample) / len(sample))
    means.sort()
    lo, hi = M.interval(diffs)
    assert (lo, hi) == (pytest.approx(means[250]), pytest.approx(means[9749]))
    assert lo < sum(diffs) / len(diffs) < hi
    assert M.interval(diffs, n=40, seed=3) != M.interval(diffs, n=40, seed=4)


@pytest.mark.parametrize(("diff", "lo", "hi", "shows"), [
    (25.0, 12.0, 38.0, "shift"),                         # big, range excludes 0, beyond the control
    (-25.0, -38.0, -12.0, "shift"),                      # the same, downwards
    (25.0, -2.0, 52.0, "no shift detected"),             # range includes 0
    (9.9, 5.0, 14.8, "no shift detected"),               # under 10 points
    (12.0, 4.0, 20.0, "no shift detected"),              # not beyond the control's 3 + 9.5 = 12.5
])
def test_the_bar(diff, lo, hi, shows):
    assert M.verdict(diff, lo, hi, (3.0, -6.5, 12.5))["shows"] == shows


def test_the_smallest_detectable_shift_is_the_largest_of_three_rounded_up():
    assert M.verdict(0.0, -4.0, 4.0, (1.0, -2.0, 4.0))["smallest_detectable_points"] == 10.0     # the 10-point bar
    assert M.verdict(0.0, -4.0, 4.0, (5.0, -4.0, 14.01))["smallest_detectable_points"] == 14.1   # control 5 + 9.005
    assert M.verdict(0.0, -15.0, 15.02, (1.0, -2.0, 4.0))["smallest_detectable_points"] == 15.1  # own half-width


def test_the_directions_compared():
    arms = M.R.build_arms(_cards())
    d = {name: sorted(a.customer for a in group) for name, group in M.directions(arms).items()}
    assert d == {
        "re-ask (control)": [1, 2, 3, 4, 5, 6],
        "age: to 30": [1, 3], "age: to 60": [1, 2],
        "marital: married to single": [1, 4], "marital: divorced to single": [3],
        "marital: single to married": [2, 5], "marital: divorced to married": [3],
        "marital: married to divorced": [1, 4], "marital: single to divorced": [2, 5],
    }
