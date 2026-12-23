# Brief B-114: type annotations in the municipal model modules (exact-code brief, edits to 6 files)

## Goal
Edit the 6 files below exactly as the diff shows. The tests in `tests/test_type_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/dagchecks.py`
- `src/mde.py`
- `src/part2.py`
- `src/spatial.py`
- `src/spatial_refits.py`
- `src/spatial_stability.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the type findings accepted as a baseline on 2026-12-16. The edits add missing type arguments and name a few
returned values with their type. No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/dagchecks.py b/src/dagchecks.py
index d806752..bf7b1e1 100644
--- a/src/dagchecks.py
+++ b/src/dagchecks.py
@@ -3,6 +3,7 @@
 import json
 import sys
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -21,7 +22,8 @@ def residual(y: np.ndarray, z: np.ndarray) -> np.ndarray:
     """Residual of y after least squares on an intercept plus the columns of z (z may have 0 columns)."""
     a = np.column_stack([np.ones(len(y)), z])
     coef, *_ = np.linalg.lstsq(a, y, rcond=None)
-    return y - a @ coef
+    left: np.ndarray = y - a @ coef
+    return left
 
 
 def icc(r: np.ndarray, groups: np.ndarray) -> float:
@@ -53,7 +55,9 @@ def boot_rows(groups: np.ndarray, n_boot: int, seed: int) -> list[np.ndarray]:
             for _ in range(n_boot)]
 
 
-def run_checks(x: pd.DataFrame, nodes: dict, implications: list, boots: list[np.ndarray]) -> pd.DataFrame:
+def run_checks(
+    x: pd.DataFrame, nodes: dict[str, Any], implications: list[Any], boots: list[np.ndarray]
+) -> pd.DataFrame:
     """One row per variable pair of every implication: partial r, effective n, power, bootstrap p and 95% interval."""
     groups = x["departamento"].to_numpy()
     rows = []
diff --git a/src/mde.py b/src/mde.py
index 3c057ec..331b791 100644
--- a/src/mde.py
+++ b/src/mde.py
@@ -4,6 +4,7 @@ import json
 import math
 import sys
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -50,7 +51,7 @@ def mde(t: np.ndarray) -> float:
     return float(np.sort(t)[math.ceil(POWER * len(t)) - 1])
 
 
-def summary(pred: pd.DataFrame, seed: int, n_sim: int) -> dict:
+def summary(pred: pd.DataFrame, seed: int, n_sim: int) -> dict[str, Any]:
     """Return the MDE, power at the observed gain and the SD of simulated estimates per model, with the settings."""
     parts = {m: dept_sums(pred, m) for m in OTHERS}
     res = thresholds({m: p[:2] for m, p in parts.items()}, seed, n_sim)
diff --git a/src/part2.py b/src/part2.py
index 45cb652..51403bf 100644
--- a/src/part2.py
+++ b/src/part2.py
@@ -6,6 +6,7 @@ import sys
 import tempfile
 from concurrent.futures import ThreadPoolExecutor
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -38,7 +39,7 @@ LABEL = {
 }
 
 
-def model_frame(data: pd.DataFrame, geo: pd.DataFrame, config: dict) -> pd.DataFrame:
+def model_frame(data: pd.DataFrame, geo: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
     """Z-scored inputs (development fit), department means of municipal inputs, outcome counts and keys."""
     idx, _ = build_indices(data, config, pd.Series(True, index=data.index))
     x = idx.merge(geo[["muni_2002", "dist_capital_km", "dist_frontera_mx_km"]], on="muni_2002", how="left",
diff --git a/src/spatial.py b/src/spatial.py
index e47488a..9674c08 100644
--- a/src/spatial.py
+++ b/src/spatial.py
@@ -30,7 +30,8 @@ def weights(edges: pd.DataFrame, ids: list[int], cap_km: float) -> np.ndarray:
         w[pos[a], pos[b]] = w[pos[b], pos[a]] = 1.0
     if (w.sum(axis=1) == 0).any():
         raise ValueError("municipality without neighbours")
-    return w / w.sum(axis=1, keepdims=True)
+    weights: np.ndarray = w / w.sum(axis=1, keepdims=True)
+    return weights
 
 
 def moran(z: np.ndarray, w: np.ndarray) -> float:
diff --git a/src/spatial_refits.py b/src/spatial_refits.py
index 2ca77bd..4e86797 100644
--- a/src/spatial_refits.py
+++ b/src/spatial_refits.py
@@ -70,7 +70,7 @@ def main(argv: list[str]) -> int:
         if name in graphs:
             raise ValueError(f"repeated graph name: {name!r}")
         graphs[name] = Path(path)
-    frame = p2.model_frame(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(themes_json))
+    frame = p2.model_frame(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)))
     drops = p2.subsets(sorted(frame["departamento"].unique().tolist()), p2.N_SUB, p2.DROP, p2.SEED)
     os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"], "1"))
     paths = run_all(frame, drops, graphs, p2.model_specs()[:N_MODELS], Path(r_script), Path(work_dir),
diff --git a/src/spatial_stability.py b/src/spatial_stability.py
index aa78c1b..7d148b0 100644
--- a/src/spatial_stability.py
+++ b/src/spatial_stability.py
@@ -3,6 +3,7 @@
 import json
 import sys
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -41,7 +42,7 @@ def stability(full: pd.DataFrame, refits: pd.DataFrame, fails: dict[str, int], p
     m = full[[t in p2.NODES[mm] for mm, t in zip(full["modelo"], full["termino"], strict=True)]]
     m = m[[mm in fails for mm in m["modelo"]]].reset_index(drop=True)
     stable2 = {(r.modelo, r.termino): bool(r.estable) for r in part2.itertuples()}
-    rows: list[dict] = []
+    rows: list[dict[str, Any]] = []
     for r in m.itertuples():
         s = refits.loc[(refits["modelo"] == r.modelo) & (refits["termino"] == r.termino), "estimado"].to_numpy()
         share = float(np.mean(np.sign(s) == np.sign(r.estimado))) if len(s) else float("nan")
@@ -62,7 +63,7 @@ def stability(full: pd.DataFrame, refits: pd.DataFrame, fails: dict[str, int], p
     return out
 
 
-def summary(t: pd.DataFrame) -> dict:
+def summary(t: pd.DataFrame) -> dict[str, Any]:
     """Count for one graph: terms, Part 2 stable, spatially stable, held, changed, not assessable, failed refits."""
     per_model = t.drop_duplicates("modelo")["ajustes_fallidos"]
     return {"terminos": int(len(t)), "estables_parte2": int(t["estable_parte2"].sum()),
@@ -79,7 +80,7 @@ def main(argv: list[str]) -> int:
     modelos = [name for name, _ in p2.model_specs()[:10]]
     part2 = pd.read_csv(part2_csv)
     out_dir.mkdir(parents=True, exist_ok=True)
-    res: dict = {}
+    res: dict[str, Any] = {}
     for arg in argv[3:]:
         grafo, _, full_csv = arg.partition("=")
         refits, fails = load_refits(work, grafo, modelos, p2.N_SUB)
```

Reference ran: `.venv/bin/python -m pytest -q` (1236 of 1236), 2026-12-22.

## Known pitfalls
- `from typing import Any` goes exactly where the diff puts it, or the import-order check fails.
- Never add `# type: ignore` and never change a formula, a constant, a query or a docstring.
- In `src/spatial_refits.py` only the last argument changes: `load_config(Path(themes_json))`.
- Copy every line exactly; keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one file after another; never rewrite a whole file. Run commands from the
  current folder; don't `cd`.
- Never run the full test suite; the judge does. Never create a test or probe file.

## Rules
- Only edit `src/dagchecks.py`, `src/mde.py`, `src/part2.py`, `src/spatial.py`, `src/spatial_refits.py`, `src/spatial_stability.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_type_clean.py tests/test_dagchecks.py tests/test_mde.py tests/test_part2.py tests/test_spatial.py tests/test_spatial_refits.py tests/test_spatial_stability.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
