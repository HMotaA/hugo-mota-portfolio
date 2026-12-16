# Brief B-019: run R with English messages and keep its stderr (exact-code brief)

## Goal
Create `src/rlog.py` exactly as written below. The tests in `tests/test_rlog.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_rlog.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/` or any file in `src/`.**

## Context
R's warnings were thrown away by the pipeline, and on this Mac R writes them in Spanish. This helper runs an R
command with English messages, appends R's stderr to a log file when the `R_STDERR_LOG` variable names one, and
otherwise raises it as a Python warning so it is never lost. A later brief makes every R call use it.

## File: `src/rlog.py` (copy exactly; end the file with a newline)
```python
"""Run R scripts with English messages and keep their stderr (ds-audit C1: no fit warning may be lost)."""

import os
import subprocess
import warnings
from pathlib import Path

LOG_VAR = "R_STDERR_LOG"


def run_rscript(cmd: list[str]) -> subprocess.CompletedProcess:
    """Run cmd with LANGUAGE=en; append stderr to $R_STDERR_LOG if set, else warn with it; raise on failure."""
    r = subprocess.run(cmd, capture_output=True, text=True, env=os.environ | {"LANGUAGE": "en"})
    log = os.environ.get(LOG_VAR)
    if log:
        with Path(log).open("a", encoding="utf-8") as f:
            f.write(f"=== {' '.join(cmd[:3])}\n{r.stderr}\n")
    elif r.stderr.strip():
        warnings.warn(f"{Path(cmd[1]).name if len(cmd) > 1 else cmd[0]}: {r.stderr.strip()}", RuntimeWarning,
                      stacklevel=2)
    if r.returncode != 0:
        raise subprocess.CalledProcessError(r.returncode, cmd, r.stdout, r.stderr)
    return r
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/rlog.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_rlog.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
