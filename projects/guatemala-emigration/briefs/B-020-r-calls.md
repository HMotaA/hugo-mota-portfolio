# Brief B-020: every R call goes through src/rlog.py (exact-code brief: apply the diff)

## Goal
Apply the diff below to `src/part2.py`, `src/predict_glmm.py` and `src/spatial.py`, exactly. The tests in
`tests/test_r_calls.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_r_calls.py`
- The three files the diff changes, only around the lines it shows.
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/` or `reports/`.**

## Context
Three modules call R directly with `subprocess.run(..., capture_output=True)` and throw R's messages away.
`src/rlog.py` (already written: `run_rscript(cmd)` runs the same command, keeps stderr and raises on failure) replaces
those three calls. Each file changes in two places: the import, and the one call.

## The change (copy exactly)
```diff
--- a/src/part2.py
+++ b/src/part2.py
@@ -2,7 +2,6 @@
 
 import itertools
 import json
-import subprocess
 import sys
 import tempfile
 from concurrent.futures import ThreadPoolExecutor
@@ -11,6 +10,7 @@
 import numpy as np
 import pandas as pd
 
+from src.rlog import run_rscript
 from src.themes import build_indices, load_config
 
 SEED = 20261208
@@ -74,8 +74,7 @@
         t = Path(tmp)
         frame.to_csv(t / "d.csv", index=False)
         (t / "s.tsv").write_text("".join(f"{n}\t{','.join(v)}\n" for n, v in specs), encoding="utf-8")
-        subprocess.run(["Rscript", str(r_script), str(t / "d.csv"), str(t / "s.tsv"), str(t / "o.csv"), engine],
-                       check=True, capture_output=True)
+        run_rscript(["Rscript", str(r_script), str(t / "d.csv"), str(t / "s.tsv"), str(t / "o.csv"), engine])
         return pd.read_csv(t / "o.csv")
 
 
--- a/src/predict_glmm.py
+++ b/src/predict_glmm.py
@@ -1,6 +1,5 @@
 """Prediction model (c): the primary multilevel model with its spatial term, fitted in R (amendment 3 item 6)."""
 
-import subprocess
 import tempfile
 from pathlib import Path
 
@@ -8,6 +7,7 @@
 import pandas as pd
 
 from src.predict_base import INPUTS, interval, standardise
+from src.rlog import run_rscript
 
 
 def model_c(tr: pd.DataFrame, te: pd.DataFrame, r_script: Path, neighbours: Path) -> pd.DataFrame:
@@ -19,7 +19,7 @@
         t = Path(tmp)
         a.to_csv(t / "tr.csv", index=False)
         b.to_csv(t / "te.csv", index=False)
-        subprocess.run(["Rscript", str(r_script), str(t / "tr.csv"), str(t / "te.csv"), str(neighbours),
-                        str(t / "o.csv"), ",".join(INPUTS)], check=True, capture_output=True)
+        run_rscript(["Rscript", str(r_script), str(t / "tr.csv"), str(t / "te.csv"), str(neighbours),
+                     str(t / "o.csv"), ",".join(INPUTS)])
         o = pd.read_csv(t / "o.csv")
     return interval(o["eta"].to_numpy(), np.sqrt(o["var"].to_numpy()))
--- a/src/spatial.py
+++ b/src/spatial.py
@@ -2,7 +2,6 @@
 
 import json
 import os
-import subprocess
 import sys
 import tempfile
 from concurrent.futures import ThreadPoolExecutor
@@ -13,6 +12,7 @@
 
 from src.part2 import model_frame, model_specs
 from src.predict_base import INPUTS
+from src.rlog import run_rscript
 from src.themes import load_config
 
 SEED = 20261208
@@ -54,7 +54,7 @@
         t = Path(tmp)
         frame.to_csv(t / "d.csv", index=False)
         cmd = ["Rscript", str(r_script), mode, str(t / "d.csv"), str(neighbours), str(t / "o.csv"), ",".join(terms)]
-        subprocess.run(cmd + ([name] if name else []), check=True, capture_output=True)
+        run_rscript(cmd + ([name] if name else []))
         return pd.read_csv(t / "o.csv")
 
 
```

## How to work
- Make each change with the edit tool, as a small targeted edit: 2 edits per file, 6 in all. Never rewrite a whole
  file.
- Run commands from the current folder; don't `cd`.
- The test file takes about 2 to 3 minutes: it fits three real R models.

## Rules
- Only edit `src/part2.py`, `src/predict_glmm.py` and `src/spatial.py`. No other file.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_r_calls.py tests/test_spatial.py tests/test_part2.py tests/test_predict_glmm.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
