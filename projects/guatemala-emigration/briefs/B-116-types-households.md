# Brief B-116: type annotations in the household modules (exact-code brief, edits to 6 files)

## Goal
Edit the 6 files below exactly as the diff shows. The tests in `tests/test_type_clean.py` must pass. Do not edit
any test.

## Files to read (only these; everything else you need is in this brief)
- `src/household_assets.py`
- `src/household_types.py`
- `src/household_types_run.py`
- `src/lca.py`
- `src/lookalikes_run.py`
- `src/person_years.py`
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `agent/`, `site/`, `tests/`** or any other file. Never install
  anything.

## Context
M9, clearing the type findings accepted as a baseline on 2026-12-16. The edits add missing type arguments and name a few
returned values with their type. No computation changes: the published numbers must stay exactly as they are.

## The edits (the lines after each `+` replace the lines after each `-`; context lines stay as they are)
```diff
diff --git a/src/household_assets.py b/src/household_assets.py
index 5c6bfdd..3761d34 100644
--- a/src/household_assets.py
+++ b/src/household_assets.py
@@ -78,7 +78,7 @@ def main(argv: list[str]) -> int:
     rb.household_traits(con)
     rb.members_at(con)
     assets(con, raw)
-    n_a, n_h = con.execute("SELECT (SELECT count(*) FROM a), (SELECT count(*) FROM h)").fetchone()
+    n_a, n_h = con.execute("SELECT (SELECT count(*) FROM a), (SELECT count(*) FROM h)").fetchall()[0]
     if n_a != n_h:
         raise ValueError(f"{n_a} asset rows for {n_h} households")
     out = by_type(asset_counts(con), pd.read_csv(patterns_csv), dev)
diff --git a/src/household_types.py b/src/household_types.py
index d42b156..b3e2746 100644
--- a/src/household_types.py
+++ b/src/household_types.py
@@ -1,6 +1,7 @@
 """Household types (design-part3 §3): latent class analysis on the 2008 answer patterns, plan §6's rule for k."""
 
 import itertools
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -9,8 +10,9 @@ from src import gmm_types as gt
 from src import lca
 
 INDICATORS = ["area", "ident", "size_b", "kids_b", "old_b"]
-CODES = {"area": [1, 2], "ident": [1, 2, 3, 4], "size_b": ["1-2", "3-4", "5-6", "7+"], "kids_b": ["0", "1-2", "3+"],
-         "old_b": ["0", "1+"]}
+CODES: dict[str, list[int] | list[str]] = {
+    "area": [1, 2], "ident": [1, 2, 3, 4], "size_b": ["1-2", "3-4", "5-6", "7+"], "kids_b": ["0", "1-2", "3+"],
+    "old_b": ["0", "1+"]}
 LEVELS = [len(CODES[c]) for c in INDICATORS]
 X = np.array(list(itertools.product(*[range(n) for n in LEVELS])))
 MIN_HOUSEHOLDS = 1000
@@ -20,7 +22,8 @@ N_SHARE = 2000
 def pattern_index(df: pd.DataFrame) -> np.ndarray:
     """Row of X for each row of df (its five indicators coded by their position in CODES)."""
     codes = [df[c].map({v: i for i, v in enumerate(CODES[c])}).to_numpy() for c in INDICATORS]
-    return np.ravel_multi_index(codes, LEVELS)
+    index: np.ndarray = np.ravel_multi_index(codes, LEVELS)
+    return index
 
 
 def pattern_counts(df: pd.DataFrame, version: str, depts: set[int], drop_unlisted: bool) -> np.ndarray:
@@ -45,7 +48,7 @@ def stability(counts: np.ndarray, k: int, labels: np.ndarray) -> float:
     return float(np.median(aris))
 
 
-def select(counts: np.ndarray) -> dict:
+def select(counts: np.ndarray) -> dict[str, Any]:
     """Fits for k = 1..9 (seed child k-1 of stream 3, N_INIT starts) and the plan's choice of k (floor 1,000)."""
     fits = {k: lca.fit(X, counts, LEVELS, k, np.random.default_rng(gt.child_seed(3, k - 1, len(gt.KS))), gt.N_INIT)
             for k in gt.KS}
diff --git a/src/household_types_run.py b/src/household_types_run.py
index 662c3e5..2942b3f 100644
--- a/src/household_types_run.py
+++ b/src/household_types_run.py
@@ -3,6 +3,7 @@
 import json
 import sys
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -16,7 +17,7 @@ from src.dataset import DEPT_CODES
 SAMPLES = {"desarrollo": False, "prueba": True}
 
 
-def types_of(fit: dict, counts: np.ndarray, k: int) -> np.ndarray:
+def types_of(fit: dict[str, Any], counts: np.ndarray, k: int) -> np.ndarray:
     """Type 1..k of each of the 192 patterns: modal class of the fit, numbered by ht.numbering."""
     raw = lca.posterior(ht.X, fit["pi"], fit["theta"]).argmax(axis=1)
     num = ht.numbering(raw, counts, k)
diff --git a/src/lca.py b/src/lca.py
index 58bf90c..4e8c332 100644
--- a/src/lca.py
+++ b/src/lca.py
@@ -1,5 +1,7 @@
 """Latent class analysis by EM on answer-pattern counts (design-part3 §3): no LCA package is installed."""
 
+from typing import Any
+
 import numpy as np
 
 FLOOR = 1e-10
@@ -22,7 +24,7 @@ def log_joint(x: np.ndarray, pi: np.ndarray, theta: list[np.ndarray]) -> np.ndar
     return out
 
 
-def em(x: np.ndarray, counts: np.ndarray, pi: np.ndarray, theta: list[np.ndarray]) -> dict:
+def em(x: np.ndarray, counts: np.ndarray, pi: np.ndarray, theta: list[np.ndarray]) -> dict[str, Any]:
     """Run EM from a start until the relative log-likelihood change is below TOL or MAX_ITER; floor at FLOOR."""
     path = []
     for _ in range(MAX_ITER):
@@ -46,13 +48,17 @@ def em(x: np.ndarray, counts: np.ndarray, pi: np.ndarray, theta: list[np.ndarray
     return {"ll": path[-1], "pi": pi, "theta": theta, "path": path}
 
 
-def fit(x: np.ndarray, counts: np.ndarray, levels: list[int], k: int, rng: np.random.Generator, starts: int) -> dict:
+def fit(
+    x: np.ndarray, counts: np.ndarray, levels: list[int], k: int, rng: np.random.Generator, starts: int
+) -> dict[str, Any]:
     """Best of `starts` EM runs (highest final log-likelihood; the first wins a tie), starts drawn in order from rng."""
     best = None
     for _ in range(starts):
         res = em(x, counts, *start(levels, k, rng))
         if best is None or res["ll"] > best["ll"]:
             best = res
+    if best is None:
+        raise ValueError("starts must be at least 1")
     return best
 
 
@@ -60,12 +66,14 @@ def posterior(x: np.ndarray, pi: np.ndarray, theta: list[np.ndarray]) -> np.ndar
     """P x k class probabilities of each pattern."""
     lj = log_joint(x, pi, theta)
     p = np.exp(lj - lj.max(axis=1, keepdims=True))
-    return p / p.sum(axis=1, keepdims=True)
+    probs: np.ndarray = p / p.sum(axis=1, keepdims=True)
+    return probs
 
 
 def bic(ll: float, k: int, levels: list[int], n: float) -> float:
     """-2 ll + p ln n, p = (k - 1) + k * sum(L_j - 1); n is the number of households."""
-    return -2 * ll + ((k - 1) + k * sum(n_l - 1 for n_l in levels)) * np.log(n)
+    value: float = -2 * ll + ((k - 1) + k * sum(n_l - 1 for n_l in levels)) * np.log(n)
+    return value
 
 
 def weighted_ari(a: np.ndarray, b: np.ndarray, w: np.ndarray) -> float:
diff --git a/src/lookalikes_run.py b/src/lookalikes_run.py
index 68bf842..3047c76 100644
--- a/src/lookalikes_run.py
+++ b/src/lookalikes_run.py
@@ -3,6 +3,7 @@
 import json
 import sys
 from pathlib import Path
+from typing import Any
 
 import numpy as np
 import pandas as pd
@@ -15,7 +16,7 @@ from src.dataset import DEPT_CODES
 from src.themes import build_indices, load_config
 
 
-def type_posterior(fit: dict, counts: np.ndarray, k: int) -> np.ndarray:
+def type_posterior(fit: dict[str, Any], counts: np.ndarray, k: int) -> np.ndarray:
     """Return the 192 x k posterior with column t-1 for type t (raw classes renumbered by ht.numbering)."""
     post = lca.posterior(ht.X, fit["pi"], fit["theta"])
     num = ht.numbering(post.argmax(axis=1), counts, k)
diff --git a/src/person_years.py b/src/person_years.py
index 09e6ca8..be0fe69 100644
--- a/src/person_years.py
+++ b/src/person_years.py
@@ -3,6 +3,7 @@
 import json
 import sys
 from pathlib import Path
+from typing import Any
 
 import duckdb
 import numpy as np
@@ -20,7 +21,7 @@ def seed4(stream: int, index: int, count: int) -> int:
     return int(np.random.SeedSequence(SEED).spawn(3)[stream].spawn(count)[index].generate_state(1)[0])
 
 
-def cells(con: duckdb.DuckDBPyConnection) -> dict:
+def cells(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
     """Create table c: person-years and events by CELL from p, m, ht and hy; return its totals.
 
     Stayers (every p row): one row per year t with age PCP7 - (2018 - t) in 10-59, event 0. Listed emigrants with year
@@ -40,11 +41,11 @@ def cells(con: duckdb.DuckDBPyConnection) -> dict:
         ht.school, ht.unlisted, count(*)::BIGINT py, sum(py.ev)::BIGINT ev
     FROM py JOIN ht USING (mun, viv, hog) JOIN hy USING (mun, viv, hog, t) GROUP BY ALL
     ORDER BY ALL""")
-    py, ev, n = con.execute("SELECT sum(py), sum(ev), count(*) FROM c").fetchone()
+    py, ev, n = con.execute("SELECT sum(py), sum(ev), count(*) FROM c").fetchall()[0]
     return {"persona_anios": int(py), "eventos": int(ev), "celdas": int(n)}
 
 
-def impute(con: duckdb.DuckDBPyConnection, rng: np.random.Generator) -> dict:
+def impute(con: duckdb.DuckDBPyConnection, rng: np.random.Generator) -> dict[str, Any]:
     """Replace table m by m0 with a drawn year for every year-9999 emigrant; return how many fell in 2008-2018.
 
     The year is drawn from the emigrant's 2002 municipality's declared years (2002-2018, as counts); a municipality
```

Reference ran: `.venv/bin/python -m pytest -q` (1236 of 1236), 2026-12-22.

## Known pitfalls
- `from typing import Any` goes exactly where the diff puts it, or the import-order check fails.
- Never add `# type: ignore` and never change a formula, a constant, a query or a docstring.
- In `src/lca.py`, `fit` now raises `ValueError("starts must be at least 1")` instead of returning `None`; the check
  comes after the loop, at the function's level, not inside it.
- `fetchone()` becomes `fetchall()[0]` in two files: the query always returns exactly one row.
- Copy every line exactly; keep each file's final newline.

## How to work
- Small, targeted edits with the edit tool, one file after another; never rewrite a whole file. Run commands from the
  current folder; don't `cd`.
- Never run the full test suite; the judge does. Never create a test or probe file.

## Rules
- Only edit `src/household_assets.py`, `src/household_types.py`, `src/household_types_run.py`, `src/lca.py`, `src/lookalikes_run.py`, `src/person_years.py`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_type_clean.py tests/test_household_assets.py tests/test_household_types.py tests/test_household_types_run.py tests/test_lca.py tests/test_lookalikes_run.py tests/test_person_years.py && .venv/bin/python scripts/quality_ratchet.py && .venv/bin/python -m ruff check src --select E,F,W,I,B,UP,D --ignore D203,D213,D100,D104`
