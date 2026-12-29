"""Hand-computed tests for src/eval_compensating.py (M1 T-113)."""

import numpy as np
import pytest

from src import eval_compensating as ec


def rng() -> np.random.Generator:
    """A fixed generator."""
    return np.random.default_rng(1)


def test_plant_deterministic_cases() -> None:
    """Cases with only one possible result."""
    assert ec.plant(1234, "s:3>8", {}, rng()) == 1284
    assert ec.plant(1122, "transposition", {}, rng()) == 1212
    assert ec.plant(7, "wrong row", {"row": [7, 5]}, rng()) == 5
    assert ec.plant(7, "wrong column", {"column": [9]}, rng()) == 9


def test_plant_cannot_apply() -> None:
    """No such digit, no swappable pair, a one-digit drop, no neighbour, an unknown kind: None."""
    assert ec.plant(1234, "s:9>1", {}, rng()) is None
    assert ec.plant(1111, "transposition", {}, rng()) is None
    assert ec.plant(7, "dropped digit", {}, rng()) is None
    assert ec.plant(7, "wrong row", {"row": [7]}, rng()) is None
    assert ec.plant(7, "other", {}, rng()) is None


def test_plant_dropped_and_extra_digit_shapes() -> None:
    """A dropped digit removes one character; an extra digit adds one; never the same value."""
    g = rng()
    for _ in range(50):
        d = str(ec.plant(98765, "dropped digit", {}, g))
        assert len(d) == 4
        assert any("98765"[:i] + "98765"[i + 1 :] == d for i in range(5))
        e = ec.plant(98765, "extra digit", {}, g)
        if e is not None:
            assert any(str(e)[:i] + str(e)[i + 1 :] == "98765" for i in range(6))


def test_rate_swap_always_compensates() -> None:
    """Two cells that swap values keep the sum: share 1."""
    cols = [{"cell_ids": ["a", "b"], "printed_check": 30}]
    nb = {"a": {"column": [20]}, "b": {"column": [10]}}
    got = ec.rate(cols, {"a": 10, "b": 20}, nb, {"wrong column": 3, "empty": 9}, pairs=200)
    assert got == {"pairs": 200, "unchanged": 200, "share": 1.0}


def test_rate_same_direction_never_compensates() -> None:
    """Two substitutions that both raise the value never keep the sum: share 0."""
    cols = [{"cell_ids": ["a", "b"], "printed_check": 31}]
    got = ec.rate(cols, {"a": 10, "b": 21}, {}, {"s:1>2": 5}, pairs=100)
    assert got["unchanged"] == 0


def test_rate_is_seeded_and_refuses_empty_model() -> None:
    """Same seed, same result; no plantable type raises."""
    cols = [{"cell_ids": ["a", "b", "c"], "printed_check": 60}]
    vals = {"a": 10, "b": 20, "c": 30}
    nb = {k: {"row": [10, 20, 30]} for k in vals}
    counts = {"wrong row": 2, "s:1>2": 1, "dropped digit": 1}
    assert ec.rate(cols, vals, nb, counts, pairs=300) == ec.rate(cols, vals, nb, counts, pairs=300)
    with pytest.raises(ValueError, match="no plantable"):
        ec.rate(cols, vals, nb, {"empty": 4, "other": 2}, pairs=5)


def test_rate_stops_when_no_type_can_apply() -> None:
    """A model whose only type never applies raises instead of looping."""
    cols = [{"cell_ids": ["a", "b"], "printed_check": 2}]
    with pytest.raises(ValueError, match="too many redrawn"):
        ec.rate(cols, {"a": 1, "b": 1}, {}, {"dropped digit": 1}, pairs=5)


def test_a_pair_needs_both_errors() -> None:
    """The 7 has no digit 1 to misread, so a pair with it is redrawn, never counted with one error."""
    column = {"cell_ids": ["a", "b"], "printed_check": 17}
    errors = ec.error_kinds({"s:1>2": 1})
    assert ec.plant_pair(column, {"a": 10, "b": 7}, {}, errors, rng()) is None
    assert ec.plant_pair(column, {"a": 10, "b": 71}, {}, errors, rng()) == 20 + 72
