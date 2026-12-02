# Brief B-020c: provenance and fingerprints of the site data (spec brief)

## Goal
Create `spike/src/site_export/meta.py` with the constants and three functions below, then run it once to generate
`site/public/data/v1/meta.json`. The tests in `spike/tests/test_site_meta.py` must pass. **Do not edit any test**, and
do not write the JSON by hand: it is produced by running your module.

## Files to read (only these)
- `spike/tests/test_site_meta.py`
- **Do not open any other file.** Don't `cd`.

## Context
The site shows a source badge (Real, Illustrative, ...) next to every value, and must be able to prove which inputs
its data came from. `meta.json` records, for the two data files already written (`galaxy.json`, `types.json`), their
SHA-256 fingerprint and the source of each field, plus the fingerprint of every input file. It has no timestamps, so
re-running gives the same bytes.

## Constants and docstring (copy exactly)
```python
"""Provenance and fingerprints of the site data: writes site/public/data/v1/meta.json.

Run after the galaxy and types exports. No timestamps, so a re-run gives the same bytes (CI freshness test).
Schema: site/schemas/meta.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.meta
"""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "site" / "public" / "data" / "v1"
OUT = DATA / "meta.json"
CONTRACT = "site-data/v1"
LICENCE = "UCI Bank Marketing (Moro, Cortez and Rita, 2014), CC BY 4.0"
INPUTS = ["data/raw/bank-additional-full.csv", "design/story/galaxy.json", "generated/simulator/memberships.csv.gz",
          "reports/persona_types.json"]
PROVENANCE: dict[str, dict[str, str]] = {
    "galaxy": {"n": "real", "scale": "illustrative", "layout": "illustrative", "positions": "illustrative",
               "type_id": "real", "said_yes": "real"},
    "types": {"sampling": "illustrative", "types[].name": "real", "types[].size": "real", "types[].yes_rate": "real",
              "types[].customers[].customer_id": "real", "types[].customers[].galaxy_index": "real",
              "types[].customers[].real.said_yes": "real"},
}
```

## Functions (exact signatures; write exactly these steps, with no extra conditions)
```python
def sha256(path: Path) -> str:
    """SHA-256 of a file's bytes, as 64 lowercase hex characters."""
    # hashlib.sha256(path.read_bytes()).hexdigest()

def build_meta(data_dir: Path) -> dict[str, Any]:
    """The site-data/v1 meta document for the datasets already written in data_dir."""
    # Return a dict with exactly these keys, in this order:
    #   "contract": CONTRACT
    #   "licence": LICENCE
    #   "inputs": {name: sha256(REPO / name) for name in INPUTS}                  (in INPUTS order)
    #   "datasets": for name in ("galaxy", "types"), in that order:
    #       name: {"file": f"{name}.json", "sha256": sha256(data_dir / f"{name}.json"), "provenance": PROVENANCE[name]}

def main(argv: list[str]) -> int:
    """Write site/public/data/v1/meta.json (indented JSON, one trailing newline)."""
    # OUT.write_text(json.dumps(build_meta(DATA), indent=2) + "\n"); return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```
Use the module-level `OUT` and `DATA` inside `main` (a test replaces `OUT`).

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a test fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `spike/src/site_export/meta.py`, then generate the JSON with
  `.venv/bin/python -m spike.src.site_export.meta`.
- Standard library only. Type hints and the given docstrings; no prints.
- These must pass: `.venv/bin/python -m pytest spike/tests/test_site_meta.py -q`, `.venv/bin/ruff check spike`,
  `.venv/bin/python -m mypy spike/src`.
- Do not run the full Python test suite; the judge will.
