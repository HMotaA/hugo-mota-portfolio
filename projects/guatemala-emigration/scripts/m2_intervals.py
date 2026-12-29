"""M2 T-207 (judge-written): the 95% intervals behind docs/results-reader.md, in percent (descriptive copy).

Reads results/reader/run_result.json (written by the rule's analysis script) and writes
reports/reader/intervals.csv, so that interval_check.py can test every interval the results doc prints.
Usage: python scripts/m2_intervals.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import eval_extraction as ev  # noqa: E402 - after the path insert


def main() -> int:
    """Write the intervals file."""
    d = json.loads((ROOT / "results/reader/run_result.json").read_text(encoding="utf-8"))
    net, svm = d["network"], d["svm"]
    rows = [
        ("network representative error, Wilson", net["rep_error"], *ev.wilson(net["rep_wrong"], net["rep_n"])),
        ("svm representative error, Wilson", svm["rep_error"], *ev.wilson(svm["rep_wrong"], svm["rep_n"])),
        ("network minus svm, page bootstrap", d["network_minus_svm"]["diff"], *d["network_minus_svm"]["ci"]),
        (
            "R4 coverage difference, page bootstrap",
            (d["R4"]["covered_new"] - d["R4"]["covered_old"]) / net["rep_n"],
            *d["R4"]["coverage_diff_ci"],
        ),
    ]
    with (ROOT / "reports/reader/intervals.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["rule_commit", "interval", "estimate_pct", "lower_pct", "upper_pct"])
        for name, est, lo, hi in rows:
            w.writerow([d["rule_commit"], name, round(100 * est, 2), round(100 * lo, 2), round(100 * hi, 2)])
    print(f"intervals: {len(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
