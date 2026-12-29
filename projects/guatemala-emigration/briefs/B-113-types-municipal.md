# Brief B-113: type annotations in the municipal data modules (exact-code brief, edits to 7 files)

## Goal
Edit the 7 files below exactly as the diff shows. The tests in `tests/test_type_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/geo2018.py`
- `src/gap_map.py`
- `src/gmm_types.py`
- `src/residual_checks.py`
- `src/rlog.py`
- `src/summaries.py`
- `src/themes.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the type findings accepted as a baseline on 2026-12-16. The edits add missing type arguments and name a few
returned values with their type. No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/gap_map.py b/src/gap_map.py
index 45ef3c8..814bd71 100644
--- a/src/gap_map.py
+++ b/src/gap_map.py
@@ -3,6 +3,7 @@
 import json
 import sys
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -54,11 +55,11 @@ def gap_table(d: pd.DataFrame) -> pd.DataFrame:
     return t[COLUMNS]
 
 
-def summary(t: pd.DataFrame) -> dict:
+def summary(t: pd.DataFrame) -> dict[str, Any]:
     """Count each flag at 90% and 95%, overall and by conjunto, every key present (zeros included)."""
     keys = ["mas", "menos", "ninguno"]
 
-    def counts(x: pd.DataFrame) -> dict:
+    def counts(x: pd.DataFrame) -> dict[str, Any]:
         return {col: {k: int((x[col] == k).sum()) for k in keys} for col in ("marca", "marca_95")}
 
     return {"municipios": int(len(t)), "total": counts(t),
diff --git a/src/geo2018.py b/src/geo2018.py
index 7466b1f..446eb2e 100644
--- a/src/geo2018.py
+++ b/src/geo2018.py
@@ -38,14 +38,17 @@ def load_border(path: Path) -> np.ndarray:
     return np.vstack(parts)
 
 
-def haversine_km(lon1: np.ndarray, lat1: np.ndarray, lon2: np.ndarray, lat2: np.ndarray) -> np.ndarray:
+def haversine_km(
+    lon1: np.ndarray, lat1: np.ndarray, lon2: np.ndarray | float, lat2: np.ndarray | float
+) -> np.ndarray:
     """Great-circle distance in km between coordinate pairs; broadcasts scalars and arrays."""
     p1 = np.radians(lat1)
     p2 = np.radians(lat2)
     dp = p2 - p1
     dl = np.radians(np.asarray(lon2) - np.asarray(lon1))
     a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
-    return 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))
+    km: np.ndarray = 2 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))
+    return km
 
 
 def border_km(lon: np.ndarray, lat: np.ndarray, segments: np.ndarray) -> np.ndarray:
diff --git a/src/gmm_types.py b/src/gmm_types.py
index 5e40cf2..06ca01f 100644
--- a/src/gmm_types.py
+++ b/src/gmm_types.py
@@ -1,5 +1,7 @@
 """Number of Gaussian-mixture types by the plan's rule: BIC gain, bootstrap stability, minimum size (plan §6)."""
 
+from typing import Any
+
 import numpy as np
 from sklearn.metrics import adjusted_rand_score
 from sklearn.mixture import GaussianMixture
@@ -41,7 +43,7 @@ def stability(x: np.ndarray, k: int, labels: np.ndarray) -> float:
     return float(np.median(aris))
 
 
-def choose_k(bic: dict[int, float], ari: dict[int, float], min_size: dict[int, int], floor: int) -> dict:
+def choose_k(bic: dict[int, float], ari: dict[int, float], min_size: dict[int, int], floor: int) -> dict[str, Any]:
     """Smallest candidate k passing (a) gain < 10% of the 1->2 gain, (b) median ARI >= 0.8, (c) size >= floor."""
     ref = bic[1] - bic[2]
     rows = []
diff --git a/src/residual_checks.py b/src/residual_checks.py
index 13dab76..2958101 100644
--- a/src/residual_checks.py
+++ b/src/residual_checks.py
@@ -4,6 +4,7 @@ import json
 import sys
 from concurrent.futures import ThreadPoolExecutor
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -25,7 +26,7 @@ def re_table(frame: pd.DataFrame, specs: list[tuple[str, list[str]]], r_script:
                      ignore_index=True)
 
 
-def curvature(re: np.ndarray, z: np.ndarray) -> dict:
+def curvature(re: np.ndarray, z: np.ndarray) -> dict[str, Any]:
     """OLS of re on [1, z, z^2]: the linear and square coefficients and the square's p-value."""
     fit = sm.OLS(re, np.column_stack([np.ones(len(z)), z, z**2])).fit()
     return {"b_lineal": float(fit.params[1]), "b_cuadrado": float(fit.params[2]), "p_cuadrado": float(fit.pvalues[2])}
diff --git a/src/rlog.py b/src/rlog.py
index a2f3450..04f3925 100644
--- a/src/rlog.py
+++ b/src/rlog.py
@@ -9,7 +9,7 @@ LOG_VAR = "R_STDERR_LOG"
 RError = subprocess.CalledProcessError
 
 
-def run_rscript(cmd: list[str]) -> subprocess.CompletedProcess:
+def run_rscript(cmd: list[str]) -> subprocess.CompletedProcess[str]:
     """Run cmd with LANGUAGE=en; append stderr to $R_STDERR_LOG if set, else warn with it; raise on failure."""
     r = subprocess.run(cmd, capture_output=True, text=True, env=os.environ | {"LANGUAGE": "en"})
     log = os.environ.get(LOG_VAR)
diff --git a/src/summaries.py b/src/summaries.py
index 917424f..5dbeda0 100644
--- a/src/summaries.py
+++ b/src/summaries.py
@@ -3,6 +3,7 @@
 import json
 import sys
 from pathlib import Path
+from typing import Any
 
 import pandas as pd
 
@@ -10,7 +11,7 @@ TOP = 3
 SHARE = 0.8
 
 
-def length_scale_rule(notes: dict, run: str, top: int, share: float) -> pd.DataFrame:
+def length_scale_rule(notes: dict[str, Any], run: str, top: int, share: float) -> pd.DataFrame:
     """Per input: folds where it ranks in the top `top` by 1 / length scale, and whether that share reaches `share`."""
     counts: dict[str, int] = {}
     for fold in sorted(notes):
diff --git a/src/themes.py b/src/themes.py
index c61a203..bf80b3d 100644
--- a/src/themes.py
+++ b/src/themes.py
@@ -2,17 +2,19 @@
 
 import json
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
 
 
-def load_config(path: Path) -> dict:
+def load_config(path: Path) -> dict[str, Any]:
     """Return the themes mapping from a JSON config file, keeping file order."""
-    return json.loads(Path(path).read_text(encoding="utf-8"))["themes"]
+    themes: dict[str, Any] = json.loads(Path(path).read_text(encoding="utf-8"))["themes"]
+    return themes
 
 
-def theme_shares(data: pd.DataFrame, spec: dict) -> pd.DataFrame:
+def theme_shares(data: pd.DataFrame, spec: dict[str, Any]) -> pd.DataFrame:
     """Compute each share as the row sum of its numerators over its denominator, in spec order."""
     cols: dict[str, pd.Series] = {}
     for name, s in spec["shares"].items():
@@ -24,7 +26,7 @@ def theme_shares(data: pd.DataFrame, spec: dict) -> pd.DataFrame:
     return out
 
 
-def fit_pc1(shares: pd.DataFrame, anchor: str) -> dict:
+def fit_pc1(shares: pd.DataFrame, anchor: str) -> dict[str, Any]:
     """Fit the first principal component on the given rows and orient it so the anchor loads positive."""
     mean = shares.mean()
     sd = shares.std(ddof=0)
@@ -37,16 +39,19 @@ def fit_pc1(shares: pd.DataFrame, anchor: str) -> dict:
             "explained": float(s[0] ** 2 / (s ** 2).sum())}
 
 
-def apply_pc1(shares: pd.DataFrame, fit: dict) -> np.ndarray:
+def apply_pc1(shares: pd.DataFrame, fit: dict[str, Any]) -> np.ndarray:
     """Score each row with the stored mean, SD and loadings, never the new rows' own."""
     z = (shares - fit["mean"]) / fit["sd"]
-    return z[fit["loadings"].index].to_numpy() @ fit["loadings"].to_numpy()
+    scores: np.ndarray = z[fit["loadings"].index].to_numpy() @ fit["loadings"].to_numpy()
+    return scores
 
 
-def build_indices(data: pd.DataFrame, config: dict, fit_rows: pd.Series) -> tuple[pd.DataFrame, dict]:
+def build_indices(
+    data: pd.DataFrame, config: dict[str, Any], fit_rows: pd.Series
+) -> tuple[pd.DataFrame, dict[str, Any]]:
     """Build the index frame: PC1 themes as one anchored column, shares themes as one column per share."""
     out = pd.DataFrame({"muni_2002": data["muni_2002"].to_numpy()}, index=data.index)
-    fits: dict = {}
+    fits: dict[str, Any] = {}
     for theme, spec in config.items():
         sh = theme_shares(data, spec)
         if spec["method"] == "pc1":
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
- Only edit `src/geo2018.py`, `src/gap_map.py`, `src/gmm_types.py`, `src/residual_checks.py`, `src/rlog.py`, `src/summaries.py`, `src/themes.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_type_clean.py tests/test_geo2018.py tests/test_gap_map.py tests/test_gmm_types.py tests/test_residual_checks.py tests/test_rlog.py tests/test_summaries.py tests/test_themes.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
