# Brief B-020b: the ten persona types, 100 real customers each (spec brief)

## Goal
Create `spike/src/site_export/types.py` with the constants and five functions below, then run it once to generate
`site/public/data/v1/types.json`. The tests in `spike/tests/test_site_types.py` must pass. **Do not edit any test**,
and do not write the JSON by hand: it is produced by running your module.

## Files to read (only these)
- `spike/tests/test_site_types.py`
- **Do not open any other file** (not the data files: their columns are described below). Don't `cd`.

## Context
Chapter 2 of the site shows each persona type as 100 real people, a filled figure for each who said yes. The 100 are
drawn so the number of filled figures equals the type's printed yes-rate (5 of 100 for a 5.4% type). Inputs:
- `generated/simulator/memberships.csv.gz`: columns `customer_id`, `type_00` … `type_09` (membership probabilities).
  Row i is galaxy point i. A customer's main type is the column with the highest probability (argmax, 0-9).
- `reports/persona_types.json`: key `"types"`, a list of 10 dicts in type order with (among others) `"type"` (0-9),
  `"size"` (customers whose main type it is) and `"yes_rate"` (their real yes-rate).
- `data/raw/bank-additional-full.csv`: separator `;`, column `y` is `"yes"` or `"no"`; the row index is `customer_id`.

## Constants and docstring (copy exactly)
```python
"""Persona types for the site (chapter 2): each type with 100 real customers, stratified by their real outcome.

Inputs: generated/simulator/memberships.csv.gz (who belongs to which type; row i = galaxy point i),
reports/persona_types.json (sizes and yes-rates) and the real outcomes in data/raw/bank-additional-full.csv.
Schema: site/schemas/types.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.types
"""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[3]
MEMBERSHIPS = REPO / "generated" / "simulator" / "memberships.csv.gz"
REPORT = REPO / "reports" / "persona_types.json"
RAW = REPO / "data" / "raw" / "bank-additional-full.csv"
OUT = REPO / "site" / "public" / "data" / "v1" / "types.json"
CONTRACT = "site-data/v1"
SEED = 20261202
PER_TYPE = 100
NAMES = ["Older manual workers", "Young manual workers", "Service workers", "Technicians", "Missing-data group",
         "Married graduates", "Young single graduates", "Young singles", "Retirees", "Previous responders"]
RULE = ("For each type, 100 real customers whose highest membership is that type, drawn at random (seed 20261202): "
        "exactly round(100 x the type's yes-rate) who said yes and the rest who did not, so the filled figures match "
        "the printed rate. Shown in customer order.")
```

## Functions (exact signatures; write exactly these steps, with no extra conditions)
```python
def load_inputs() -> tuple[np.ndarray, np.ndarray, np.ndarray, list[dict[str, Any]]]:
    """Customer ids, main type index 0-9 and real outcome (0/1) per memberships row, and the report's types."""
    # memberships = pd.read_csv(MEMBERSHIPS); ids = memberships["customer_id"].to_numpy()
    # main_type = memberships.filter(like="type_").to_numpy().argmax(axis=1)
    # raw = pd.read_csv(RAW, sep=";", usecols=["y"])
    # said_yes = (raw.loc[ids, "y"] == "yes").to_numpy().astype(np.uint8)
    # return ids, main_type, said_yes, json.loads(REPORT.read_text())["types"]

def yes_count(rate: float) -> int:
    """How many of the 100 said yes: round half up, so 0.0543 -> 5 and 0.5478 -> 55."""
    # int(np.floor(PER_TYPE * rate + 0.5))      (not Python's round(), which rounds half to even)

def sample_type(rows_yes: np.ndarray, rows_no: np.ndarray, k_yes: int, rng: np.random.Generator) -> np.ndarray:
    """Draw k_yes rows from rows_yes and PER_TYPE - k_yes from rows_no (in that order, no replacement); sorted."""
    # picked_yes = rng.choice(rows_yes, size=k_yes, replace=False)       <- first draw
    # picked_no = rng.choice(rows_no, size=PER_TYPE - k_yes, replace=False)  <- second draw
    # return np.sort(np.concatenate([picked_yes, picked_no]))
    # (rng.choice already raises ValueError when there are too few rows: don't add a check.)

def to_site(ids: np.ndarray, main_type: np.ndarray, said_yes: np.ndarray,
            report: list[dict[str, Any]]) -> dict[str, Any]:
    """The site-data/v1 types document."""
    # rng = np.random.default_rng(SEED)   <- ONE generator for all ten types, created once, before the loop
    # for t in range(10), in order:
    #   if report[t]["type"] != t: raise ValueError (the report must list types 0-9 in order)
    #   rows = np.flatnonzero(main_type == t)
    #   if len(rows) != report[t]["size"]: raise ValueError naming the type (t + 1) and both counts
    #   picked = sample_type(rows[said_yes[rows] == 1], rows[said_yes[rows] == 0], yes_count(report[t]["yes_rate"]), rng)
    #   append {"type_id": t + 1, "name": NAMES[t], "size": int(report[t]["size"]),
    #           "yes_rate": float(report[t]["yes_rate"]),
    #           "customers": [{"customer_id": int(ids[r]), "galaxy_index": int(r),
    #                          "real": {"said_yes": bool(said_yes[r])}} for r in picked]}
    # return {"contract": CONTRACT, "sampling": {"seed": SEED, "rule": RULE}, "types": <the list>}

def main(argv: list[str]) -> int:
    """Write site/public/data/v1/types.json (compact JSON, one trailing newline)."""
    # doc = to_site(*load_inputs()); OUT.parent.mkdir(parents=True, exist_ok=True)
    # OUT.write_text(json.dumps(doc, separators=(",", ":")) + "\n"); return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```
Use the module-level `OUT` inside `main` (a test replaces it).

## Known pitfalls
- The order of random draws matters: one generator, types 0 to 9, and within each type the yes draw before the no
  draw. Any other order gives different (wrong) people.
- `galaxy_index` is the memberships row `r`; `customer_id` is `ids[r]`. They differ.
- Convert numpy values with `int()`, `float()`, `bool()` before they go into the dict (JSON can't take numpy types).

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a test fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `spike/src/site_export/types.py`, then generate the JSON with
  `.venv/bin/python -m spike.src.site_export.types`.
- Allowed libraries: the standard library, numpy and pandas. Type hints and the given docstrings; no prints.
- These must pass: `.venv/bin/python -m pytest spike/tests/test_site_types.py -q`, `.venv/bin/ruff check spike`,
  `.venv/bin/python -m mypy spike/src`.
- Do not run the full Python test suite; the judge will.
