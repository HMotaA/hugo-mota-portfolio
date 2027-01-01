"""Wilson 95% interval of the network's share of hard cells right (docs/results-reader.md, R2). Run from the project root.

The plan (docs/model-plan-reader.md, section 4) promised this interval. Computed after, on 2026-12-31, from the stored
count; no model is run. It treats the cells as independent. Writes hard_interval.csv beside this file.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json

sys.path.insert(0, ".")
from src.eval_extraction import wilson

NET = json.loads(Path("results/reader/run_result.json").read_text(encoding="utf-8"))["network"]
low, high = wilson(NET["hard_right"], NET["hard_n"])
share = NET["hard_right"] / NET["hard_n"]
out = Path(__file__).with_name("hard_interval.csv")
out.write_text(
    "interval,right,cells,estimate_pct,lower_pct,upper_pct\n"
    f'"network hard cells right, Wilson",{NET["hard_right"]},{NET["hard_n"]},'
    f"{100 * share:.2f},{100 * low:.2f},{100 * high:.2f}\n",
    encoding="utf-8",
)
print(out.read_text(encoding="utf-8"), end="")
