"""Can the check fail? Made-up departments, run through the same functions (RULE.md, section 6).

Run from the project root: .venv/bin/python docs/checks/part3-lean/plant.py
Writes plant.json here. All data are synthetic.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import itertools
import json

import numpy as np
import pandas as pd

sys.path[:0] = [".", str(Path(__file__).parent)]
import homes
from lean import matched
from report import Sets, judge

from src import household_types as ht
from src import lca

SEED = 20_261_229
DEPARTMENTS, PLACES, PER_PLACE = 18, 5, 6000
BASE, EVERYWHERE, ONE_PLACE = 0.03, 0.07, 0.60  # share of households with an emigrant
SIZES = np.array([0.45, 0.35, 0.20])
THETA = [
    np.array([[0.65, 0.35], [0.64, 0.36], [0.41, 0.59]]),
    np.array([[0.24, 0.02, 0.02, 0.72], [0.22, 0.02, 0.02, 0.74], [0.50, 0.02, 0.02, 0.46]]),
    np.array([[0.70, 0.27, 0.02, 0.01], [0.02, 0.68, 0.26, 0.04], [0.01, 0.01, 0.50, 0.48]]),
    np.array([[0.98, 0.01, 0.01], [0.10, 0.88, 0.02], [0.02, 0.23, 0.75]]),
    np.array([[0.60, 0.40], [0.92, 0.08], [0.80, 0.20]]),
]


def made_up(kind: str) -> tuple[pd.DataFrame, np.ndarray]:
    """Return a table like build.py's and the true type of each pattern; the excess of type 3 is "one" or "every"."""
    rng = np.random.default_rng([SEED, len(kind)])
    joint = np.exp(lca.log_joint(ht.X, SIZES, THETA))
    truth, chance = joint.argmax(axis=1), joint.sum(axis=1) / joint.sum()
    rows = []
    for d, m in itertools.product(range(1, DEPARTMENTS + 1), range(1, PLACES + 1)):
        level = np.random.default_rng([SEED, d]).lognormal(0, 0.4)  # departments differ, for all types alike
        n = rng.multinomial(PER_PLACE, chance)
        extra = (ONE_PLACE if d == 1 else BASE) if kind == "one" else EVERYWHERE
        rate = np.minimum(np.where(truth == homes.BIG - 1, extra, BASE) * (1 if kind == "one" and d == 1 else level), 1)
        yes = rng.binomial(n, rate)
        for flag, count in ((1, yes), (0, n - yes)):
            rows.append(
                pd.DataFrame({c: [ht.CODES[c][v] for v in ht.X[:, j]] for j, c in enumerate(ht.INDICATORS)}).assign(
                    version="reb", dep=d, muni_2002=100 * d + m, school=1, any08=flag, upper=flag, n=count
                )
            )
    t = pd.concat(rows, ignore_index=True).query("n > 0").reset_index(drop=True)
    t["people"], t["emigrants"] = 4 * t["n"], t["n"] * t["any08"]
    for g in homes.GOODS:
        t[g], t[f"{g}_base"] = t["n"] // 2, t["n"]
    return t, truth


def judged(kind: str) -> dict[str, object]:
    """Refit without each made-up department and judge "type 3 had an emigrant about twice as often"."""
    table, truth = made_up(kind)
    h, results = homes.Homes(table, "reb"), []
    for i in range(-1, DEPARTMENTS):
        w = np.ones(DEPARTMENTS)
        if i >= 0:
            w[i] = 0
        labels, post, _ = homes.fit(h.counts(w), truth, np.random.default_rng([SEED, 1, i + 1]))
        places = h.by_place * w[h.place_dep][:, None]
        results.append(homes.measures(h, w, labels, post, np.zeros(len(h.places)), places))
    s = Sets(results[0], results[1:])
    keys = ("log_big_all", "log_big_others")
    v = judge(kind, s, lambda d: min(d[k] for k in keys) >= np.log(1.5), keys)
    ratios = [float(np.exp(d["log_big_all"])) for d in results]
    return {
        "ratio": round(ratios[0], 2),
        "left_out": [round(min(ratios[1:]), 2), round(max(ratios[1:]), 2)],
        "deletions_that_keep_it": v["deletions_that_keep_it"],
        "leans_on_one_department": v["leans_on_one_department"],
        "verdict": v["verdict"],
    }


def renumbered() -> bool:
    """Tell whether every renumbering of a refit's three types is undone by the matching."""
    table, truth = made_up("every")
    counts = homes.Homes(table, "reb").counts(np.ones(DEPARTMENTS))
    return all(
        (matched(np.array(p)[truth], truth, counts, homes.K) == truth).all()
        for p in itertools.permutations(range(homes.K))
    )


def main() -> None:
    """Run the three plants, write them, and stop if one fails."""
    out = {
        "one_department": judged("one"),
        "every_department": judged("every"),
        "renumbered_types_matched": renumbered(),
    }
    out["passes"] = bool(
        out["one_department"]["leans_on_one_department"]
        and out["one_department"]["verdict"] != "holds"
        and out["every_department"]["verdict"] == "holds"
        and not out["every_department"]["leans_on_one_department"]
        and out["renumbered_types_matched"]
    )
    (Path(__file__).parent / "plant.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    sys.stdout.write(json.dumps(out, indent=1) + "\n")
    if not out["passes"]:
        raise SystemExit("a plant failed: no verdict may be given")


if __name__ == "__main__":
    main()
