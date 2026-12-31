"""Count the warnings of the sensitivity runs (B-134) by run. Usage: warnings.py R_STDERR_LOG PYTHON_STDERR_LOG."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import re
from collections import Counter

RUNS = ["control", "sin_divididos", "ventana_2009", "cota_superior"]

if len(sys.argv) != 3:  # noqa: PLR2004 - two logs
    raise SystemExit(__doc__)
r_log, py_log = (Path(a).read_text(encoding="utf-8") for a in sys.argv[1:3])
calls = re.split(r"(?m)^(?==== R)", r_log)[1:]
size = len(calls) // len(RUNS)
if not calls or len(calls) != size * len(RUNS):
    raise SystemExit(f"{len(calls)} R calls in the log: not the same number, at least one, for each of the {len(RUNS)} runs")
found = [i for i, c in enumerate(calls) if re.search(r"(?i)warning|aviso|error", c)]
nan = [i for i in found if "NaNs produced" in calls[i]]
print(f"R calls: {len(calls)}, {size} per run")
print(f"calls with any warning or error: {len(found)}; of these 'NaNs produced': {len(nan)}")
for i, run in enumerate(RUNS):
    print(f"  {run}: {sum(n // size == i for n in nan)}")
models = Counter(Path(c.split()[2]).name for c in calls)
print(f"scripts: {dict(models)}; 'NaNs produced' by script: {dict(Counter(Path(calls[i].split()[2]).name for i in nan))}")
kinds = Counter(re.findall(r"ConvergenceWarning: The optimal value found for dimension \d+ of parameter (\S+) is close to "
                           r"the specified (\w+) bound", py_log))
print(f"Gaussian process values at a bound: {({' '.join(k): n for k, n in sorted(kinds.items())})}")
print(f"other Python warnings: {sorted(set(re.findall(r'(\w+Warning):', py_log)) - {'ConvergenceWarning'})}")
