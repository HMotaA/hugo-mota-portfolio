# Brief B-035: send Part 4's R calls through run_rscript (exact-edit brief)

## Goal
Edit `src/part4_folds.py` with the three edits below. The tests in `tests/test_part4_folds.py` and the test
`tests/test_r_calls.py::test_no_direct_subprocess` must pass. Do not edit any test.

## Files to read (only these)
- `src/part4_folds.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`, or other files in `src/`.**
  `src/rlog.py` already has `run_rscript(cmd: list[str])`: it runs the command, keeps R's warnings in a log and
  raises on failure.

## Context
Project rule: every R call in `src/` goes through `src.rlog.run_rscript`, so no R fit warning is lost. B-033 called
`subprocess.run` directly and threw R's warnings away.

## Edits (use the edit tool for each; do not rewrite the file)
1. Replace
```python
import json
import subprocess
from pathlib import Path
```
with
```python
import json
from pathlib import Path
```
2. Replace
```python
from src import part4_ml as ml
```
with
```python
from src import part4_ml as ml
from src.rlog import run_rscript
```
3. Replace
```python
        subprocess.run(["Rscript", str(R_SCRIPT), *map(str, paths), "TRUE", ",".join(keys)], check=True,
                       capture_output=True)
```
with
```python
        run_rscript(["Rscript", str(R_SCRIPT), *map(str, paths), "TRUE", ",".join(keys)])
```

## How to work
- Three small edits with the edit tool; then run the checks. Run commands from the current folder; don't `cd`.

## Rules
- Only edit `src/part4_folds.py`. No other file. The file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_folds.py tests/test_r_calls.py::test_no_direct_subprocess`
  and `/opt/anaconda3/bin/python3 -m ruff check src tests`
