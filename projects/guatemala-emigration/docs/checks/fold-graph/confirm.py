"""Check the 72 fits of graph_fits.py by the study's second program (RULE.md, Amendment 2).

docs/checks/fit-audit/laplace.py works out the same criterion apart from mgcv and searches it by Nelder-Mead.

From the project folder, after both steps of fits of graph_fits.py:
    python docs/checks/fold-graph/confirm.py WORK    writes one file a fit in WORK, then the rows of fits.csv

It goes on where it stopped, with 2 processes.
"""

import csv
import json
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "fit-audit")]

import graph_fits as study  # noqa: E402
import jobs  # noqa: E402
import mixed  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plain_errors  # noqa: E402 - a missing file or argument is told in one line

from src import predict_base as pb  # noqa: E402

TABLE = HERE.parent / "fit-audit/fits.csv"
SDS = {"dep": "sd_dep", "muni": "sd_muni", "map": "sd_map"}
LIMIT = 0.1  # units of the criterion, as in the fit audit
SCRIPT = "docs/checks/fold-graph/graph_fits.py;docs/checks/fold-graph/second_start.R"
METHOD = "laplace.py: same Laplace REML, Nelder-Mead from three starts"


def kept(work: Path, name: str) -> pd.DataFrame:
    """Return the far start's fit, or the usual one where that was needed and is better."""
    far, usual = pd.read_csv(work / f"far_{name}.csv"), work / f"usual_{name}.csv"
    if usual.exists() and (other := pd.read_csv(usual))["reml"].iloc[0] < far["reml"].iloc[0]:
        return other
    return far


def confirm(job: tuple[str, int, Path]) -> str:
    """Search one fold again with the second program; save the criterion, the SDs and the largest move."""
    run, dept, work = job
    tr, te = study.frames(run, dept)
    xtr, xte = pb.standardise(tr, te, pb.INPUTS)
    keys = ["muni_2002", "departamento", "y", "n"]
    fit = kept(work, f"{run}_{dept}")
    with tempfile.TemporaryDirectory() as tmp:
        graph = Path(tmp) / "nb.csv"
        study.again(set(tr["muni_2002"])).to_csv(graph, index=False)
        rows, held = (f[keys].join(pd.DataFrame(x, columns=pb.INPUTS)) for f, x in ((tr, xtr), (te, xte)))
        one = jobs.Job("", "", "", rows, list(pb.INPUTS), "spatial", graph=str(graph), test=held)
        model, names = mixed.model(one)
    at = np.log([max(float(fit[SDS[k]].iloc[0]), 1e-3) for k in names])
    here, best = model.at(at), model.best(at, thorough=False)
    move = float(100 * np.abs(mixed.errors(one, best["beta"]) - fit["pred"].to_numpy()).max())
    out = {"gap": best["crit"] - here["crit"], "reml": float(fit["reml"].iloc[0]), "names": names,
           "sd_fit": np.exp(at).tolist(), "sd_best": np.exp(best["log_sd"]).tolist(), "move": move}  # fmt: skip
    path = work / f"confirm_{run}_{dept}.json"
    path.with_suffix(".part").write_text(json.dumps(out) + "\n", encoding="utf-8")
    path.with_suffix(".part").replace(path)
    return f"{run} gap {out['gap']:.4f} largest move {move:.3f} points"


def rows(work: Path, todo: list[tuple[str, int]]) -> list[dict[str, Any]]:
    """Return the rows for fits.csv: three variances a fit."""
    out = []
    for run, dept in todo:
        c = json.loads((work / f"confirm_{run}_{dept}.json").read_text(encoding="utf-8"))
        for name, fitted, best in zip(c["names"], c["sd_fit"], c["sd_best"], strict=True):
            out.append({
                "fit_id": f"FG-{run}-{dept:02d}", "doc": "docs/checks/fold-graph/README.md", "script": SCRIPT,
                "tool": "mgcv gam REML, binomial, map term", "criterion_published": round(c["reml"], 4),
                "criterion_best": round(c["reml"] - max(c["gap"], 0), 4), "variances": 3, "component": name,
                "sd_published": round(fitted, 4), "sd_checked": round(best, 4), "second_method": METHOD,
                "verdict": "ok" if c["gap"] <= LIMIT else "wrong", "note": "",
            })  # fmt: skip
    return out


def main(work: Path) -> None:
    """Do the fits that are not done, then replace this check's rows at the end of fits.csv."""
    depts = sorted(int(d) for d in study.data_of("base")["departamento"].unique())
    every = [(r, d) for r in study.RUNS for d in depts]
    plain_errors.need(*(work / f"far_{r}_{d}.csv" for r, d in every))
    left = [(r, d, work) for r, d in every if not (work / f"confirm_{r}_{d}.json").exists()]
    with ProcessPoolExecutor(study.PROCESSES) as pool:
        for i, line in enumerate(pool.map(confirm, left), 1):
            sys.stdout.write(f"{i}/{len(left)} {line}\n")
            sys.stdout.flush()
    with TABLE.open(encoding="utf-8", newline="") as f:
        old = list(csv.DictReader(f))
    with TABLE.open("w", encoding="utf-8", newline="") as f:
        table = csv.DictWriter(f, list(old[0]), lineterminator="\n")
        table.writeheader()
        table.writerows([r for r in old if not r["fit_id"].startswith("FG-")] + rows(work, every))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
