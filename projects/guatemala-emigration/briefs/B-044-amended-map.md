# Brief B-044: the amended final map and parallel refits (exact-code brief)

## Goal
Change `src/part4_final.py` exactly as the diff below shows. The tests in `tests/test_part4_final.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `src/part4_final.py`, `tests/test_part4_final.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`** or any other file in `src/`.
- **Never open, print or run anything on `sealed/` or the raw census files**; the judge runs the module.

## Context
Amendment 1 of the Part 4 pre-registration: the final recalibration map is now one binomial fit on the pooled
held-out predictions of the 18 bake-off folds (`pooled_map`), instead of an inner fit on 3 departments.
`final_map` keeps its signature for its callers. The 200 refits get a thread pool (`workers`, default 1 = the old
serial loop), each refit with its own temp folder, written to a part file and then renamed.

## The change (apply with small targeted edits using the edit tool; do not rewrite the whole file)
```diff
--- a/src/part4_final.py
+++ b/src/part4_final.py
@@ -1,14 +1,19 @@
-"""Part 4 final fit and department-cluster refits (prereg-part4 §4-§5, §8)."""
+"""Part 4 final fit and department-cluster refits (prereg-part4 §4-§5, §8; amendment 1, §10)."""
 
+import os
+from concurrent.futures import ThreadPoolExecutor
 from pathlib import Path
 
 import numpy as np
 import pandas as pd
+import statsmodels.api as sm
+from scipy.special import logit
 
 from src import part4_folds as pf
 from src import part4_ml as ml
 
 N_REFITS = 200
+FOLDS_DIR = Path("sealed/part4/bakeoff")
 
 
 def draw(b: int, n_dep: int) -> np.ndarray:
@@ -36,28 +41,53 @@
     return pf.fit_predict(name, tr, te, keys, workdir)[0]
 
 
+def pooled_map(name: str, folds_dir: Path) -> tuple[float, float]:
+    """Amendment 1: (a, b) of logit E[ev/py] = a + b logit p over every fold_*.parquet's held-out column `name`."""
+    files = sorted(Path(folds_dir).glob("fold_*.parquet"))
+    if not files:
+        raise FileNotFoundError(f"no fold_*.parquet in {folds_dir}")
+    d = pd.concat([pd.read_parquet(f, columns=["ev", "py", name]) for f in files], ignore_index=True)
+    lp = logit(np.clip(d[name].to_numpy(float), 1e-12, 1 - 1e-12))
+    res = sm.GLM(np.column_stack([d["ev"], d["py"] - d["ev"]]), sm.add_constant(lp),
+                 family=sm.families.Binomial()).fit()
+    return float(res.params[0]), float(res.params[1])
+
+
 def final_map(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool,
               workdir: Path) -> tuple[float, float]:
-    """Recalibration map for the final fit: (0.0, 1.0) unless recalibrate, else inner_map with child 18."""
-    return pf.inner_map(name, frame, keys, 18, workdir) if recalibrate else (0.0, 1.0)
+    """Return (0.0, 1.0) unless recalibrate, else pooled_map(name, FOLDS_DIR); frame, keys, workdir are unused."""
+    return pooled_map(name, FOLDS_DIR) if recalibrate else (0.0, 1.0)
 
 
-def refits(name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str], ab: tuple[float, float],
-           workdir: Path, count: int = N_REFITS) -> np.ndarray:
-    """Columns b < count: fit on resample(frame, draw(b, departments)), predict target, apply ab (unless identity).
+def refit(b: int, name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str],
+          ab: tuple[float, float], workdir: Path) -> Path:
+    """Refit b as float32 workdir/refit_{b:03d}.npy (kept if present); temp files in workdir/tmp/{b:03d}.
 
-    Each column is saved as float32 `refit_{b:03d}.npy` in workdir and read back if present (resume). The MLP
-    refit is one network with seed seed6(5, b, N_REFITS); other models get no seed.
+    Fit on resample(frame, draw(b, departments)), predict target, apply ab unless identity; the MLP is one network
+    with seed seed6(5, b, N_REFITS), other models get no seed. Written to a part file, then renamed.
     """
-    n = frame["dep"].nunique()
-    cols = []
-    for b in range(count):
-        path = workdir / f"refit_{b:03d}.npy"
-        if not path.exists():
-            seed = pf.seed6(5, b, N_REFITS) if name == "mlp" else None
-            p = fit_full(name, resample(frame, draw(b, n)), target, keys, workdir / "tmp", seed)
-            p = p if ab == (0.0, 1.0) else pf.apply_map(p, ab)
-            workdir.mkdir(parents=True, exist_ok=True)
-            np.save(path, p.astype(np.float32))
-        cols.append(np.load(path))
-    return np.column_stack(cols)
+    path = workdir / f"refit_{b:03d}.npy"
+    if not path.exists():
+        seed = pf.seed6(5, b, N_REFITS) if name == "mlp" else None
+        p = fit_full(name, resample(frame, draw(b, frame["dep"].nunique())), target, keys,
+                     workdir / "tmp" / f"{b:03d}", seed)
+        p = p if ab == (0.0, 1.0) else pf.apply_map(p, ab)
+        workdir.mkdir(parents=True, exist_ok=True)
+        part = workdir / f"refit_{b:03d}.part.npy"
+        np.save(part, p.astype(np.float32))
+        os.replace(part, path)
+    return path
+
+
+def refits(name: str, frame: pd.DataFrame, target: pd.DataFrame, keys: list[str], ab: tuple[float, float],
+           workdir: Path, count: int = N_REFITS, workers: int = 1) -> np.ndarray:
+    """Columns b < count from refit(b, ...), in order; workers > 1 runs the missing refits in a thread pool."""
+    if workers < 1:
+        raise ValueError("workers must be at least 1")
+    if workers == 1:
+        paths = [refit(b, name, frame, target, keys, ab, workdir) for b in range(count)]
+    else:
+        with ThreadPoolExecutor(max_workers=workers) as pool:
+            jobs = [pool.submit(refit, b, name, frame, target, keys, ab, workdir) for b in range(count)]
+            paths = [j.result() for j in jobs]
+    return np.column_stack([np.load(p) for p in paths])
```

## How to work
- Make the edits with the edit tool, one hunk at a time; then run the checks. Fix only what a check reports.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only edit `src/part4_final.py`. No other file. The file ends with exactly one newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_final.py tests/test_src_hygiene.py tests/test_r_calls.py::test_no_direct_subprocess`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
