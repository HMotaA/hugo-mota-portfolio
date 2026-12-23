# Brief B-118: type annotations in the Part 4 run modules (exact-code brief, edits to 3 files)

## Goal
Edit the 3 files below exactly as the diff shows. The tests in `tests/test_type_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/part4_bakeoff.py`
- `src/part4_outputs.py`
- `src/part4_robust.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the type findings accepted as a baseline on 2026-12-16. The edits add missing type arguments and name a few
returned values with their type. No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/part4_bakeoff.py b/src/part4_bakeoff.py
index af89ad2..e197dac 100644
--- a/src/part4_bakeoff.py
+++ b/src/part4_bakeoff.py
@@ -38,7 +38,7 @@ def fold_predictions(frame: pd.DataFrame, keys: list[str], workdir: Path) -> pd.
 
 def recalibrated(pred: pd.DataFrame, frame: pd.DataFrame, keys: list[str], name: str, workdir: Path) -> np.ndarray:
     """Model `name`'s held-out predictions, each fold mapped by its inner map (child = fold) fitted on its 17."""
-    out = pred[name].to_numpy().copy()
+    out: np.ndarray = pred[name].to_numpy().copy()
     for f, d in enumerate(sorted(frame["dep"].unique())):
         ab = pf.inner_map(name, frame[frame["dep"] != d], keys, f, workdir / "tmp")
         rows = (pred["fold"] == f).to_numpy()
@@ -65,12 +65,12 @@ def main(argv: list[str]) -> int:
     for name in sc.ORDER:
         raw = sc.scores(pred[name].to_numpy(), py, ev)
         rows.append({"modelo": name, "version": "original", **raw})
-        final[name], qualified[name] = pred[name].to_numpy(), raw["calibrado"]
+        final[name], qualified[name] = pred[name].to_numpy(), bool(raw["calibrado"])
         if not raw["calibrado"]:
             final[name] = recalibrated(pred, frame, p4.CORE, name, work)
             rec = sc.scores(final[name], py, ev)
             rows.append({"modelo": name, "version": "recalibrado", **rec})
-            qualified[name] = rec["calibrado"]
+            qualified[name] = bool(rec["calibrado"])
         rel.append(pf.deciles(final[name], py, ev).assign(modelo=name))
     dept = {m: sc.by_department(final[m], py, ev, dep) for m in sc.ORDER}
     idx = sc.draws(np.random.default_rng(pf.seed6(3, 0, 1)), len(dept["logistica"]))
diff --git a/src/part4_outputs.py b/src/part4_outputs.py
index 216868c..b4a8472 100644
--- a/src/part4_outputs.py
+++ b/src/part4_outputs.py
@@ -3,6 +3,7 @@
 import json
 import sys
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -30,7 +31,7 @@ def dev_frame(cells_path: str, dataset_csv: str, geo_csv: str, themes_json: str,
     return p4.frame(cells, inputs, keys, drop_unlisted)
 
 
-def coefficients(frame: pd.DataFrame, keys: list[str], workdir: Path) -> tuple[pd.DataFrame, dict]:
+def coefficients(frame: pd.DataFrame, keys: list[str], workdir: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
     """Odds ratios from COEF_SCRIPT on frame (through run_rscript); raises if the fit did not converge."""
     workdir.mkdir(parents=True, exist_ok=True)
     paths = [workdir / n for n in ("tr.csv", "coef.csv", "info.json")]
diff --git a/src/part4_robust.py b/src/part4_robust.py
index 886b72e..622ed96 100644
--- a/src/part4_robust.py
+++ b/src/part4_robust.py
@@ -27,7 +27,9 @@ def predict(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool,
     return p if ab == (0.0, 1.0) else pf.apply_map(p, ab)
 
 
-def b_prediction(i: int, cells_dir: str, data: list[str], name: str, recalibrate: bool, work: Path) -> Path:
+def b_prediction(
+    i: int, cells_dir: str, data: tuple[str, str, str, str], name: str, recalibrate: bool, work: Path
+) -> Path:
     """Imputation i's predictions as work/b/p_{i:02d}.npy; kept if present; written to a part file, then renamed."""
     path = work / "b" / f"p_{i:02d}.npy"
     if not path.exists():
@@ -40,8 +42,9 @@ def b_prediction(i: int, cells_dir: str, data: list[str], name: str, recalibrate
     return path
 
 
-def b_predictions(cells_dir: str, data: list[str], name: str, recalibrate: bool, work: Path,
-                  workers: int) -> list[Path]:
+def b_predictions(
+    cells_dir: str, data: tuple[str, str, str, str], name: str, recalibrate: bool, work: Path, workers: int
+) -> list[Path]:
     """All N_IMP prediction files, in order; workers > 1 runs the missing fits in a thread pool of that size."""
     if workers < 1:
         raise ValueError("workers must be at least 1")
@@ -86,7 +89,7 @@ def main(argv: list[str]) -> int:
     workers = int(argv[10]) if len(argv) == 11 else 1
     win = json.loads(Path(bakeoff_json).read_text(encoding="utf-8"))
     name, recal = win["ganador"], set(win["recalibrados"])
-    data = [dataset_csv, geo_csv, themes_json, test_json]
+    data = (dataset_csv, geo_csv, themes_json, test_json)
     work, out = Path(workdir), Path(out_dir)
     out.mkdir(parents=True, exist_ok=True)
     cells_a = str(Path(cells_dir) / "cells_a.parquet")
```

Reference ran: `.venv/bin/python -m pytest -q` (1236 of 1236), 2026-12-22.

## Known pitfalls
- `from typing import Any` goes exactly where the diff puts it, or the import-order check fails.
- Never add `# type: ignore` and never change a formula, a constant, a query or a docstring.
- In `src/part4_robust.py`, `data` is a tuple with round brackets, not a list; the calls with `*data` do not change.
- In `src/part4_bakeoff.py`, `bool(...)` wraps two values; nothing else in those lines changes.
- Copy every line exactly; keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one file after another; never rewrite a whole file. Run commands from the
  current folder; don't `cd`.
- Never run the full test suite; the judge does. Never create a test or probe file.

## Rules
- Only edit `src/part4_bakeoff.py`, `src/part4_outputs.py`, `src/part4_robust.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_type_clean.py tests/test_part4_bakeoff.py tests/test_part4_outputs.py tests/test_part4_robust.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
