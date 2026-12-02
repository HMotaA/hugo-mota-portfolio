# Brief B-013d: decision B (whom to contact, real data only)

## Goal
Create **one new file**, `spike/src/simulator/decision_b.py`, with exactly the code below. Tests:
`spike/tests/test_simulator_decision_b.py` (already written). **Do not edit any test. Do not open or change any
other file.** Don't `cd`.

## The file (write it exactly)
```python
"""Decision B (B-013d): whom to contact, from real 2008-09 data only.

F[b, t] is the membership-weighted mean out-of-bag probability of bootstrap forest b for persona type t, with every
customer standardized to one contact (cellular) and campaign type (mass). A contact pays off when
F * value_of_yes > cost_of_contact, so the decision only depends on the ratio value / cost. That ratio is a PM input
(illustrative, labelled); the spread across the bootstrap forests is the real-data uncertainty.
"""

from typing import Any

import numpy as np
import pandas as pd

ROBUST = 0.8   # same labels as decision A: share of forests that agree
LEANING = 0.5


def type_rates(memberships: pd.DataFrame, forest: pd.DataFrame) -> np.ndarray:
    """F[b, t]: membership-weighted mean of forest b's out-of-bag predictions over type t's customers.

    A customer in forest b's bootstrap sample has no prediction (NaN) and is left out of that forest's mean.
    """
    m = memberships.sort_values("customer_id")
    f = forest.sort_values("customer_id")
    if not np.array_equal(m["customer_id"].to_numpy(), f["customer_id"].to_numpy()):
        raise ValueError("memberships and forest cover different customers")
    W = m.filter(like="type_").to_numpy(dtype=float)        # (n, T)
    P = f.filter(like="forest_").to_numpy(dtype=float)      # (n, B)
    seen = ~np.isnan(P)
    num = np.where(seen, P, 0.0).T @ W                      # (B, T)
    den = seen.T.astype(float) @ W
    return num / den


def break_even_ratio(F: np.ndarray) -> np.ndarray:
    """Per type: the value-of-a-yes / cost-of-a-contact ratio above which contacting pays, 1 / mean F."""
    return 1.0 / F.mean(axis=0)


def decide(F: np.ndarray, ratio: float) -> list[dict[str, Any]]:
    """Contact or not, per type, for a given value / cost ratio, with the share of forests that agree."""
    out = []
    for t in range(F.shape[1]):
        pays = F[:, t] * ratio > 1.0
        share = float(pays.mean())
        contact = share >= 0.5
        agree = share if contact else 1.0 - share
        label = "Robust" if agree >= ROBUST else "Leaning" if agree >= LEANING else "Depends on assumptions"
        out.append({"type": t, "rate": float(F[:, t].mean()), "rate_p05": float(np.quantile(F[:, t], 0.05)),
                    "rate_p95": float(np.quantile(F[:, t], 0.95)), "contact": contact, "agree": agree,
                    "label": label})
    return out
```

## Rules
- Use the write tool once to create the file; don't rewrite other files.
- Run `.venv/bin/python -m pytest spike/tests/test_simulator_decision_b.py spike/tests/test_code_quality_d.py -q`,
  `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy --warn-unused-ignores spike/src/simulator`; all must pass.
