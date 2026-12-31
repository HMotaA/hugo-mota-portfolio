"""Does the correction's coarse search for the SDs explain every gap in principal.csv? Added after reading part 1.

Run from the project root: python docs/checks/part4-jackknife/coarse.py SCRATCH CORRECTION_FITS AUDIT_FITS
The exact program is evaluated at the correction's own SDs in all 19 fits; the jackknife errors must then be its own.
AUDIT_FITS holds the same 18 fits from other starts (docs/checks/fit-audit). Writes coarse.json. No department is named.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402

import json

import numpy as np
import pandas as pd

sys.path[:0] = [".", "docs/checks/part4-jackknife"]
import run  # sets the thread limits
from part4 import Part4

HERE = Path("docs/checks/part4-jackknife")


def main(argv: list[str]) -> None:
    """Write how far the two programs are at the same SDs, and how far two searches of this one are."""
    scratch, theirs, audit = (Path(a) for a in argv)
    deps = sorted(int(p.stem[-2:]) for p in plain_errors.files(scratch / "fits", "main__[0-9][0-9].json"))
    here, there, short, moved = {}, {}, [], []
    for g in deps:
        t = pd.read_csv(theirs / f"r_{g:02d}_none_coef.csv").set_index("termino")
        m = Part4(scratch / "cells" / "main", (g,) if g else ())
        fit = m.at(np.log(t[["sd_dep", "sd_muni"]].iloc[0].to_numpy(float)))
        r = json.loads((scratch / "fits" / f"main__{g:02d}.json").read_text(encoding="utf-8"))
        here[g] = pd.Series(m.table(fit["chol"])[0], index=r["names"])[t.index]
        there[g] = t["estimado"]
        short.append(r["criterion"] - fit["crit"])
        if g:
            old = json.loads((audit / f"P4-fold-{g:02d}.json").read_text(encoding="utf-8"))
            moved.append([abs(old["crit"][1] - r["criterion"]), np.abs(np.subtract(old["best"][0], r["coef"])).max()])
    a, b = pd.DataFrame(here), pd.DataFrame(there)
    factor = (run.DEPARTMENTS - 1) / run.DEPARTMENTS
    ee = [np.sqrt(factor * t.drop(columns=0).sub(t[0], axis=0).pow(2).sum(axis=1)) for t in (a, b)]
    out = {
        "mismas_sd_mayor_diferencia_de_coeficiente": float((a - b).abs().max().max()),
        "mismas_sd_razon_ee": [float((ee[0] / ee[1]).min()), float((ee[0] / ee[1]).max())],
        "criterio_que_faltaba": [float(min(short)), float(max(short))],
        "otros_arranques_criterio": float(max(x[0] for x in moved)),
        "otros_arranques_coeficiente": float(max(x[1] for x in moved)),
    }
    text = json.dumps({k: np.round(v, 5).tolist() for k, v in out.items()}, indent=1) + "\n"
    (HERE / "coarse.json").write_text(text, encoding="utf-8")
    sys.stdout.write(text)


if __name__ == "__main__":
    main(sys.argv[1:])
