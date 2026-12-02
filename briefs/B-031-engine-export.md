# Brief B-031: engine data for the site (spec brief)

## Goal
Create `spike/src/site_export/engine.py` with the constants and four functions below, then run it once to generate
`site/public/data/v1/engine.json`. The tests in `spike/tests/test_site_engine.py` must pass. **Do not edit any test**,
and do not write the JSON by hand: it is produced by running your module.

## Files to read (only these)
- `spike/tests/test_site_engine.py`
- **Do not open any other file.** What you need from the engine (import it, never re-derive it):
  - `from spike.src.simulator import engine as E`: constants `E.N_SCENARIOS` (200), `E.SEED`, `E.DELTA`,
    `E.ROBUST`, `E.LEANING`, `E.THIN_N`, `E.THIN_FLOOR_SD`, and `E.posterior_arrays(tables) -> dict` returning
    `{"levels": {key: [values...]}, "n_types": int, "R"|"B"|"S": {"alpha"|"beta"|"n_w": numpy array}}`.
  - `from spike.src.simulator.cells import ACCEPT_KEYS, CALLBACK_KEYS, OPEN_KEYS, cell_tables`;
    `cell_tables(history, memberships) -> dict` of three DataFrames.
  - Don't `cd`. Do not import anything from `spike.src.generator`.

## Context
Chapters 4 and 5 run M1's decision engine in the browser. The browser needs the engine's inputs: the Beta posteriors
of every cell (computed by the engine from the synthetic history) and its method constants. `sigma_model` comes from
M1's pilot report (`reports/simulator_pilot.json`, key `check_1_structural` → `sigma_model`).

## Constants and docstring (copy exactly)
```python
"""Decision-A engine data for the site (chapters 4 and 5): the cell posteriors and the engine's constants.

The browser engine (site/src/engine) draws the same futures as spike/src/simulator/engine.py from these Beta
posteriors. Cells come from the synthetic history (generated/spike-v0.9) through the engine's own functions, never
re-derived. Schema: site/schemas/engine.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.engine
"""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from spike.src.simulator import engine as E
from spike.src.simulator.cells import ACCEPT_KEYS, CALLBACK_KEYS, OPEN_KEYS, cell_tables

REPO = Path(__file__).resolve().parents[3]
HISTORY = REPO / "generated" / "spike-v0.9" / "history.csv.gz"
MEMBERSHIPS = REPO / "generated" / "simulator" / "memberships.csv.gz"
PILOT = REPO / "reports" / "simulator_pilot.json"
OUT = REPO / "site" / "public" / "data" / "v1" / "engine.json"
CONTRACT = "site-data/v1"
EXAMPLE_OFFER = {"timing": "after_payday", "clarity": "plain", "lock_in_months": 3, "rate_pct": 2.0}
KEYS = {"R": OPEN_KEYS, "B": CALLBACK_KEYS, "S": ACCEPT_KEYS}
```

## Functions (exact signatures; write exactly these steps, with no extra conditions)
```python
def cells_doc(post: dict[str, Any]) -> dict[str, Any]:
    """The three cell tables as flat row-major arrays, in the engine's order (type first, then the rate's keys)."""
    # For name, keys in KEYS.items() (R, B, S): alpha = post[name]["alpha"]
    # out[name] = {"keys": ["type", *keys], "shape": [int(n) for n in alpha.shape],
    #              "alpha": [float(v) for v in alpha.ravel()], "beta": (same for post[name]["beta"]),
    #              "n_w": (same for post[name]["n_w"])}       <- ravel() is row-major (C order): keep it

def constants_doc(pilot: dict[str, Any], pilot_sha256: str) -> dict[str, Any]:
    """The engine's method constants, with sigma_model read from M1's pilot report."""
    # Keys, in this order: "n_scenarios": E.N_SCENARIOS, "seed": E.SEED, "delta": E.DELTA, "robust": E.ROBUST,
    #   "leaning": E.LEANING, "thin_n": E.THIN_N, "thin_floor_sd": E.THIN_FLOOR_SD, "clip": 1e-9, "tie_eps": 1e-12,
    #   "sigma_model": float(pilot["check_1_structural"]["sigma_model"]),
    #   "sigma_model_source": {"file": "reports/simulator_pilot.json", "sha256": pilot_sha256}

def to_site(history: pd.DataFrame, memberships: pd.DataFrame, pilot_text: str) -> dict[str, Any]:
    """The site-data/v1 engine document."""
    # post = E.posterior_arrays(cell_tables(history, memberships))
    # levels = {k: [v.item() if hasattr(v, "item") else v for v in post["levels"][k]] for k in ACCEPT_KEYS}
    #   (.item() turns numpy numbers into plain int/float so lock-in stays int and rate stays float)
    # Return, keys in this order: "contract": CONTRACT, "n_types": int(post["n_types"]), "levels": levels,
    #   "cells": cells_doc(post),
    #   "constants": constants_doc(json.loads(pilot_text), hashlib.sha256(pilot_text.encode()).hexdigest()),
    #   "example_offer": EXAMPLE_OFFER

def main(argv: list[str]) -> int:
    """Write site/public/data/v1/engine.json (compact JSON, one trailing newline)."""
    # doc = to_site(pd.read_csv(HISTORY), pd.read_csv(MEMBERSHIPS), PILOT.read_text())
    # OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(doc, separators=(",", ":")) + "\n")
    # return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```
Use the module-level `OUT` inside `main` (a test replaces it).

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a test fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `spike/src/site_export/engine.py`, then generate the JSON with `.venv/bin/python -m spike.src.site_export.engine`.
- Allowed libraries: the standard library, pandas (and numpy through the engine). Type hints and the given docstrings.
- **After your last edit, run all of these again and stop only when that final run passes:**
  `.venv/bin/python -m pytest spike/tests/test_site_engine.py -q`, `.venv/bin/ruff check spike`,
  `.venv/bin/python -m mypy spike/src`. Do not run the full test suite; the judge will.
