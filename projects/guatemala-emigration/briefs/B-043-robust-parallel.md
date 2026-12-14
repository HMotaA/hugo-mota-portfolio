# Brief B-043: run (b)'s 20 imputation fits in parallel (exact-code brief)

## Goal
Change `src/part4_robust.py` exactly as the diff below shows. The tests in `tests/test_part4_robust.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `src/part4_robust.py`, `tests/test_part4_robust.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`** or any other file in `src/`.
- **Never open, print or run anything on the raw census files or `sealed/`**; the judge runs the module.

## Context
Run (b) fits the model on 20 imputed cell files, one after another. Each fit runs R in its own folder, so the fits
are independent. This change runs them in a thread pool of `workers` threads (an optional 11th CLI argument,
default 1 = the old serial loop). Each result is written to `p_ii.part.npy` and then renamed, so a stopped run
never leaves a half-written file. The output must not depend on the number of workers.

## The change (apply with small targeted edits using the edit tool; do not rewrite the whole file)
```diff
--- a/src/part4_robust.py
+++ b/src/part4_robust.py
@@ -1,7 +1,9 @@
 """Part 4 robustness runs (prereg-part4 §5): extended model, bounding run (b) and the sensitivity run."""
 
 import json
+import os
 import sys
+from concurrent.futures import ThreadPoolExecutor
 from pathlib import Path
 
 import numpy as np
@@ -23,6 +25,31 @@
     return p if ab == (0.0, 1.0) else pf.apply_map(p, ab)
 
 
+def b_prediction(i: int, cells_dir: str, data: list[str], name: str, recalibrate: bool, work: Path) -> Path:
+    """Imputation i's predictions as work/b/p_{i:02d}.npy; kept if present; written to a part file, then renamed."""
+    path = work / "b" / f"p_{i:02d}.npy"
+    if not path.exists():
+        frame = po.dev_frame(str(Path(cells_dir) / f"cells_b_{i:02d}.parquet"), *data, p4.CORE, False)
+        p = predict(name, frame, p4.CORE, recalibrate, work / "b" / f"imp_{i:02d}")
+        path.parent.mkdir(parents=True, exist_ok=True)
+        part = path.with_name(f"p_{i:02d}.part.npy")
+        np.save(part, p)
+        os.replace(part, path)
+    return path
+
+
+def b_predictions(cells_dir: str, data: list[str], name: str, recalibrate: bool, work: Path,
+                  workers: int) -> list[Path]:
+    """All N_IMP prediction files, in order; workers > 1 runs the missing fits in a thread pool of that size."""
+    if workers < 1:
+        raise ValueError("workers must be at least 1")
+    if workers == 1:
+        return [b_prediction(i, cells_dir, data, name, recalibrate, work) for i in range(N_IMP)]
+    with ThreadPoolExecutor(max_workers=workers) as pool:
+        jobs = [pool.submit(b_prediction, i, cells_dir, data, name, recalibrate, work) for i in range(N_IMP)]
+        return [j.result() for j in jobs]
+
+
 def masked(t: pd.DataFrame, base: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
     """Apply run (a)'s `mostrado` to t (keys matched as text; groups absent from base hidden); blank hidden numbers."""
     b = base[keys].astype(str).assign(mostrado=base["mostrado"].astype(bool))
@@ -41,16 +68,20 @@
 
 
 def main(argv: list[str]) -> int:
-    """CLI: mode cells_dir dataset_dev geo themes test_json bakeoff_json a_dir workdir out_dir; aggregates only.
+    """CLI: mode cells_dir dataset_dev geo themes test_json bakeoff_json a_dir workdir out_dir [workers].
 
-    mode is extendido, b or sensibilidad; files are written to out_dir.
+    mode is extendido, b or sensibilidad; aggregates only, written to out_dir. workers (default 1) is the number of
+    run (b) fits run at once; the output does not depend on it.
 
     extendido: logistica and the winner with EXTENDED keys, crossings 1, 2, 9 -> extendido_{model}_cruce_{n}.csv.
     b: the winner on each cells_b_{i:02d}.parquet (predictions kept as workdir/b/p_{i:02d}.npy, resumable),
     crossings 1-8, combined over imputations, run (a)'s mask from a_dir/cruce_{n}.csv -> b_cruce_{n}.csv.
     sensibilidad: the winner without unlisted households, crossings 1, 2 -> sensibilidad_cruce_{n}.csv.
     """
-    mode, cells_dir, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, a_dir, workdir, out_dir = argv
+    if len(argv) not in (10, 11):
+        raise ValueError("expected 10 or 11 arguments")
+    mode, cells_dir, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, a_dir, workdir, out_dir = argv[:10]
+    workers = int(argv[10]) if len(argv) == 11 else 1
     win = json.loads(Path(bakeoff_json).read_text(encoding="utf-8"))
     name, recal = win["ganador"], set(win["recalibrados"])
     data = [dataset_csv, geo_csv, themes_json, test_json]
@@ -64,13 +95,10 @@
             for n, t in po.crossings(frame, p, None, [1, 2, 9]).items():
                 t.to_csv(out / f"extendido_{m}_cruce_{n}.csv", index=False)
     elif mode == "b":
+        paths = b_predictions(cells_dir, data, name, name in recal, work, workers)
         per: dict[int, list[pd.DataFrame]] = {n: [] for n in range(1, 9)}
-        for i in range(N_IMP):
+        for i, path in enumerate(paths):
             frame = po.dev_frame(str(Path(cells_dir) / f"cells_b_{i:02d}.parquet"), *data, p4.CORE, False)
-            path = work / "b" / f"p_{i:02d}.npy"
-            if not path.exists():
-                path.parent.mkdir(parents=True, exist_ok=True)
-                np.save(path, predict(name, frame, p4.CORE, name in recal, work / "b" / f"imp_{i:02d}"))
             for n, t in po.crossings(frame, np.load(path), None, list(range(1, 9))).items():
                 per[n].append(t)
         for n, ts in per.items():
```

## How to work
- Make the edits with the edit tool, one hunk at a time; then run the checks. Fix only what a check reports.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only edit `src/part4_robust.py`. No other file. The file ends with exactly one newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_robust.py tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
