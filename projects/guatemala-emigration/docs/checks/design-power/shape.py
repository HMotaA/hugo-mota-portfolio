"""Why the study's gain of (c) is less steady than in the first simulated worlds: what (c) does to (b)'s predictions.

Run from the project folder: .venv/bin/python docs/checks/design-power/shape.py (about 5 minutes). Writes shape.csv.
Totals over departments only; the study's committed out-of-fold predictions, municipalities whose count is shown.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: F401 - a missing file or argument is told in one line

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import power_models as pm
import power_world as pw
import run
from scipy.special import logit

PREDICTIONS = "reports/prediccion/predicciones.csv"
Array = np.ndarray


def shape(dep: Array, outcome: Array, b: Array, c: Array) -> dict[str, float]:
    """Return how far (c) moves (b)'s predictions, on the log-odds scale, and how much of the move carries over.

    The second is the slope of (b)'s misses on (c)'s moves: 1 if a move is right on average, 0 if it is worth nothing.
    """
    move, miss = logit(c) - logit(b), outcome - logit(b)
    n = np.bincount(dep)
    group = np.bincount(dep, move) / n
    miss_group = np.bincount(dep, miss) / n
    return {
        "move": float(np.sqrt((move**2).mean())),
        "carries_over": float((move * miss).sum() / (move**2).sum()),
        "carries_over_between": float((n * group * miss_group).sum() / (n * group**2).sum()),
        "carries_over_within": float(((move - group[dep]) * miss).sum() / ((move - group[dep]) ** 2).sum()),
    }


def main() -> None:
    """Write the study's row and the simulated ones."""
    p = pd.read_csv(PREDICTIONS).dropna(subset=["y"])
    wide = p.pivot(index="muni_2002", columns="modelo", values="pred")
    k = p[p["modelo"] == "b"].set_index("muni_2002").loc[wide.index]
    seen = np.log((k["y"] + 0.5) / (k["n"] - k["y"] + 0.5)).to_numpy()
    study = shape(pd.factorize(k["departamento"])[0], seen, wide["b"].to_numpy(), wide["c"].to_numpy())
    rows = [{"world": "study", "municipalities": len(k)} | study]
    c = pw.settings()
    for world, options in (("first", {}), ("closer", run.CLOSER), ("strong", run.STRONG)):
        for gain in (0, 0.5, 1):
            signal, got = pw.signal_for(c, gain), []
            for i in range(400):
                d = pw.make(np.random.default_rng([pw.SEED, 1, i]), c, signal, **options)
                q = pm.predict(d, d["dep"], ["b", "c"], np.random.default_rng(0))
                got.append(shape(d["dep"], pm.logits(d)[0], q["b"], q["c"]))
            t = pd.DataFrame(got)
            ends = {
                f"{x}_{n}": t[x].quantile(v) for x in ("move", "carries_over") for n, v in (("p10", 0.1), ("p90", 0.9))
            }
            rows.append({"world": world, "true_gain": gain, "datasets": 400} | t.median().to_dict() | ends)
    pd.DataFrame(rows).round(4).to_csv(pw.HERE / "shape.csv", index=False)
    sys.stdout.write(pd.DataFrame(rows).round(2).to_string(index=False) + "\n")


if __name__ == "__main__":
    main()
