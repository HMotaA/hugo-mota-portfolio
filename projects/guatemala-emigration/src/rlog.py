"""Run R scripts with English messages and keep their stderr (ds-audit C1: no fit warning may be lost)."""

import os
import subprocess
import warnings
from pathlib import Path

LOG_VAR = "R_STDERR_LOG"
RError = subprocess.CalledProcessError


def run_rscript(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    """Run cmd with LANGUAGE=en; append stderr to $R_STDERR_LOG if set, else warn with it; raise on failure."""
    env = os.environ | {"LANGUAGE": "en"}
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)  # noqa: S603 - our own R scripts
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
