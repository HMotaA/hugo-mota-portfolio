"""Check 3 of RULE.md: both programs on 100 datasets that the original's code draws. Written after the main run.

Run from the project root, one thread: .venv/bin/python docs/checks/holm-spread/compare.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "interval-coverage")]
import numpy as np  # noqa: E402
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line
import stress  # noqa: E402 - the original: its datasets, its 12 tests
from scipy import stats  # noqa: E402
from spread import CLOSE, COLUMNS, CONDITIONS, holm_any, load, write  # noqa: E402
from study import Tests  # noqa: E402

EACH = 50
ARMS = {"plain": "none real", "hard": "none real, hard"}


def original(d: dict, y: np.ndarray) -> dict[str, np.ndarray]:
    """Return the original's estimates, standard errors and p-values, in this check's order of conditions."""
    got = np.array(stress.test_twelve(d, y)[:36]).reshape(3, 12)
    order = [d["terms"].index(c) for _, c in CONDITIONS]
    p_rec, p, est_rec = got[:, order]
    pairs = {}
    for _, x, own in d["models"]:
        beta, cov, *_ = stress.fit(x, x[:, 0].copy(), d["start"], y, d["n"], stress.run.BEGIN)
        pairs |= {c: (beta[i], np.sqrt(cov[i, i])) for i, c in enumerate(own)}
    est, se = np.array([pairs[c] for _, c in CONDITIONS]).T
    return {"est": est, "se": se, "p": p, "est_rec": est_rec, "p_rec": p_rec,
            "se_rec": np.abs(est_rec) / stats.t.isf(p_rec / 2, 17)}


def main() -> None:
    """Draw with the original's code, test with both programs, write the largest differences."""
    d = stress.joint()
    frame = load()
    place = {m: i for i, m in enumerate(d["frame"]["muni_2002"])}
    order = [place[m] for m in frame["muni_2002"]]
    tests, rows = Tests(frame), []
    for setting, arm in ARMS.items():
        code = list(stress.JOINT).index(arm)
        rng = np.random.default_rng(np.random.SeedSequence([stress.run.SEED, 79, code, 0]))
        both = []
        for _ in range(EACH):
            y = stress.simulate_joint(d, arm, rng, stress.JOINT_SD)
            both.append((tests.run(y[order]), original(d, y)))
        for column, key in COLUMNS.items():
            tail = "" if column == "published" else "_rec"
            off = np.array([[np.abs(a[k + tail] - b[k + tail]) for k in ("est", "se")] for a, b in both])
            here, there = (holm_any(np.array([pair[i][key] for pair in both])) for i in (0, 1))
            rows.append({"setting": setting, "intervals": column, "datasets": EACH, "figures_compared": off.size,
                         "percent_within_0.01": round(100 * float((off <= CLOSE).mean()), 2),
                         "largest_difference": round(float(off.max()), 4),
                         "datasets_with_the_same_answer": int((here == there).sum()),
                         "with_a_finding": int(here.sum())})
            sys.stdout.write(f"{rows[-1]}\n")
    write("shared_datasets.csv", rows)


if __name__ == "__main__":
    main()
