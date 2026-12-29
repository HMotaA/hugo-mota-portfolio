# Brief B-115: type annotations in the prediction modules (exact-code brief, edits to 7 files)

## Goal
Edit the 7 files below exactly as the diff shows. The tests in `tests/test_type_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/compare.py`
- `src/gmm_full_check.py`
- `src/predict_base.py`
- `src/predict_ml.py`
- `src/predict_ml_posthoc.py`
- `src/seed_check.py`
- `src/step9.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the type findings accepted as a baseline on 2026-12-16. The edits add missing type arguments and name a few
returned values with their type. No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/compare.py b/src/compare.py
index 1d97505..ebcba05 100644
--- a/src/compare.py
+++ b/src/compare.py
@@ -5,6 +5,7 @@ import os
 import sys
 from concurrent.futures import ProcessPoolExecutor
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -22,7 +23,7 @@ WORKERS = 9
 THREAD_VARS = ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"]
 
 
-def run_fold(args: tuple) -> tuple[pd.DataFrame, dict]:
+def run_fold(args: tuple[Any, ...]) -> tuple[pd.DataFrame, dict[str, Any]]:
     """All models for one held-out department; returns long predictions and tuning notes."""
     data_csv, geo_csv, themes_json, r_script, neighbours, dept, seed = args
     data = pd.read_csv(data_csv)
diff --git a/src/gmm_full_check.py b/src/gmm_full_check.py
index a3db782..d6163c1 100644
--- a/src/gmm_full_check.py
+++ b/src/gmm_full_check.py
@@ -3,6 +3,7 @@
 import json
 import sys
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -43,7 +44,7 @@ def match(diag: np.ndarray, full: np.ndarray) -> dict[int, int]:
     return out
 
 
-def verdict(diag_types: np.ndarray, full_labels: np.ndarray, frame: pd.DataFrame) -> dict:
+def verdict(diag_types: np.ndarray, full_labels: np.ndarray, frame: pd.DataFrame) -> dict[str, Any]:
     """ARI, shares per full type (types_muni.shares), the type matching diagonal type 2 and the held/changed reading."""
     ari = float(adjusted_rand_score(diag_types, full_labels))
     m = match(diag_types, full_labels)
diff --git a/src/predict_base.py b/src/predict_base.py
index b81b8bb..ce4132f 100644
--- a/src/predict_base.py
+++ b/src/predict_base.py
@@ -1,5 +1,7 @@
 """Prediction comparison, shared parts and baselines (a), (b) (plan §5 steps 5-6, prereg amendments 2-3)."""
 
+from typing import Any
+
 import numpy as np
 import pandas as pd
 import statsmodels.api as sm
@@ -16,10 +18,13 @@ INPUTS = ["Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__u
 
 def emp_logit(k: np.ndarray, n: np.ndarray) -> np.ndarray:
     """Empirical logit log((k + 0.5) / (n - k + 0.5))."""
-    return np.log((k + 0.5) / (n - k + 0.5))
+    logits: np.ndarray = np.log((k + 0.5) / (n - k + 0.5))
+    return logits
 
 
-def fold_frames(data: pd.DataFrame, geo: pd.DataFrame, config: dict, dept: int) -> tuple[pd.DataFrame, pd.DataFrame]:
+def fold_frames(
+    data: pd.DataFrame, geo: pd.DataFrame, config: dict[str, Any], dept: int
+) -> tuple[pd.DataFrame, pd.DataFrame]:
     """Training and held-out frames for one department: indices fitted on training rows, raw inputs, counts."""
     train = data["departamento"] != dept
     idx, _ = build_indices(data, config, train)
diff --git a/src/predict_ml.py b/src/predict_ml.py
index 983e4e3..9bbf81e 100644
--- a/src/predict_ml.py
+++ b/src/predict_ml.py
@@ -1,5 +1,7 @@
 """Prediction models (d) boosting and (e) Gaussian process (plan §5 step 5, amendments 2-3)."""
 
+from typing import Any
+
 import numpy as np
 import pandas as pd
 import statsmodels.api as sm
@@ -26,7 +28,7 @@ def _gbm(depth: int, trees: int) -> GradientBoostingClassifier:
                                       random_state=0)
 
 
-def model_d(tr: pd.DataFrame, te: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
+def model_d(tr: pd.DataFrame, te: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
     """Predict (d): boosting tuned by inner leave-one-department-out (amendment 3 item 7)."""
     x, xt = tr[INPUTS].to_numpy(), te[INPUTS].to_numpy()
     k, n, dep = tr["y"].to_numpy(), tr["n"].to_numpy(), tr["departamento"].to_numpy()
@@ -58,7 +60,7 @@ def model_d(tr: pd.DataFrame, te: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
     return interval(logit(q), sd), {"depth": depth, "trees": trees}
 
 
-def model_e(tr: pd.DataFrame, te: pd.DataFrame, seed: int, linear_earlier: bool) -> tuple[pd.DataFrame, dict]:
+def model_e(tr: pd.DataFrame, te: pd.DataFrame, seed: int, linear_earlier: bool) -> tuple[pd.DataFrame, dict[str, Any]]:
     """Predict (e): GP on the empirical logit with known binomial noise; optional linear mean on earlier rate."""
     cols = [c for c in INPUTS if not (linear_earlier and c == EARLIER)]
     xtr, xte = standardise(tr, te, cols)
diff --git a/src/predict_ml_posthoc.py b/src/predict_ml_posthoc.py
index 5dd7bb0..3ec2501 100644
--- a/src/predict_ml_posthoc.py
+++ b/src/predict_ml_posthoc.py
@@ -5,6 +5,7 @@ import os
 import sys
 from concurrent.futures import ProcessPoolExecutor
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -40,7 +41,7 @@ def inner_paths(tr: pd.DataFrame) -> tuple[dict[int, np.ndarray], dict[int, np.n
     return {d: err[d] / len(tr) for d in DEPTHS}, eta
 
 
-def model_d_mae(tr: pd.DataFrame, te: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
+def model_d_mae(tr: pd.DataFrame, te: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
     """Predict (d) with depth and tree count at the lowest inner MAE over the grid; ties to fewer trees, depth 2."""
     mae, eta = inner_paths(tr)
     counts = np.arange(STEP, MAX_TREES + 1, STEP)
@@ -54,7 +55,7 @@ def model_d_mae(tr: pd.DataFrame, te: pd.DataFrame) -> tuple[pd.DataFrame, dict]
     return pb.interval(logit(q), sd), notes
 
 
-def run_fold(args: tuple) -> tuple[pd.DataFrame, dict]:
+def run_fold(args: tuple[Any, ...]) -> tuple[pd.DataFrame, dict[str, Any]]:
     """Run the post-hoc (d) for one held-out department; long rows labelled d_mae and the tuning notes."""
     data_csv, geo_csv, themes_json, dept = args
     tr, te = pb.fold_frames(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)), dept)
diff --git a/src/seed_check.py b/src/seed_check.py
index 30bad5d..e54728d 100644
--- a/src/seed_check.py
+++ b/src/seed_check.py
@@ -5,6 +5,7 @@ import os
 import sys
 from concurrent.futures import ProcessPoolExecutor
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -39,7 +40,7 @@ def ari_seed(stream: int, b: int) -> int:
     return int(ss.spawn(gt.N_BOOT)[b].generate_state(1)[0])
 
 
-def gp_fold(args: tuple) -> pd.DataFrame:
+def gp_fold(args: tuple[Any, ...]) -> pd.DataFrame:
     """Both GP versions for one held-out department and replicate; long predictions."""
     data_csv, geo_csv, themes_json, dept, rep, seed = args
     tr, te = pb.fold_frames(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)), dept)
@@ -51,7 +52,7 @@ def gp_fold(args: tuple) -> pd.DataFrame:
     return pd.concat(rows, ignore_index=True)
 
 
-def score(p: pd.DataFrame) -> dict:
+def score(p: pd.DataFrame) -> dict[str, Any]:
     """MAE in points (municipality- and household-weighted), calibration slope, 90% coverage, as src/compare.py."""
     obs = p["y"] / p["n"]
     err = (100 * (p["pred"] - obs)).abs()
diff --git a/src/step9.py b/src/step9.py
index 1342c87..0aace79 100644
--- a/src/step9.py
+++ b/src/step9.py
@@ -4,6 +4,7 @@ import json
 import os
 import sys
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -38,7 +39,7 @@ def combine(dev: pd.DataFrame, test: pd.DataFrame, test_codes: set[int]) -> pd.D
     return out.sort_values("muni_2002").reset_index(drop=True)
 
 
-def test_frames(data: pd.DataFrame, geo: pd.DataFrame, config: dict,
+def test_frames(data: pd.DataFrame, geo: pd.DataFrame, config: dict[str, Any],
                 test_codes: set[int]) -> tuple[pd.DataFrame, pd.DataFrame]:
     """Development (training) and test (held-out) frames: one fold with all test departments relabelled HELD."""
     pooled = data.assign(departamento=data["departamento"].where(~data["departamento"].isin(test_codes), HELD))
@@ -48,7 +49,7 @@ def test_frames(data: pd.DataFrame, geo: pd.DataFrame, config: dict,
 
 
 def run_test(tr: pd.DataFrame, te: pd.DataFrame, r_script: Path, neighbours: Path,
-             seed: int) -> tuple[pd.DataFrame, dict]:
+             seed: int) -> tuple[pd.DataFrame, dict[str, Any]]:
     """All six models fitted once on the training rows; long predictions for the held-out rows, and tuning notes."""
     out, notes = {}, {}
     out["a"] = pb.model_a(tr, te)
@@ -70,7 +71,7 @@ def vs_b(pred: pd.DataFrame) -> pd.DataFrame:
     return pd.DataFrame({"modelo": others, "mejora_vs_b": [float((wide["b"] - wide[m]).mean()) for m in others]})
 
 
-def sanity(sc: pd.DataFrame, gains: pd.DataFrame, dev_err: pd.DataFrame, threshold: float) -> dict:
+def sanity(sc: pd.DataFrame, gains: pd.DataFrame, dev_err: pd.DataFrame, threshold: float) -> dict[str, Any]:
     """Per model, test MAE against its worst development department; 'questioned' if any gain reaches threshold."""
     mae = sc.set_index("modelo")["mae_municipio"]
     worst = dev_err[MODELS].max()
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
- Only edit `src/compare.py`, `src/gmm_full_check.py`, `src/predict_base.py`, `src/predict_ml.py`, `src/predict_ml_posthoc.py`, `src/seed_check.py`, `src/step9.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_type_clean.py tests/test_compare.py tests/test_gmm_full_check.py tests/test_predict_base.py tests/test_predict_ml.py tests/test_predict_ml_posthoc.py tests/test_seed_check.py tests/test_step9.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
