"""Hand-computed tests for src/eval_extraction.py (M1 T-112, judge-written scorer)."""

import numpy as np
import pytest

from src import eval_extraction as ev


@pytest.mark.parametrize(("value", "truth", "want"), [(5, 5, True), (None, 5, False), (6, 5, False), (0, 0, True)])
def test_right(value: int | None, truth: int, want: bool) -> None:
    """Exact integer match; None is wrong."""
    assert ev.right(value, truth) is want


@pytest.mark.parametrize(
    ("lectores", "reader", "want"),
    [
        ("", "vision_ocr", False),
        (None, "vision_ocr", False),
        ("", "qwen", True),
        ("VQ", "qwen", False),
        ("VQ", "row_qwen", False),
        ("VQ", "claude_blind", True),
        ("E", "claude_blind", False),
        ("Q", "vision_ocr", True),
        ("V", "vote3", False),
    ],
)
def test_eligible(lectores: str | None, reader: str, want: bool) -> None:
    """Empty lectores means V; row_qwen uses Q; vote3 is never eligible."""
    assert ev.eligible(lectores, reader) is want


def test_wilson_by_hand() -> None:
    """Wilson 95% for 0/500, 12/2500 and 1/1, checked against z2/(n+z2) for 0 errors and statsmodels for 12/2500."""
    lo, hi = ev.wilson(0, 500)
    assert lo == 0.0
    assert hi == pytest.approx(0.0076243, abs=1e-6)
    lo, hi = ev.wilson(12, 2500)
    assert (lo, hi) == pytest.approx((0.0027480, 0.0083715), abs=1e-6)
    assert ev.wilson(0, 0) == (0.0, 1.0)
    assert ev.wilson(1, 1)[1] == 1.0


def test_machine_round_gate_at_90_percent() -> None:
    """9 of 10 right counts; 8 of 10 does not; a missing reading is wrong."""
    truth = {f"d{i}": i for i in range(10)}
    nine = {f"d{i}": i for i in range(9)}
    assert ev.machine_round(nine, truth) == {"decoys": 10, "right": 9, "rate": 0.9, "counts": True}
    eight = {**nine, "d8": 99}
    assert ev.machine_round(eight, truth)["counts"] is False
    assert ev.machine_round({}, {})["counts"] is False


def test_claude_sheets_need_every_decoy() -> None:
    """A sheet counts only when all its decoys are right."""
    truth = {"a": 1, "b": 2, "c": 3}
    got = ev.claude_sheets({"s1": ["a", "b"], "s2": ["c"]}, {"a": 1, "b": 2, "c": None}, truth)
    assert got == {"s1": True, "s2": False}


@pytest.mark.parametrize(
    ("readings", "want"),
    [
        ([5, 5, 7], (5, 2)),
        ([5, 5, 5], (5, 3)),
        ([5, 6, 7], (None, 0)),
        ([None, None, 5], (None, 0)),
        ([None, 4, 4], (4, 2)),
        ([None, None, None], (None, 0)),
    ],
)
def test_vote3(readings: list[int | None], want: tuple[int | None, int]) -> None:
    """Two parsable readings must agree; two empties never agree."""
    assert ev.vote3(readings) == want


@pytest.mark.parametrize(
    ("truth", "value", "raw", "want"),
    [
        (1234, None, "", "empty"),
        (1234, None, "?", "empty"),
        (1234, None, "1.234", "separator"),
        (1234, 1284, "1,284", "s:3>8"),
        (1234, 1324, "1,324", "transposition"),
        (1234, 124, "124", "dropped digit"),
        (1234, 12345, "12,345", "extra digit"),
        (1234, 999, "999", "other"),
        (7, 1, "1", "s:7>1"),
        (1234, 1234, "1,234", "right"),
        (1234, 4231, "4,231", "other"),
    ],
)
def test_error_type(truth: int, value: int | None, raw: str, want: str) -> None:
    """Each type from its string pair, in the documented order."""
    assert ev.error_type(truth, value, raw) == want


def test_error_type_neighbours() -> None:
    """A value equal to a cell above or beside, with no single-digit explanation, is a wrong row or column."""
    nb = {"row": {555}, "column": {777}}
    assert ev.error_type(1234, 555, "555", nb) == "wrong row"
    assert ev.error_type(1234, 777, "777", nb) == "wrong column"
    assert ev.error_type(1234, 1235, "1,235", {"row": {1235}}) == "s:4>5"


def test_column_accepted() -> None:
    """Every cell needs a 2-of-3 value and the agreed values must sum to the check."""
    reads = {"vision_ocr": {"a": 1, "b": 2}, "qwen": {"a": 1, "b": 3}, "claude_blind": {"a": 9, "b": 2}}
    assert ev.column_accepted(["a", "b"], reads, 3) is True
    assert ev.column_accepted(["a", "b"], reads, 4) is False
    reads["claude_blind"]["b"] = 4
    assert ev.column_accepted(["a", "b"], reads, 3) is False


def test_bootstrap_deterministic_and_paired() -> None:
    """Same inputs give the same draws; identical readers give a difference of exactly 0 in every draw."""
    pages = [1, 1, 2, 2, 3]
    a = [1, 0, 1, 1, 0]
    d1 = ev.page_bootstrap(pages, [a, a])
    assert d1.shape == (ev.RESAMPLES,)
    assert np.all(d1 == 0)
    m1 = ev.page_bootstrap(pages, [a])
    m2 = ev.page_bootstrap(pages, [a])
    assert np.array_equal(m1, m2)
    assert 0 <= m1.min() <= m1.max() <= 1
    one = ev.page_bootstrap([1, 2, 3, 4], [[1, 0, 0, 0]])
    assert one.std() > 0
    assert one.mean() == pytest.approx(0.25, abs=0.02)


def test_bootstrap_strata_keep_their_pages() -> None:
    """With page 89 in its own stratum, every draw holds exactly one page-89 page's cells."""
    pages = [89, 89, 5, 6]
    strata = ["page 89", "page 89", "other", "other"]
    marker = [1, 1, 0, 0]
    share = ev.page_bootstrap(pages, [marker], strata, stat=lambda d: float(d[0].sum()))
    assert np.all(share == 2)


def test_h1() -> None:
    """Not testable under 500; 12/2500 misses on the upper bound only; 0/2500 passes on Wilson alone."""
    assert ev.h1(0, 499, None)["verdict"] == "not testable"
    r = ev.h1(0, 2500, None)
    assert r["verdict"] == "pass"
    assert r["upper"] == pytest.approx(0.0015342, abs=1e-6)
    assert ev.h1(12, 2500, np.array([0.001, 0.009]))["verdict"] == "pass"
    assert ev.h1(12, 2500, np.full(10, 0.011))["verdict"] == "miss"
    assert ev.h1(13, 2500, None)["verdict"] == "miss"


def test_seed_and_resamples_are_the_pre_registered_ones() -> None:
    """Catches a changed seed or number of resamples (docs/prereg-extraction.md)."""
    assert ev.SEED == 20261213
    assert ev.RESAMPLES == 2000


def test_row_qwen_shares_the_letter_of_qwen() -> None:
    """Catches row_qwen scored on cells whose accepted value used a Qwen reading, or left out where only V was used."""
    assert ev.eligible("Q", "row_qwen") is False
    assert ev.eligible("V", "row_qwen") is True


def test_claude_sheet_with_one_wrong_decoy_of_two_does_not_count() -> None:
    """Catches a sheet that counts when any decoy, not every decoy, is right."""
    assert ev.claude_sheets({"s1": ["a", "b"]}, {"a": 1, "b": 9}, {"a": 1, "b": 2}) == {"s1": False}


def test_bootstrap_difference_is_the_first_reader_minus_the_second() -> None:
    """Catches a reversed paired difference: a reader always right against one always wrong is +1."""
    assert np.all(ev.page_bootstrap([1, 2, 3], [[1, 1, 1], [0, 0, 0]]) == 1)


def test_bootstrap_draws_as_many_pages_as_there_are() -> None:
    """Catches resamples smaller than the sample, which widen every interval."""
    sizes = ev.page_bootstrap([1, 2, 3, 4], [[1, 0, 0, 0]], stat=lambda d: float(len(d[0])))
    assert np.all(sizes == 4)


def test_h1_uses_the_97_5th_percentile_and_passes_at_the_limit() -> None:
    """Catches another percentile for the upper bound, and an upper bound of exactly 1% being refused."""
    assert ev.h1(12, 2500, np.arange(1001) / 1e5)["upper"] == pytest.approx(0.00975)
    assert ev.h1(12, 2500, np.full(10, 0.010))["verdict"] == "pass"


def test_strata_are_drawn_in_name_order_not_page_order() -> None:
    """The seeded draws follow this order, so another order gives other published intervals."""
    pages, strata = np.array([1, 2, 3, 3]), np.array(["z", "a", "z", "z"])
    assert ev.pages_by_stratum(pages, strata) == [[2], [1, 3]]
