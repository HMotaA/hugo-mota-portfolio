# Brief B-047: robustness fits delete their temp files (exact-code brief)

## Goal
Change `src/part4_robust.py` exactly as the diff below shows. The tests in `tests/test_part4_robust.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `src/part4_robust.py`, `tests/test_part4_robust.py`
- **Do not read** `docs/`, `data/`, `config/`, `briefs/`, `reports/` or any other source file: everything you need
  is in this brief. The judge runs the module on the real data.

## Context
Each robustness fit writes about 1.2 GB of CSV files to `workdir/fit`. `predict` now deletes that folder once the
fit has returned its predictions (they are kept in memory and saved by the caller). The docstring also stops
mentioning the old child-18 map: `fn.final_map` now gives the amendment-1 pooled map.

## The change (apply with small targeted edits using the edit tool; do not rewrite the whole file)
```diff
--- a/src/part4_robust.py
+++ b/src/part4_robust.py
@@ -2,6 +2,7 @@
 
 import json
 import os
+import shutil
 import sys
 from concurrent.futures import ThreadPoolExecutor
 from pathlib import Path
@@ -19,9 +20,10 @@
 
 
 def predict(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool, workdir: Path) -> np.ndarray:
-    """Fit on all of frame and predict it; recalibrated models get their child-18 map fitted on this frame."""
+    """Fit on all of frame and predict it; recalibrated models get fn.final_map; workdir/fit is then removed."""
     ab = fn.final_map(name, frame, keys, recalibrate, workdir / "map")
     p = fn.fit_full(name, frame, frame, keys, workdir / "fit")
+    shutil.rmtree(workdir / "fit", ignore_errors=True)
     return p if ab == (0.0, 1.0) else pf.apply_map(p, ab)
 
 
```

## How to work
- Make the edits with the edit tool, one hunk at a time; then run the checks. Fix only what a check reports.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Do not open, print or run anything in `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/` or the raw census
  files.
- Only edit `src/part4_robust.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_robust.py tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
