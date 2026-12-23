# Brief B-117: type annotations in the Part 4 fitting modules (exact-code brief, edits to 6 files)

## Goal
Edit the 6 files below exactly as the diff shows. The tests in `tests/test_type_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/part4_data.py`
- `src/part4_final.py`
- `src/part4_folds.py`
- `src/part4_ml.py`
- `src/part4_score.py`
- `src/part4_tables.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the type findings accepted as a baseline on 2026-12-16. The edits add missing type arguments and name a few
returned values with their type. No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/part4_data.py b/src/part4_data.py
index 7a54d12..5e40ffd 100644
--- a/src/part4_data.py
+++ b/src/part4_data.py
@@ -1,5 +1,7 @@
 """Part 4 model frame (design-part4 §2): person-year cells joined to the 12 municipal 2002 inputs."""
 
+from typing import Any
+
 import pandas as pd
 
 from src.predict_base import EARLIER, INPUTS
@@ -10,7 +12,7 @@ EXTENDED = [*CORE, "school"]
 GEO = ["dist_capital_km", "dist_frontera_mx_km"]
 
 
-def municipal_inputs(data: pd.DataFrame, geo: pd.DataFrame, config: dict, dev: pd.Series) -> pd.DataFrame:
+def municipal_inputs(data: pd.DataFrame, geo: pd.DataFrame, config: dict[str, Any], dev: pd.Series) -> pd.DataFrame:
     """Return muni_2002 and the 12 INPUTS for every row of `data`, z-scored with the development rows' mean and SD.
 
     The PC1 themes are fitted once on the development rows (`dev`, a boolean Series on `data`'s index); the shares,
diff --git a/src/part4_final.py b/src/part4_final.py
index b2a40af..d4b2e03 100644
--- a/src/part4_final.py
+++ b/src/part4_final.py
@@ -38,7 +38,8 @@ def fit_full(name: str, tr: pd.DataFrame, te: pd.DataFrame, keys: list[str], wor
     if name == "mlp" and mlp_seed is not None:
         lv = ml.levels(tr, keys)
         x, y, w = ml.rows(ml.onehot(tr, keys, lv), tr["py"].to_numpy(float), tr["ev"].to_numpy(float))
-        return ml.fit_mlp(x, y, w, [mlp_seed])[0].predict_proba(ml.onehot(te, keys, lv))[:, 1]
+        p: np.ndarray = ml.fit_mlp(x, y, w, [mlp_seed])[0].predict_proba(ml.onehot(te, keys, lv))[:, 1]
+        return p
     return pf.fit_predict(name, tr, te, keys, workdir)[0]
 
 
diff --git a/src/part4_folds.py b/src/part4_folds.py
index a75c1d5..22b1dbc 100644
--- a/src/part4_folds.py
+++ b/src/part4_folds.py
@@ -66,7 +66,8 @@ def inner_map(name: str, tr: pd.DataFrame, keys: list[str], child: int, workdir:
 
 def apply_map(p: np.ndarray, ab: tuple[float, float]) -> np.ndarray:
     """Recalibrated probability expit(a + b logit p)."""
-    return expit(ab[0] + ab[1] * logit(np.clip(p, 1e-12, 1 - 1e-12)))
+    mapped: np.ndarray = expit(ab[0] + ab[1] * logit(np.clip(p, 1e-12, 1 - 1e-12)))
+    return mapped
 
 
 def deciles(p: np.ndarray, py: np.ndarray, ev: np.ndarray) -> pd.DataFrame:
diff --git a/src/part4_ml.py b/src/part4_ml.py
index fee52ef..8fa4b98 100644
--- a/src/part4_ml.py
+++ b/src/part4_ml.py
@@ -1,5 +1,7 @@
 """Part 4 gradient boosting and MLP ensemble on weighted cell rows (prereg-part4 §2)."""
 
+from typing import Any
+
 import numpy as np
 import pandas as pd
 from sklearn.ensemble import HistGradientBoostingClassifier
@@ -8,18 +10,18 @@ from sklearn.neural_network import MLPClassifier
 from src.predict_base import INPUTS
 
 
-def levels(frame: pd.DataFrame, keys: list[str]) -> dict[str, list]:
+def levels(frame: pd.DataFrame, keys: list[str]) -> dict[str, list[Any]]:
     """Sorted distinct values of each key in the training frame."""
     return {k: sorted(frame[k].unique().tolist()) for k in keys}
 
 
-def codes(frame: pd.DataFrame, keys: list[str], lv: dict[str, list]) -> np.ndarray:
+def codes(frame: pd.DataFrame, keys: list[str], lv: dict[str, list[Any]]) -> np.ndarray:
     """Columns: each key as its position in `lv` (unseen value -> NaN), then INPUTS; float."""
     cols = [frame[k].map({v: i for i, v in enumerate(lv[k])}).to_numpy(float) for k in keys]
     return np.column_stack([*cols, frame[INPUTS].to_numpy(float)])
 
 
-def onehot(frame: pd.DataFrame, keys: list[str], lv: dict[str, list]) -> np.ndarray:
+def onehot(frame: pd.DataFrame, keys: list[str], lv: dict[str, list[Any]]) -> np.ndarray:
     """Columns: one indicator per level of each key in `lv` order (unseen value -> all 0), then INPUTS; float."""
     cols = [(frame[k].to_numpy()[:, None] == np.array(lv[k], dtype=object)[None, :]).astype(float) for k in keys]
     return np.column_stack([*cols, frame[INPUTS].to_numpy(float)])
diff --git a/src/part4_score.py b/src/part4_score.py
index 184d8a4..1222874 100644
--- a/src/part4_score.py
+++ b/src/part4_score.py
@@ -1,5 +1,7 @@
 """Part 4 scores, calibration and the winner rule (prereg-part4 §3-§4)."""
 
+from typing import Any
+
 import numpy as np
 import pandas as pd
 import statsmodels.api as sm
@@ -16,7 +18,8 @@ MARGIN = 0.01
 def loss_terms(p: np.ndarray, py: np.ndarray, ev: np.ndarray) -> np.ndarray:
     """Per-cell log-loss numerator -[ev log p + (py - ev) log(1 - p)], with p clipped to [CLIP, 1 - CLIP]."""
     q = np.clip(p, CLIP, 1 - CLIP)
-    return -(ev * np.log(q) + (py - ev) * np.log1p(-q))
+    terms: np.ndarray = -(ev * np.log(q) + (py - ev) * np.log1p(-q))
+    return terms
 
 
 def scores(p: np.ndarray, py: np.ndarray, ev: np.ndarray) -> dict[str, float]:
@@ -56,7 +59,9 @@ def compare(inc: pd.DataFrame, ch: pd.DataFrame, idx: np.ndarray) -> dict[str, f
     return {"d": float(d), "ic_inf": float(lo), "ic_sup": float(hi), "gana": bool(lo > 0 and d >= MARGIN * l_inc)}
 
 
-def winner(dept: dict[str, pd.DataFrame], qualified: dict[str, bool], idx: np.ndarray) -> tuple[str, list[dict]]:
+def winner(
+    dept: dict[str, pd.DataFrame], qualified: dict[str, bool], idx: np.ndarray
+) -> tuple[str, list[dict[str, Any]]]:
     """Apply the rule in ORDER among qualified models; return the winner and one row per comparison made."""
     models = [m for m in ORDER if qualified[m]]
     if not models:
diff --git a/src/part4_tables.py b/src/part4_tables.py
index c5a9690..bc46868 100644
--- a/src/part4_tables.py
+++ b/src/part4_tables.py
@@ -16,7 +16,8 @@ CROSSINGS = {1: (["sex", "age_b"], []), 2: (["sex", "age_g"], ["area"]), 3: (["s
 
 def window(cells: pd.DataFrame) -> np.ndarray:
     """Boolean mask of cells in YEARS (inclusive); 2018 is a partial year."""
-    return cells["t"].between(*YEARS).to_numpy()
+    mask: np.ndarray = cells["t"].between(*YEARS).to_numpy()
+    return mask
 
 
 def group_means(cells: pd.DataFrame, preds: np.ndarray, keys: list[str]) -> tuple[pd.DataFrame, np.ndarray]:
@@ -59,7 +60,8 @@ def shown(agg: pd.DataFrame, rows: list[str], cols: list[str]) -> np.ndarray:
                         out.loc[col, label] = np.nan
                     changed = True
     flat = out.stack(cc, future_stack=True).notna()
-    return flat.reindex(pd.MultiIndex.from_frame(a[rows + cc])).to_numpy()
+    shown: np.ndarray = flat.reindex(pd.MultiIndex.from_frame(a[rows + cc])).to_numpy()
+    return shown
 
 
 def table(cells: pd.DataFrame, p: np.ndarray, refits: np.ndarray | None, rows: list[str], cols: list[str],
```

Reference ran: `.venv/bin/python -m pytest -q` (1236 of 1236), 2026-12-22.

## Known pitfalls
- `from typing import Any` goes exactly where the diff puts it, or the import-order check fails.
- Never add `# type: ignore` and never change a formula, a constant, a query or a docstring.
- Copy every line exactly; keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one file after another; never rewrite a whole file. Run commands from the
  current folder; don't `cd`.
- Never run the full test suite; the judge does. Never create a test or probe file.

## Rules
- Only edit `src/part4_data.py`, `src/part4_final.py`, `src/part4_folds.py`, `src/part4_ml.py`, `src/part4_score.py`, `src/part4_tables.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_type_clean.py tests/test_part4_data.py tests/test_part4_final.py tests/test_part4_folds.py tests/test_part4_ml.py tests/test_part4_score.py tests/test_part4_tables.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
