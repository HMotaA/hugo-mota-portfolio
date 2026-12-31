"""Count three intervals again by another path: plain loops over the saved datasets, without `read_trial.py`.

Usage, from the project root: .venv/bin/python docs/checks/rates-intervals/recount.py <scratch> [folder of coverage.csv]
Prints the largest gap to coverage.csv, and what a truth moved on purpose does.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import csv
import math

import numpy as np
import plain_errors

GROUPS = 250  # crossings 1 to 7 come first
T17 = 2.109815577833317  # 97.5% point of t with 17 degrees of freedom
LIKE = "departments like them"


def main(folder: Path, tables: Path) -> None:  # noqa: C901 - plain loops on purpose
    """Compare every setting."""
    with (tables / "coverage.csv").open(encoding="utf-8") as f:
        shown = {(r["setting"], r["interval"], r["truth"]): float(r["coverage"]) for r in csv.DictReader(f)}
    like = np.load(folder / "truth.npz")
    worst, compared, moved = 0.0, 0, [0, 0]
    for name in sorted({k[0] for k in shown}):
        for kind in ("data", "boot"):
            held: dict[tuple[str, str], list[bool]] = {}
            for path in plain_errors.files(folder / name, f"{kind}_*.npz"):
                z = np.load(path)
                v = {k: z[k].tolist() for k in z.files}
                for i, point in enumerate(v["point"]):
                    for g in range(GROUPS):
                        for truth, value in ((LIKE, like[name][g]), ("these 18 departments", v["here"][i][g])):
                            off, jack = math.log(value) - math.log(point[g]), v["jack"][i][g]
                            if kind == "boot":
                                one = -v["q_high"][i][g] * jack <= off <= -v["q_low"][i][g] * jack
                                held.setdefault(("B, studentised bootstrap", truth), []).append(one)
                                continue
                            for label, lift in (("TL, learned tail", "lift"), ("T3, assumed tail", "lift3")):
                                one = -T17 * jack <= off <= T17 * jack + v[lift][i][g]
                                held.setdefault((label, truth), []).append(one)
                            if truth == LIKE:
                                moved[0] += -T17 * jack <= off - math.log(5) <= T17 * jack + v["lift"][i][g]
                                moved[1] += 1
            for (label, truth), hits in held.items():
                worst = max(worst, abs(100 * sum(hits) / len(hits) - shown[(name, label, truth)]))
                compared += 1
    sys.stdout.write(f"{compared} averages compared, largest gap {worst:.3f} points; ")
    sys.stdout.write(f"TL with a truth five times too low: {100 * moved[0] / moved[1]:.1f}%\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).parent)  # noqa: PLR2004
