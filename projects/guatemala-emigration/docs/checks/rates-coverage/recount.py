"""Count the coverage of three intervals again with other code, and check that a truth moved on purpose is noticed.

Usage, from the project root: .venv/bin/python docs/checks/rates-coverage/recount.py <scratch>
Reads the saved datasets, not `read.py`. Exits with an error if a number of coverage.csv does not come back.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import csv
import math

import numpy as np

HERE = Path(__file__).parent
T17 = 2.1098155778331806
KINDS = {
    "refits, percentile (published procedure)": lambda z, i, g: (z["new_lo"][i, g], z["new_hi"][i, g]),
    "model, departments left out, t": lambda z, i, g: ends(z["new"][i, g], z["new_jack"][i, g]),
    "observed rate, departments left out, t": lambda z, i, g: ends(
        z["seen"][i, g] / z["years"][g], z["seen_jack"][i, g]
    ),
}


def ends(rate: float, error: float) -> tuple[float, float]:
    """Return rate / k and rate x k; nothing if the error is missing."""
    if not (rate > 0 and math.isfinite(error)):
        return math.nan, math.nan
    k = math.exp(T17 * error)
    return rate / k, rate * k


def count(z: dict[str, np.ndarray], kind: str, truth: np.ndarray, groups: list[int], times: float = 1.0) -> float:
    """Return the percent of intervals that hold the truth, one by one."""
    held = 0
    for i in range(len(z["new"])):
        for g in groups:
            low, high = KINDS[kind](z, i, g)
            held += bool(low <= times * truth[i, g] <= high)
    return 100 * held / (len(z["new"]) * len(groups))


def main(folder: Path) -> None:
    """Compare every arm that has datasets."""
    shown = []
    for n in range(1, 9):
        with (HERE.parents[2] / f"reports/probabilidades/cruce_{n}.csv").open(encoding="utf-8") as f:
            shown += [(n, float(r["persona_anios"])) for r in csv.DictReader(f) if r["mostrado"] == "True"]
    groups = [g for g, (n, _) in enumerate(shown) if n != 8]  # noqa: PLR2004 - crossing 8 is by department
    with (HERE / "coverage.csv").open(encoding="utf-8") as f:
        table = {(r["arm"], r["interval"], r["truth"], r["crossing"]): float(r["coverage"]) for r in csv.DictReader(f)}
    worst = 0.0
    plain_errors.files(folder, "*/data_*.npz")  # an empty folder is no agreement
    for arm in sorted(p.name for p in folder.iterdir()):
        if arm == "same_size":  # its person-years are not the published ones
            continue
        parts = [np.load(p) for p in plain_errors.files(folder / arm, "data_*.npz")]
        z = {k: np.concatenate([p[k] for p in parts]) for k in parts[0].files}
        z["years"] = np.array([y for _, y in shown])
        world = sum(np.load(p)["here"].sum(axis=0) for p in (folder / arm).glob("truth_*.npz")) / 4000
        truths = {"these 18 departments": z["here"], "departments like them": np.tile(world, (len(z["new"]), 1))}
        for kind in KINDS:
            for name, truth in truths.items():
                got, want = count(z, kind, truth, groups), table[arm, kind, name, "1 to 7"]
                worst = max(worst, abs(got - want))
                sys.stdout.write(f"{arm} | {kind} | {name}: {got:.2f} against {want}\n")
        if arm == "equal":
            moved = count(z, "model, departments left out, t", truths["departments like them"], groups, 4.0)
            sys.stdout.write(f"equal, truth moved x 4 on purpose: {moved:.1f}\n")
    sys.stdout.write(f"largest gap {worst:.3f} points\n")
    if worst > 0.051:  # noqa: PLR2004 - the table has one decimal
        raise SystemExit("a coverage does not come back")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
