"""Search again, from other starts, for a better answer to every fit behind a verdict (for scripts/fit_gate.py).

Run after homes.py and munis.py: .venv/bin/python docs/checks/part3-lean/confirm.py SCRATCH PROCESSES
Prints, for each family of 19 fits (all departments, and without each one), the worst gap in log-likelihood units,
and writes rows.csv in SCRATCH, ready for docs/checks/fit-audit/fits.csv.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import csv
import json
from concurrent.futures import ProcessPoolExecutor

sys.path[:0] = [".", str(Path(__file__).parent)]
import homes
import munis
import numpy as np
import pandas as pd

from src import gmm_types as gt
from src import household_types as ht
from src import lca

STARTS = {"diag": 900, "full": 3000, "homes": 60}
LIMIT = 1.0  # units of log-likelihood, as in docs/checks/fit-audit/RULE.md
TOOLS = {
    "diag": "gmm_types.search_gmm, 300 starts, every variance at least 0.001",
    "full": "scikit-learn GaussianMixture full, 2,000 starts, no direction under 0.001",
    "homes": "src/lca.py, 20 starts, long stop rule",
}


def likeliest(x: np.ndarray, kind: str, starts: int, stream: int) -> float:
    """Return the best log-likelihood of two types over fresh starts whose variances reach the floor."""
    top = -np.inf
    for s in np.random.SeedSequence([munis.SEED, 11, stream]).generate_state(starts):
        init = "kmeans" if s % 2 else "random_from_data"
        m = munis.one_start(x, kind, init, int(s), max_iter=5000, tol=1e-8)
        c = m.covariances_
        narrow = c.min() if kind == "diag" else min(np.linalg.eigvalsh(v)[0] for v in c)
        if narrow >= munis.FLOOR:
            top = max(top, float(m.score(x) * len(x)))
    return top


def one(args: tuple[str, str, int]) -> tuple[float, float]:
    """Return the check's own log-likelihood and the best one found again, for one fit."""
    kind, version, i = args
    scratch = Path(sys.argv[1]).expanduser()
    if kind == "homes":
        h = homes.Homes(pd.read_parquet(scratch / "homes.parquet"), version)
        w = np.ones(len(h.codes))
        if i >= 0:
            w[i] = 0
        c = h.counts(w)
        runs = [
            lca.fit(ht.X, c, ht.LEVELS, homes.K, np.random.default_rng([homes.SEED, s, i + 1]), n, lca.LONG_STOP)["ll"]
            for s, n in ((1, homes.STARTS), (12, STARTS[kind]))
        ]
        return runs[0], runs[1]
    departments = np.sort(pd.read_csv("data/derived/dataset_dev.csv")["departamento"].unique())
    x, _ = munis.table(int(departments[i]) if i >= 0 else None)
    seed = gt.child_seed(0, 1, len(gt.KS))
    model = munis.fit(x, 2, "longer", seed, munis.STARTS) if kind == "diag" else munis.full_covariance(x, seed)
    return float(model.score(x) * len(x)), likeliest(x, kind, STARTS[kind], i + 1)


def main() -> None:
    """Search again for every family; write the rows."""
    plain_errors.need(Path(sys.argv[1]).expanduser() / "homes.parquet")  # before the municipal searches
    with Path("docs/checks/fit-audit/fits.csv").open(encoding="utf-8", newline="") as f:
        names = next(csv.reader(f))
    rows, page = [], "docs/checks/part3-lean/README.md"
    with ProcessPoolExecutor(int(sys.argv[2])) as pool:
        for kind, version in (("diag", ""), ("full", ""), ("homes", "reb"), ("homes", "stay")):
            got = np.array(list(pool.map(one, [(kind, version, i) for i in range(-1, 18)])))
            gap = got[:, 1] - got[:, 0]
            over = int((gap > LIMIT).sum())
            name = "-".join(v for v in ("P3L", kind, version) if v)
            rows.append(
                dict.fromkeys(names, "")
                | {
                    "fit_id": name,
                    "doc": page,
                    "script": f"docs/checks/part3-lean/{'homes' if kind == 'homes' else 'munis'}.py",
                    "tool": TOOLS[kind],
                    "criterion_published": round(got[0, 0], 3),
                    "criterion_best": round(got[0, 1], 3),
                    "variances": 0,
                    "second_method": f"{STARTS[kind]} more starts from other seeds",
                    "verdict": "ok" if over == 0 else "wrong",
                    "note": f"19 fits, all 18 departments and each left out; "
                    f"worst gap {gap.max():.2f}, {over} over 1; row: all 18",
                }
            )
            sys.stdout.write(json.dumps({name: [round(float(gap.max()), 3), over]}) + "\n")
            sys.stdout.flush()
    pd.DataFrame(rows, columns=names).to_csv(Path(sys.argv[1]).expanduser() / "rows.csv", index=False)


if __name__ == "__main__":
    main()
