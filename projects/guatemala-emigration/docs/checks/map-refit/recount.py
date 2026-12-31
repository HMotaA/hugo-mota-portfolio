"""Count two intervals again by another path: plain loops over the saved datasets, without `read.py` or `count.py`.

Usage, from the project root: .venv/bin/python docs/checks/map-refit/recount.py <scratch> <earlier arms>
Prints the largest gap to coverage.csv, and what a truth moved on purpose does.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import math
import statistics

import numpy as np
import pandas as pd

GROUPS = 250  # crossings 1 to 7 come first
T17 = 2.109815577833317  # 97.5% point of t with 17 degrees of freedom


def main(folder: Path, earlier: Path) -> None:
    """Compare every setting."""
    shown = pd.read_csv(Path(__file__).parent / "coverage.csv").query("crossing == '1 to 7'")
    shown = shown.set_index(["setting", "truth", "interval"])["coverage"]
    worst, moved = 0.0, []
    for name in sorted({k[0] for k in shown.index}):
        far = np.concatenate([np.load(p)["here"] for p in plain_errors.files(earlier / name, "truth_*.npz")])
        like = [math.fsum(far[:, g]) / len(far) for g in range(GROUPS)]
        hits: dict[tuple[str, str], list[bool]] = {}
        shifted = []
        for path in plain_errors.files(folder / name, "data_*.npz"):
            z = np.load(path)
            lo, hi, point, sd, here = (z[k].tolist() for k in ("lo", "hi", "point", "sd", "here"))
            for i in range(len(lo)):
                for g in range(GROUPS):
                    reach = T17 * sd[i][g] * math.sqrt(18 / 17)
                    for truth, v in (("these 18 departments", here[i][g]), ("departments like them", like[g])):
                        one = bool(lo[i][g] <= v <= hi[i][g])
                        two = bool(abs(math.log(v) - math.log(point[i][g])) <= reach)
                        hits.setdefault((truth, "map refitted, percentile"), []).append(one)
                        hits.setdefault((truth, "map refitted, spread"), []).append(two)
                    shifted.append(bool(lo[i][g] <= 3 * like[g] <= hi[i][g]))
        for key, got in hits.items():
            worst = max(worst, abs(100 * sum(got) / len(got) - shown[(name, *key)]))
        moved.append(100 * sum(shifted) / len(shifted))
    sys.stdout.write(f"largest gap {worst:.3f} points; truth three times too high: {statistics.fmean(moved):.1f}%\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
