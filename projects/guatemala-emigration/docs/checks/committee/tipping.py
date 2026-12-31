"""Why two checks give different gaps for the urban share: the model of docs/checks/bias-analysis, solved exactly.

Exploratory, computed after (2026-12-28), not part of RULE.md. In bias-analysis about half of all departures are also
missing everywhere; in this folder only the gap between town and country is corrected. Aggregates only.
Usage, from the project root: .venv/bin/python docs/checks/committee/tipping.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import numpy as np
import pandas as pd
from scipy.optimize import brentq

sys.path[:0] = [".", "docs/checks/bias-analysis"]
import bias

STEP = 20 / 26.6654  # 20 points of urban share, in SDs (docs/checks/bias-analysis/units.csv)
CASES = ((0.51, 0.29), (0.51, 0.0), (0.51, 1.0), (0.43, 0.29), (0.63, 0.29))  # average recorded, share left whole


def upper_ends(gap: float, average: float, whole: float) -> tuple[float, float]:
    """Return the upper ends of the published kind of interval and of the one that leaves departments out."""
    y, n, *_ = bias.corrected(bias.tilt("Urban", np.log(1 - gap) / STEP, "log"), average, whole)
    b, se = bias.quick("Urban", y, n)
    rest = np.array([bias.quick("Urban", y, n, d)[0] for d in np.unique(bias.DEP)])
    jack = np.sqrt((len(rest) - 1) / len(rest) * ((rest - b) ** 2).sum())
    return b + bias.Z * se, b + bias.T17 * jack


def main() -> None:
    """Write tipping.csv: the smallest gap, in percent, that brings each interval to 0, and the end at 2%."""
    rows = []
    for average, whole in CASES:
        ends = [brentq(lambda g, k=k, a=average, w=whole: upper_ends(g, a, w)[k], 0.01, 0.2, xtol=1e-4) for k in (0, 1)]
        rows.append(
            {
                "average_recorded": average,
                "share_left_whole": whole,
                "published_kind_pct": round(100 * ends[0], 1),
                "departments_left_out_pct": round(100 * ends[1], 1),
                "departments_left_out_end_at_2pct": round(upper_ends(0.02, average, whole)[1], 3),
            }
        )
    out = pd.DataFrame(rows)
    out.to_csv("docs/checks/committee/tipping.csv", index=False)
    print(out.to_string())


if __name__ == "__main__":
    main()
