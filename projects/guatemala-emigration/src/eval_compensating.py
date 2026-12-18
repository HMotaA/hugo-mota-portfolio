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


def plant(  # noqa: PLR0911 - one return per error kind
    value: int, kind: str, neighbours: dict[str, list[int]], rng: np.random.Generator
) -> int | None:
    """Return the value with one error of this kind applied, or None when the kind cannot apply to it."""
    t = str(value)
    if kind.startswith("s:"):
        a, b = kind[2], kind[4]
        spots = [i for i, ch in enumerate(t) if ch == a]
        if not spots:
            return None
        i = int(rng.choice(spots))
        out = t[:i] + b + t[i + 1 :]
    elif kind == "transposition":
        spots = [i for i in range(len(t) - 1) if t[i] != t[i + 1]]
        if not spots:
            return None
        i = int(rng.choice(spots))
        out = t[:i] + t[i + 1] + t[i] + t[i + 2 :]
    elif kind == "dropped digit":
        if len(t) < 2:  # noqa: PLR2004 - a one-digit value has nothing left to drop to
            return None
        i = int(rng.integers(len(t)))
        out = t[:i] + t[i + 1 :]
    elif kind == "extra digit":
        i = int(rng.integers(len(t) + 1))
        out = t[:i] + str(int(rng.integers(10))) + t[i:]
    elif kind in ("wrong row", "wrong column"):
        pool = [v for v in neighbours.get(kind.split()[1], []) if v != value]
        if not pool:
            return None
        return int(rng.choice(pool))
    else:
        return None
    new = int(out)
    return None if new == value else new


def rate(  # noqa: PLR0913 - pairs and seed are explicit for tests
    columns: Sequence[dict[str, Any]],
    values: dict[str, int],
    neighbours: dict[str, dict[str, list[int]]],
    type_counts: dict[str, int],
    pairs: int = PAIRS,
    seed: int = SEED,
) -> dict[str, Any]:
    """Return {pairs, unchanged, share}: planted pairs whose column sum still equals the printed check."""
    kinds = sorted(k for k, n in type_counts.items() if n > 0 and k not in SKIP)
    if not kinds:
        raise ValueError("no plantable error types in type_counts")
    weights = np.array([type_counts[k] for k in kinds], dtype=float)
    weights /= weights.sum()
    cols = [c for c in columns if len(c["cell_ids"]) >= 2]  # noqa: PLR2004 - a pair needs two cells
    rng = np.random.default_rng(seed)
    unchanged = done = draws = 0
    while done < pairs:
        draws += 1
        if draws > MAX_DRAWS_PER_PAIR * pairs:
            raise ValueError("too many redrawn pairs: the error model cannot apply to these columns")
        col = cols[int(rng.integers(len(cols)))]
        i, j = rng.choice(len(col["cell_ids"]), 2, replace=False)
        ids = [col["cell_ids"][int(i)], col["cell_ids"][int(j)]]
        new = []
        for cid in ids:
            got = None
            for _ in range(TRIES):
                got = plant(values[cid], kinds[int(rng.choice(len(kinds), p=weights))], neighbours.get(cid, {}), rng)
                if got is not None:
                    break
            new.append(got)
        a, b = new
        if a is None or b is None:
            continue
        total = sum(values[c] for c in col["cell_ids"]) - values[ids[0]] - values[ids[1]] + a + b
        unchanged += int(total == col["printed_check"])
        done += 1
    return {"pairs": pairs, "unchanged": unchanged, "share": unchanged / pairs}
