# Brief B-049a: route the refit runner's R error through src/rlog.py (exact-code brief)

## Goal
The project allows only `src/rlog.py` to use `subprocess` (`tests/test_r_calls.py::test_no_direct_subprocess`).
`src/spatial_refits.py` (B-049) imports it to catch an R failure. Give `src/rlog.py` a name for that error and catch
it by that name. The tests named below must pass.
Do not edit any test.

## Files to read (only these)
- `src/rlog.py` and `src/spatial_refits.py`, only to apply the edits. Do not open any other file. Don't `cd`.
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.**

## Apply exactly this diff; change nothing else
```diff
diff --git a/src/rlog.py b/src/rlog.py
index d5af089..a2f3450 100644
--- a/src/rlog.py
+++ b/src/rlog.py
@@ -6,6 +6,7 @@ import warnings
 from pathlib import Path
 
 LOG_VAR = "R_STDERR_LOG"
+RError = subprocess.CalledProcessError
 
 
 def run_rscript(cmd: list[str]) -> subprocess.CompletedProcess:
diff --git a/src/spatial_refits.py b/src/spatial_refits.py
index 63248f3..2ca77bd 100644
--- a/src/spatial_refits.py
+++ b/src/spatial_refits.py
@@ -2,7 +2,6 @@
 
 import json
 import os
-import subprocess
 import sys
 from concurrent.futures import ThreadPoolExecutor
 from pathlib import Path
@@ -11,6 +10,7 @@ import pandas as pd
 
 from src import part2 as p2
 from src import spatial as sp
+from src.rlog import RError
 from src.themes import load_config
 
 N_MODELS = 10
@@ -33,7 +33,7 @@ def run_job(frame: pd.DataFrame, drop: tuple[int, ...], grafo: str, nb_csv: Path
     out.parent.mkdir(parents=True, exist_ok=True)
     try:
         t = sp.run_r(r_script, "sens", frame[~frame["departamento"].isin(drop)], nb_csv, terms, modelo)
-    except subprocess.CalledProcessError as e:
+    except RError as e:
         part = fail.with_name(f"{k:03d}.part.fail")
         part.write_text(str(e.stderr or e), encoding="utf-8")
         os.replace(part, fail)
```

## How to work
- Small targeted edits with the edit tool, one file at a time; never rewrite a file.
- Run commands from the current folder; don't `cd`.

## Rules
- Only these lines of these two files. Every file ends with a newline. Never run `src/spatial_refits.py` itself.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m ruff check src tests && /opt/anaconda3/bin/python3 -m pytest -q tests/test_r_calls.py::test_no_direct_subprocess tests/test_spatial_refits.py tests/test_src_hygiene.py`
