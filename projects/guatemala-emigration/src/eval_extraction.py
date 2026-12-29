"""M1 T-112 scorer: exact match, eligibility, decoy gate, vote, bootstrap intervals and error types (judge-written).

Rules from `docs/prereg-extraction.md` (6e399ed, Amendment 1 at 240bcbb): a reading is right when its integer value
equals the truth; an empty reading and a vote abstention are wrong. A reader is scored on a representative cell only
when the accepted value did not use its own reading (`lectores`: V Vision OCR, Q Qwen, E Claude's eye; empty means
the page OCR, so V; row_qwen uses qwen's letter). A machine reader's round (one set) counts when at least 90% of its
decoys are right; a Claude sheet counts only when every decoy on it is right. Intervals are 95% percentile bootstraps
over pages, 2,000 resamples, seed 20261213, paired by resampling the same pages; on the hard set page 89 and the other
pages are resampled separately. The H1 upper bound is the larger of the bootstrap 97.5th percentile and the Wilson
upper bound (Wilson alone with 0 errors).
"""

import math
from collections import Counter
from collections.abc import Callable, Sequence
from typing import Any

import numpy as np

SEED = 20261213
RESAMPLES = 2000
Z95 = 1.959963984540054
LETTER = {"vision_ocr": "V", "qwen": "Q", "row_qwen": "Q", "claude_blind": "E"}
MACHINE_GATE = 0.90
H1_ERROR, H1_UPPER, H1_MIN_N = 0.005, 0.010, 500
VOTERS = ("vision_ocr", "qwen", "claude_blind")


def right(value: int | None, truth: int) -> bool:
    """Return True when the reading is an integer equal to the truth (None is wrong)."""
    return value is not None and int(value) == int(truth)


def eligible(lectores: str | None, reader: str) -> bool:
    """Return True when the accepted value did not use this reader's reading (empty lectores counts as V)."""
    if reader not in LETTER:
        return False
    used = lectores or "V"
    return LETTER[reader] not in used


def wilson(k: int, n: int) -> tuple[float, float]:
    """Return the Wilson 95% interval (low, high) of the share k / n; (0, 1) when n is 0."""
    if n == 0:
        return 0.0, 1.0
    p, z2 = k / n, Z95 * Z95
    centre = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    low = 0.0 if k == 0 else max(0.0, centre - half)
    high = 1.0 if k == n else min(1.0, centre + half)
    return low, high


def machine_round(values: dict[str, int | None], decoy_truth: dict[str, int]) -> dict[str, Any]:
    """Return one machine round's decoy result: n, right, rate and whether it counts (rate >= 0.90)."""
    n = len(decoy_truth)
    k = sum(right(values.get(c), t) for c, t in decoy_truth.items())
    rate = k / n if n else 0.0
    return {"decoys": n, "right": k, "rate": rate, "counts": n > 0 and rate >= MACHINE_GATE}


def claude_sheets(
    sheet_decoys: dict[str, list[str]], values: dict[str, int | None], decoy_truth: dict[str, int]
) -> dict[str, bool]:
    """Return {sheet: counts} where a sheet counts only when every decoy on it is right."""
    return {s: all(right(values.get(c), decoy_truth[c]) for c in ds) for s, ds in sheet_decoys.items()}


def vote3(readings: Sequence[int | None]) -> tuple[int | None, int]:
    """Return (the value at least two parsable readings agree on, its agreement count), else (None, 0)."""
    counts = Counter(v for v in readings if v is not None)
    if not counts:
        return None, 0
    value, k = counts.most_common(1)[0]
    return (value, k) if k >= 2 else (None, 0)  # noqa: PLR2004 - two of three agree


def pages_by_stratum(pg: np.ndarray, st: np.ndarray) -> list[list[int]]:
    """Return the sorted pages of each stratum, strata in name order; a page's stratum is that of its first cell."""
    groups: dict[str, list[int]] = {}
    for p in sorted(set(pg.tolist())):
        groups.setdefault(str(st[pg == p][0]), []).append(p)
    return [groups[g] for g in sorted(groups)]


def page_bootstrap(
    pages: Sequence[int],
    scores: Sequence[Sequence[float]],
    strata: Sequence[str] | None = None,
    stat: Callable[[list[np.ndarray]], float] | None = None,
) -> np.ndarray:
    """Return RESAMPLES bootstrap values of stat over pages (paired: every score list uses the same pages).

    pages[i] is the page of cell i; scores[j][i] is reader j's 0/1 on cell i. Pages are drawn with replacement,
    within each stratum when strata are given (a page's stratum is that of its cells). The default stat is the mean
    of scores[0] minus the mean of scores[1] (or the mean of scores[0] alone with one list).
    """
    pg = np.asarray(pages)
    mats = [np.asarray(s, dtype=float) for s in scores]
    st = np.asarray(strata) if strata is not None else np.zeros(len(pg), dtype=int).astype(str)
    groups = pages_by_stratum(pg, st)
    cells = {p: np.flatnonzero(pg == p) for p in set(pg.tolist())}
    rng = np.random.default_rng(SEED)
    out = np.empty(RESAMPLES)
    for b in range(RESAMPLES):
        idx = np.concatenate([cells[p] for g in groups for p in rng.choice(g, len(g), replace=True)])
        draw = [m[idx] for m in mats]
        out[b] = stat(draw) if stat else (draw[0].mean() - draw[1].mean() if len(draw) > 1 else draw[0].mean())
    return out


def drops_to(longer: str, shorter: str) -> bool:
    """Return True when leaving out one character of `longer` gives `shorter`."""
    return len(longer) == len(shorter) + 1 and any(longer[:i] + longer[i + 1 :] == shorter for i in range(len(longer)))


def digit_change(t: str, v: str) -> str | None:
    """Return how digit string v differs from t when one slip explains it, else None (order as in error_type)."""
    if len(v) == len(t):
        diff = [i for i in range(len(t)) if t[i] != v[i]]
        if len(diff) == 1:
            return f"s:{t[diff[0]]}>{v[diff[0]]}"
        i, j = (diff[0], diff[-1]) if diff else (0, 0)
        swapped = j == i + 1 and (t[i], t[j]) == (v[j], v[i])
        return "transposition" if swapped else None
    if drops_to(t, v):
        return "dropped digit"
    return "extra digit" if drops_to(v, t) else None


def error_type(truth: int, value: int | None, raw: str, neighbours: dict[str, set[int]] | None = None) -> str:
    """Return the error type of a wrong reading, checked in this order.

    empty (no parsable value), separator (same digits as the truth), substitution "s:a>b" (one digit changed, truth
    digit a read as b), transposition (two adjacent digits swapped), dropped digit, extra digit, wrong row (equals a
    cell above or below in the column), wrong column (equals another cell of the row), other.
    """
    t = str(int(truth))
    if value is None:
        digits = "".join(ch for ch in raw if ch.isascii() and ch.isdigit())
        return "separator" if digits == t else "empty"
    v = str(int(value))
    if v == t:
        return "right"
    slip = digit_change(t, v)
    if slip:
        return slip
    nb = neighbours or {}
    if int(value) in nb.get("row", set()):
        return "wrong row"
    return "wrong column" if int(value) in nb.get("column", set()) else "other"


def column_accepted(cells: Sequence[str], reads: dict[str, dict[str, int | None]], printed: int) -> bool:
    """Return True when every cell has two of the three voters agreeing and the agreed values sum to the check."""
    total = 0
    for c in cells:
        value, _ = vote3([reads[r].get(c) for r in VOTERS])
        if value is None:
            return False
        total += value
    return total == printed


def h1(k_wrong: int, n: int, boot_error: np.ndarray | None) -> dict[str, Any]:
    """Return the H1 verdict for k wrong of n eligible cells, with the bootstrap errors when there are errors."""
    if n < H1_MIN_N:
        return {"n": n, "wrong": k_wrong, "verdict": "not testable", "error": k_wrong / n if n else None}
    err = k_wrong / n
    upper = wilson(k_wrong, n)[1]
    if k_wrong and boot_error is not None:
        upper = max(upper, float(np.percentile(boot_error, 97.5)))
    ok = err <= H1_ERROR and upper <= H1_UPPER
    return {"n": n, "wrong": k_wrong, "error": err, "upper": upper, "verdict": "pass" if ok else "miss"}
