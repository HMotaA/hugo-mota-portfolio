# Brief B-020a: the galaxy, re-encoded for the site (spec brief)

## Goal
Create `spike/src/site_export/galaxy.py` with the constants and five functions below, then run it once to generate
`site/public/data/v1/galaxy.json`. The tests in `spike/tests/test_site_galaxy.py` must pass. **Do not edit any test**,
and do not write the JSON by hand: it is produced by running your module.

## Files to read (only these)
- `spike/tests/test_site_galaxy.py`
- **Do not open any other file**, and in particular not `design/story/galaxy.json` (440 KB on one line): everything you
  need about its format is below. Don't `cd`.

## Context
Chapter 1 of the site shows 31,294 real customers as points. A prototype file, `design/story/galaxy.json`, already
holds them; this module converts it, **without changing any value**, into the site's data format. The source holds:
- `points`: one string of digits, 14 characters per point: x, y, z as 4 digits each (`0000`–`9999`), then the type
  digit (`0`–`9`), then the yes digit (`0`/`1`). Example record `00010002999931`: x=1, y=2, z=9999, type 3, yes 1.
- `scale` (`{"min": [3 floats], "span": float}`), `anchors` (10 × 3 floats), `order` (10 ints), `height` (`lo`, `hi`,
  `y0`, `y1`), `mixed_share` (float), and other keys you ignore.

## Constants and docstring (copy exactly)
```python
"""Galaxy data for the site (chapter 1): re-encodes design/story/galaxy.json losslessly into site-data/v1.

Point i is row i of generated/simulator/memberships.csv.gz. Positions stay the prototype's 0..9999 integers (M3-5:
re-encode, don't rebuild), stored as little-endian int16; type and outcome as uint8. Schema:
site/schemas/galaxy.schema.json. Run from the repo root:  .venv/bin/python -m spike.src.site_export.galaxy
"""

import base64
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[3]
SOURCE = REPO / "design" / "story" / "galaxy.json"
OUT = REPO / "site" / "public" / "data" / "v1" / "galaxy.json"
CONTRACT = "site-data/v1"
N_POINTS = 31294
Q_MAX = 9999
RECORD = 14  # characters per point: x, y, z as 4 digits each, then the type digit (0-9), then the yes digit (0/1)
```

## Functions (exact signatures; write exactly these steps, with no extra conditions)
```python
def decode_points(points: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Split the prototype's digit string into positions (n, 3) int16, type index (n,) uint8 0-9, yes (n,) uint8."""
    # 1. If len(points) % RECORD != 0 or not points.isdigit(): raise ValueError.
    # 2. Vectorised, no Python loop over points:
    #      digits = np.frombuffer(points.encode("ascii"), dtype=np.uint8).reshape(-1, RECORD) - ord("0")
    #      weights = np.array([1000, 100, 10, 1])
    #      positions = np.stack([digits[:, 4*k : 4*k + 4] @ weights for k in range(3)], axis=1).astype(np.int16)
    #      types = digits[:, 12].astype(np.uint8);  yes = digits[:, 13].astype(np.uint8)
    # 3. If yes.max(initial=0) > 1: raise ValueError.  Return (positions, types, yes).

def _b64(array: np.ndarray, dtype: str) -> str:
    """Base64 of the array's bytes in the given little-endian dtype."""
    # base64.b64encode(np.ascontiguousarray(array, dtype=dtype).tobytes()).decode("ascii")

def to_site(galaxy: dict[str, Any]) -> dict[str, Any]:
    """The site-data/v1 galaxy document built from the prototype's galaxy.json."""
    # positions, types, yes = decode_points(galaxy["points"])
    # If len(yes) != N_POINTS: raise ValueError naming both counts.
    # Return a dict with exactly these keys, in this order:
    #   "contract": CONTRACT
    #   "n": N_POINTS
    #   "scale": {"min": galaxy["scale"]["min"], "span": galaxy["scale"]["span"], "q_max": Q_MAX}
    #   "layout": {"anchors": ..., "order": ..., "height": ..., "mixed_share": ...}   (copied from galaxy, unchanged)
    #   "positions": _b64(positions, "<i2")      (n x 3 values, row by row: x, y, z of point 0, then point 1, ...)
    #   "type_id": _b64(types + 1, "u1")         (1-10: the numeral, not the 0-9 index)
    #   "said_yes": _b64(yes, "u1")

def from_site(doc: dict[str, Any]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Decode a site galaxy document: positions (n, 3) int16, type_id (n,) uint8 1-10, said_yes (n,) uint8."""
    # np.frombuffer(base64.b64decode(doc["positions"]), dtype="<i2").reshape(-1, 3), and dtype "u1" for the other two.

def main(argv: list[str]) -> int:
    """Write site/public/data/v1/galaxy.json (compact JSON, one trailing newline)."""
    # doc = to_site(json.loads(SOURCE.read_text()))
    # OUT.parent.mkdir(parents=True, exist_ok=True)
    # OUT.write_text(json.dumps(doc, separators=(",", ":")) + "\n");  return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```
Use the module-level `OUT` inside `main` (a test replaces it).

## Known pitfalls
- `"<i2"` means little-endian int16: write it exactly like that, not `np.int16` (which follows the machine).
- `types + 1` on a uint8 array stays uint8 (values 1-10, no overflow).
- `digits[:, a:b] @ weights` gives int64; cast with `.astype(np.int16)` only after the stack.

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a test fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `spike/src/site_export/galaxy.py`, then generate the JSON with
  `.venv/bin/python -m spike.src.site_export.galaxy`.
- Allowed libraries: the standard library and numpy. Type hints and the given docstrings; no prints.
- These must pass: `.venv/bin/python -m pytest spike/tests/test_site_galaxy.py -q`, `.venv/bin/ruff check spike`,
  `.venv/bin/python -m mypy spike/src`.
- Do not run the full Python test suite; the judge will.
