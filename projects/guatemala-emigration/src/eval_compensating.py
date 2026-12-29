"""M1 T-113: compensating-error rate by planted error pairs (judge-written; prereg Amendment 2).

A planted pair puts two errors, drawn from the measured error types, into two distinct cells of one test column and
asks whether the column still sums to its printed check. Descriptive: it says how often the column check could
accept two wrong cells, not how often accepted columns are wrong.
"""

from collections.abc import Sequence
from typing import Any

import numpy as np

SEED = 20261220
PAIRS = 10_000
MAX_DRAWS_PER_PAIR = 100
TRIES = 20
SKIP = {"empty", "separator", "other", "right"}


def slip(t: str, kind: str, rng: np.random.Generator) -> str | None:
    """Return the digits t with one digit slip of this kind, or None when it cannot apply or is no digit slip."""
    if kind == "extra digit":
        i = int(rng.integers(len(t) + 1))
        return t[:i] + str(int(rng.integers(10))) + t[i:]
    if kind == "dropped digit":
        if len(t) < 2:  # noqa: PLR2004 - a one-digit value has nothing left to drop to
            return None
        i = int(rng.integers(len(t)))
        return t[:i] + t[i + 1 :]
    swap = kind == "transposition"
    if not swap and not kind.startswith("s:"):
        return None
    spots = [i for i in range(len(t) - swap) if (t[i] != t[i + 1] if swap else t[i] == kind[2])]
    if not spots:
        return None
    i = int(rng.choice(spots))
    return t[:i] + (t[i + 1] + t[i] + t[i + 2 :] if swap else kind[4] + t[i + 1 :])


def plant(value: int, kind: str, neighbours: dict[str, list[int]], rng: np.random.Generator) -> int | None:
    """Return the value with one error of this kind applied, or None when the kind cannot apply to it."""
    if kind in ("wrong row", "wrong column"):
        pool = [v for v in neighbours.get(kind.split()[1], []) if v != value]
        return int(rng.choice(pool)) if pool else None
    out = slip(str(value), kind, rng)
    return None if out is None or int(out) == value else int(out)


def plant_any(
    value: int, kinds: list[str], weights: np.ndarray, neighbours: dict[str, list[int]], rng: np.random.Generator
) -> int | None:
    """Return the value with an error of a drawn kind; None when none of TRIES drawn kinds applies to it."""
    for _ in range(TRIES):
        got = plant(value, kinds[int(rng.choice(len(kinds), p=weights))], neighbours, rng)
        if got is not None:
            return got
    return None


def plant_pair(
    column: dict[str, Any],
    values: dict[str, int],
    neighbours: dict[str, dict[str, list[int]]],
    errors: tuple[list[str], np.ndarray],
    rng: np.random.Generator,
) -> int | None:
    """Return the column's sum with errors in two drawn cells; None when one of the two takes no error."""
    ids = column["cell_ids"]
    pair = [ids[int(i)] for i in rng.choice(len(ids), 2, replace=False)]
    planted = [plant_any(values[cid], *errors, neighbours.get(cid, {}), rng) for cid in pair]
    change = [new - values[cid] for cid, new in zip(pair, planted, strict=True) if new is not None]
    return sum(values[c] for c in ids) + sum(change) if len(change) == len(pair) else None


def error_kinds(type_counts: dict[str, int]) -> tuple[list[str], np.ndarray]:
    """Return the plantable kinds of error, sorted, and the share of each."""
    kinds = sorted(k for k, n in type_counts.items() if n > 0 and k not in SKIP)
    if not kinds:
        raise ValueError("no plantable error types in type_counts")
    weights = np.array([type_counts[k] for k in kinds], dtype=float)
    return kinds, weights / weights.sum()


def rate(  # noqa: PLR0913 - pairs and seed are explicit for tests
    columns: Sequence[dict[str, Any]],
    values: dict[str, int],
    neighbours: dict[str, dict[str, list[int]]],
    type_counts: dict[str, int],
    pairs: int = PAIRS,
    seed: int = SEED,
) -> dict[str, Any]:
    """Return {pairs, unchanged, share}: planted pairs whose column sum still equals the printed check."""
    errors = error_kinds(type_counts)
    cols = [c for c in columns if len(c["cell_ids"]) >= 2]  # noqa: PLR2004 - a pair needs two cells
    if not cols:
        raise ValueError("no column has two cells to plant a pair in")
    rng = np.random.default_rng(seed)
    unchanged = done = draws = 0
    while done < pairs:
        draws += 1
        if draws > MAX_DRAWS_PER_PAIR * pairs:
            raise ValueError("too many redrawn pairs: the error model cannot apply to these columns")
        col = cols[int(rng.integers(len(cols)))]
        total = plant_pair(col, values, neighbours, errors, rng)
        if total is None:
            continue
        unchanged += int(total == col["printed_check"])
        done += 1
    return {"pairs": pairs, "unchanged": unchanged, "share": unchanged / pairs}
