# Brief B-013e1: exact answer-key tables for the simulator checks

## Goal
Create the new package `spike/src/checks/` with **two files**: an empty `__init__.py` and `exact.py`, with exactly the code below. They compute, from the sealed generator, the exact cells the simulator estimates (simulator-design.md §6, check 1). The package lives outside `spike/src/simulator/`, which must never import the generator.

Tests: `spike/tests/test_checks_exact.py` (already written). **Do not edit any test. Do not open or change any other file.** Don't `cd`: run every command from the current directory.

## The file `spike/src/checks/__init__.py` (write it exactly)
```python
```

## The file `spike/src/checks/exact.py` (write it exactly)
```python
"""Exact answer-key tables for the simulator checks (B-013e1).

The simulator never sees these: they come from the sealed generator, and only the checks compare against them.
p_accept splits into the part that comes through an opened message and the part through an unopened one
(the call-back route). Averaging those over a type's customers (membership-weighted) gives the exact R, S and B
cells the simulator estimates, and the exact acceptance A per type and offer.
"""

from typing import Any

import numpy as np
import pandas as pd

from spike.src.generator.offers import late_context, send_context
from spike.src.generator.response import (
    p_callback,
    p_decide,
    p_fit,
    p_inertia,
    p_read,
    p_understand,
    p_understand_partial,
)
from spike.src.generator.sampling import make_state
from spike.src.simulator.cells import ACCEPT_KEYS

LEVELS: dict[str, list[Any]] = {"channel": ["app", "call", "email", "sms"], "timing": ["after_payday", "before_payday"],
          "clarity": ["jargon", "plain"], "lock_in_months": [3, 12], "rate_pct": [2.0, 3.0]}


def components(state: dict, offer: dict, ctx: dict, late_ctx: dict, params: dict) -> tuple[float, float, float]:
    """(p_open, p_accept_and_opened, p_accept_and_unopened); the last two sum to p_accept."""
    r, n = params["read"], params["noise"]
    pr = p_read(state, offer, ctx, params)
    pu = p_understand(state, offer, params)
    pf = p_fit(state, offer, ctx, params) * p_inertia(params)
    pd_now = p_decide(state, offer, ctx, params)
    pd_late = p_decide(state, offer, late_ctx, params)
    full = r["full_share_of_read"] * pr
    partial = (1 - r["full_share_of_read"]) * pr
    late = r["late_read_probability"] * (1 - pr)
    none = (1 - r["late_read_probability"]) * (1 - pr)
    p_open = pr + late
    opened = full * pu * pf * pd_now + partial * p_understand_partial(offer, params) * pf * pd_now + late * pu * pf * pd_late
    unopened = none * p_callback(state, offer, params) * pu * pf * pd_now
    keep, rate = 1 - n["replace_probability"], n["replace_probability"] * n["replacement_rate"]
    return p_open, keep * opened + rate * p_open, keep * unopened + rate * (1 - p_open)


def offer_index(offer: dict) -> tuple[int, ...]:
    """The offer's position on the ACCEPT_KEYS grid."""
    return tuple(LEVELS[k].index(offer[k]) for k in ACCEPT_KEYS)


def customer_components(states: list[dict], catalogue: dict, params: dict) -> np.ndarray:
    """(customers, 4, 2, 2, 2, 2, 3) array: p_open, accept-and-opened, accept-and-unopened for every catalogue
    offer, in the catalogue's reference month."""
    shape = tuple(len(LEVELS[k]) for k in ACCEPT_KEYS)
    out = np.zeros((len(states), *shape, 3))
    for i, s in enumerate(states):
        for o in catalogue["offers"]:
            ctx = send_context(s, o, catalogue)
            out[(i, *offer_index(o))] = components(s, o, ctx, late_context(s, ctx), params)
    return out


def exact_tables(comp: np.ndarray, W: np.ndarray) -> dict[str, Any]:
    """Membership-weighted exact cells and acceptance.

    comp: (n, C, Tau, K, L, Rt, 3) from customer_components; W: (n, T) membership weights.
    R[t, c, tau] = weighted mean p_open over customers and the content variants of (c, tau).
    S[t, c, tau, k, l, r] = weighted accept-and-opened / weighted p_open (a ratio of expectations, as the
    history estimates it). B[t, c] = weighted accept-and-unopened / weighted (1 - p_open) over channel c's offers.
    truth[t, ...] = weighted mean p_accept.
    """
    wsum = W.sum(axis=0)                                                   # (T,)
    p_open, acc_o, acc_u = comp[..., 0], comp[..., 1], comp[..., 2]

    def wmean(x: np.ndarray) -> np.ndarray:                              # (n, ...) -> (T, ...)
        return np.tensordot(W, x, axes=([0], [0])) / wsum.reshape(-1, *([1] * (x.ndim - 1)))

    open_t, acc_o_t, acc_u_t = wmean(p_open), wmean(acc_o), wmean(acc_u)
    R = open_t.mean(axis=(3, 4, 5))
    S = acc_o_t / open_t
    B = acc_u_t.sum(axis=(2, 3, 4, 5)) / (1 - open_t).sum(axis=(2, 3, 4, 5))
    return {"R": R, "S": S, "B": B, "truth": acc_o_t + acc_u_t}


def states_and_weights(inputs: pd.DataFrame, traits: pd.DataFrame,
                       memberships: pd.DataFrame) -> tuple[list[dict], np.ndarray]:
    """States in memberships' customer order and the matching (n, T) weight matrix."""
    m = memberships.sort_values("customer_id")
    ids = m["customer_id"].to_numpy()
    inp, tr = inputs.set_index("customer_id").loc[ids], traits.set_index("customer_id").loc[ids]
    states = [make_state(pd.Series({"customer_id": int(c), **inp.loc[c].to_dict()}), tr.loc[c]) for c in ids]
    return states, m.filter(like="type_").to_numpy(dtype=float)
```

## Rules
- Use the write tool once per file listed above; don't rewrite other files.
- Run `.venv/bin/python -m pytest spike/tests/test_checks_exact.py -q`, `.venv/bin/ruff check spike` and `.venv/bin/python -m mypy --warn-unused-ignores spike/src/checks`; all must pass.
- `__init__.py` is empty: write it with empty content.
- Reply with a one-line summary.
