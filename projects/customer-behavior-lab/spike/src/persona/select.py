"""Chapter 3's four customers per type, by the rule fixed in docs/plans/M5-ai-personas.md section 5 before any of the
recorded answers was read.

1. Start from the 2008-09 customers whose persona answers the 2010 run recorded; remove every customer any pilot used.
2. Type = the highest membership. 3. Keep the type's POOL most typical (highest membership; ties by lower id).
4. Among those, the customers nearest the PERCENTILES of the forest's estimate (ties by lower id; each customer once).
"""

import gzip
import json
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
DECISIONS = REPO / "reports" / "e8" / "decisions_2010_run.jsonl.gz"
MEMBERSHIPS = REPO / "generated" / "simulator" / "memberships.csv.gz"
ESTIMATES = REPO / "generated" / "forest" / "oof_predictions.csv.gz"
PILOTS = REPO / "reports" / "pilots"
GROUP = "2008-09"
POOL = 40
PERCENTILES = (12.5, 37.5, 62.5, 87.5)


def recorded_customers(path: Path = DECISIONS) -> list[int]:
    """The 2008-09 customers with recorded answers, sorted. 2010 rows are never returned."""
    with gzip.open(path, "rt") as lines:
        rows = [json.loads(line) for line in lines if line.strip()]
    return sorted({int(row["customer"]) for row in rows if row["group"] == GROUP})


def pilot_files(root: Path = PILOTS) -> list[Path]:
    """Every pilot's answer file: results.jsonl and part_b.jsonl in each pilot folder."""
    return sorted([*root.glob("*/results.jsonl"), *root.glob("*/part_b.jsonl")])


def pilot_customers(paths: Iterable[Path]) -> set[int]:
    """Every customer id named in the pilot files (their 'customer' field)."""
    used: set[int] = set()
    for path in paths:
        with path.open() as lines:
            used.update(int(json.loads(line)["customer"]) for line in lines if line.strip())
    return used


def pick_four(pool: pd.DataFrame) -> list[int]:
    """From one type's candidates (customer_id, membership, estimate): the POOL most typical, then the customers nearest
    each percentile of their estimates, in percentile order. Raises ValueError if fewer than len(PERCENTILES)."""
    if len(pool) < len(PERCENTILES):
        raise ValueError(f"need at least {len(PERCENTILES)} candidates, got {len(pool)}")
    typical = pool.sort_values(["membership", "customer_id"], ascending=[False, True]).head(POOL)
    targets = np.percentile(typical["estimate"].to_numpy(), PERCENTILES)
    chosen: list[int] = []
    for target in targets:
        left = typical[~typical["customer_id"].isin(chosen)]
        distance = (left["estimate"] - target).abs()
        best = left.assign(distance=distance).sort_values(["distance", "customer_id"]).iloc[0]
        chosen.append(int(best["customer_id"]))
    return chosen


def candidates(memberships: pd.DataFrame, estimates: pd.DataFrame, recorded: Iterable[int],
               used: set[int]) -> pd.DataFrame:
    """customer_id, type (1-10), membership and estimate for recorded customers no pilot used."""
    weights = memberships.filter(like="type_").to_numpy()
    table = pd.DataFrame({"customer_id": memberships["customer_id"].to_numpy(),
                          "type": weights.argmax(axis=1) + 1, "membership": weights.max(axis=1)})
    table = table.merge(estimates.rename(columns={"p_yes": "estimate"})[["customer_id", "estimate"]],
                        on="customer_id", how="inner")
    keep = set(recorded) - used
    return table[table["customer_id"].isin(keep)].reset_index(drop=True)


def select(memberships: pd.DataFrame, estimates: pd.DataFrame, recorded: Iterable[int],
           used: set[int]) -> dict[int, list[int]]:
    """Type (1-10) -> its four customer ids, in percentile order (low to high estimate)."""
    table = candidates(memberships, estimates, recorded, used)
    return {t: pick_four(table[table["type"] == t]) for t in range(1, 11)}


def load_selection() -> dict[int, list[int]]:
    """The selection from the committed files."""
    return select(pd.read_csv(MEMBERSHIPS), pd.read_csv(ESTIMATES), recorded_customers(),
                  pilot_customers(pilot_files()))
