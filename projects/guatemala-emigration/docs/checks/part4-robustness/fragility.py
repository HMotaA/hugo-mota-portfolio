"""How far Holm's verdicts of the run without the add-back depend on the department SD (added after that fit was read).

Run from the project root: .venv/bin/python docs/checks/part4-robustness/fragility.py TRAIN_CSV SCRATCH
At each fixed department SD the municipality SD is searched again. Writes fragilidad.csv here.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402


import numpy as np
import pandas as pd

sys.path[:0] = [".", "docs/checks/part4-robustness"]
from report import load_fit, terms

from fits import build
from src.predict_base import INPUTS

GRID = [0.4, 0.5, 0.6, 0.7, 0.95]


def main(argv: list[str]) -> None:
    """Write one row per department SD."""
    folder = Path(argv[1])
    model, names = build(argv[0], folder / "sin.parquet")
    best = model.fit(tuple(load_fit(folder, "sin")["best"]["sds"]))
    rows = []
    for fit in [best, *(model.profile(s, best) for s in GRID)]:
        se = np.sqrt(np.diag(np.linalg.inv(fit.hessian))[: model.n_fixed])
        t = terms(names, fit.coef[: model.n_fixed], se)
        rows.append({"sd_departamento": fit.sds[0], "sd_municipio": fit.sds[1],
                     "criterio_bajo_el_mejor": best.criterion - fit.criterion, **t.loc[INPUTS, "holm"]})
    out = pd.DataFrame(rows).sort_values("sd_departamento").round(4)
    out.to_csv("docs/checks/part4-robustness/fragilidad.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1:])
