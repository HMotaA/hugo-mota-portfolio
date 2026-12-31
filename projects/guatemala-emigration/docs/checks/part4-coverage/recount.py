"""Count coverage and Holm again from p-values, with other code (statsmodels), and against a truth moved on purpose.

Usage, from the project root: .venv/bin/python docs/checks/part4-coverage/recount.py <scratch>
Prints the largest difference from coverage.csv and holm.csv, and the coverage of a truth moved by 0.3 (it should fall).
Writes slope_sd_if_equal.csv: how often equal slopes give a slope SD as large as the real one.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

HERE = Path(__file__).parent
FOUR = ("Education", "Farm", "Urban__urbana", "emig_previa_1992_2002_pct")
AT = [1, *range(30, 42)]
MOVED = 0.3


def equal_slopes(folder: Path, order: list[str]) -> None:
    """Write how often arm `a`, where all slopes are equal, estimates a slope SD as large as the real one."""
    real = pd.read_csv(HERE / "real_intervals.csv").drop_duplicates("term").set_index("term")["slope_sd"][order]
    got = np.concatenate([np.load(p)["slope"][:, :, 2] for p in plain_errors.files(folder / "arms" / "a", "*.npz")])
    pd.DataFrame(
        {
            "term": order,
            "real_slope_sd": real.to_numpy(),
            "datasets": len(got),
            "as_large_when_slopes_are_equal": (got >= real.to_numpy()).sum(axis=0),
            "largest_when_slopes_are_equal": got.max(axis=0).round(3),
        }
    ).to_csv(HERE / "slope_sd_if_equal.csv", index=False)


def main(folder: Path) -> None:
    """Go through every saved dataset."""
    cover = pd.read_csv(HERE / "coverage.csv")
    families = pd.read_csv(HERE / "holm.csv").set_index(["arm", "interval", "what"])["percent"]
    known = pd.read_csv("docs/checks/part4-replication/coefficients.csv").set_index("term")["estimate"]
    order = list(dict.fromkeys(cover["term"]))
    equal_slopes(folder, order)
    worst, worst_holm = 0.0, 0.0
    for arm in cover["arm"].unique():
        real = known[order].to_numpy().copy()
        for i, term in enumerate(order[1:], 1):
            if arm.startswith("e") or (arm == "f_four" and term not in FOUR):
                real[i] = 0.0
        files = [np.load(p) for p in plain_errors.files(folder / "arms" / arm, "*.npz")]
        b, se, jack = (np.concatenate([f[k][:, AT] for f in files]) for k in ("beta", "se", "jack"))
        slope = np.concatenate([f["slope"] for f in files])
        for kind, est, err, law in (
            ("model, normal", b, se, stats.norm()),
            ("departments left out, t17", b, jack, stats.t(17)),
            ("slope may differ, t17", slope[:, :, 0], slope[:, :, 1], stats.t(17)),
        ):
            p = 2 * (1 - law.cdf(np.abs((est - real) / err)))
            shown = cover[(cover["arm"] == arm) & (cover["interval"] == kind)].set_index("term")["coverage"]
            worst = max(worst, float(np.abs(100 * (p >= 0.05).mean(axis=0) - shown[order].to_numpy()).max()))  # noqa: PLR2004
            found = [multipletests(r[1:], method="holm")[0].any() for r in np.nan_to_num(p, nan=1.0)]
            what = "a false finding if nothing were real (estimates minus truth)"
            worst_holm = max(worst_holm, abs(100 * float(np.mean(found)) - families[arm, kind, what]))
            if kind.startswith("slope"):
                moved = 2 * (1 - law.cdf(np.abs((est - real - MOVED) / err))) >= 0.05  # noqa: PLR2004
                sys.stdout.write(f"{arm}: truth moved by {MOVED}, women {100 * moved[:, 0].mean():.1f}%, ")
                sys.stdout.write(f"farm work {100 * moved[:, order.index('Farm')].mean():.1f}%\n")
    sys.stdout.write(f"largest difference, points: coverage {worst:.2f}, Holm {worst_holm:.2f} (rounding is 0.05)\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
