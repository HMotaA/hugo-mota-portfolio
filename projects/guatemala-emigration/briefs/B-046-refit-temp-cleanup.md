# Brief B-046: each refit deletes its own temp files once saved (exact-code brief)

## Goal
Change `src/part4_final.py` exactly as the diff below shows. The tests in `tests/test_part4_final.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `src/part4_final.py`, `tests/test_part4_final.py`
- **Do not read** `docs/`, `data/`, `config/`, `briefs/`, `reports/` or any other source file: everything you need
  is in this brief. The judge runs the module on the real data.

## Context
Each refit writes about 1.2 GB of CSV files to its own temp folder `workdir/tmp/{b:03d}`. The last run left 200 of
them (240 GB). A refit now deletes its own temp folder once its result file is saved, and never another refit's
(refits run in parallel). A failed refit keeps its temp folder for debugging.

## The change (apply with small targeted edits using the edit tool; do not rewrite the whole file)
```diff
--- a/src/part4_final.py
+++ b/src/part4_final.py
@@ -1,6 +1,7 @@
 """Part 4 final fit and department-cluster refits (prereg-part4 §4-§5, §8; amendment 1, §10)."""
 
 import os
+import shutil
 from concurrent.futures import ThreadPoolExecutor
 from pathlib import Path
 
@@ -61,7 +62,7 @@
 
 def refit(b: int, name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str],
           ab: tuple[float, float], workdir: Path) -> Path:
-    """Refit b as float32 workdir/refit_{b:03d}.npy (kept if present); temp files in workdir/tmp/{b:03d}.
+    """Refit b as float32 workdir/refit_{b:03d}.npy (kept if present); temp dir workdir/tmp/{b:03d}, removed once saved.
 
     Fit on resample(frame, draw(b, departments)), predict target, apply ab unless identity; the MLP is one network
     with seed seed6(5, b, N_REFITS), other models get no seed. Written to a part file, then renamed.
@@ -76,6 +77,7 @@
         part = workdir / f"refit_{b:03d}.part.npy"
         np.save(part, p.astype(np.float32))
         os.replace(part, path)
+        shutil.rmtree(workdir / "tmp" / f"{b:03d}", ignore_errors=True)
     return path
 
 
```

## How to work
- Make the edits with the edit tool, one hunk at a time; then run the checks. Fix only what a check reports.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Do not open, print or run anything in `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/` or the raw census
  files.
- Only edit `src/part4_final.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_final.py tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
