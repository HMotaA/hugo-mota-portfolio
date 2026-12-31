"""Add this check's fits to docs/checks/fit-audit/fits.csv, for scripts/fit_gate.py. Replaces its own earlier rows.

Run from the project root: python docs/checks/part4-jackknife/rows.py SCRATCH CORRECTION_FITS
One entry per run (its leave-one-out fit with the smallest department SD) and one per slope, each fitted by another
program: second.py, or fit.R of the correction (mgcv) for the four slopes published there.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import csv
import json
from math import isfinite

import pandas as pd

FITS = Path("docs/checks/fit-audit/fits.csv")
HERE = "docs/checks/part4-jackknife"
TOOL = "part4.py: exact Laplace REML over all cells, Nelder-Mead from 2 starts"
FITTER = "part4-replication/fitter.py: penalised Newton steps, Laplace REML, one start"
MGCV = "part4-variance/fit.R: mgcv bam fREML, SDs searched by hand"
PARTS = {"dep": "sd_dep", "muni": "sd_muni", "slope": "sd_pendiente"}
PUBLISHED = {"mujer", "Education", "Farm", "Urban__urbana"}


def rows_of(fit_id: str, mine: list[float], other: list[float], method: str, note: str) -> list[dict[str, object]]:
    """Return one row per variance component of a fit; stop when either program lacks one."""
    variances = 3 if "slope" in fit_id else 2
    if not len(mine) == len(other) == variances or not all(map(isfinite, [*mine, *other])):
        raise ValueError(f"{fit_id}: the model has {variances} variances; the programs give {mine} and {other}")
    base = {"fit_id": fit_id, "doc": f"{HERE}/README.md", "script": f"{HERE}/run.py", "tool": TOOL}
    base |= {"second_method": method, "verdict": "ok", "note": note, "variances": variances}
    return [
        base | {"component": p, "sd_published": round(a, 4), "sd_checked": round(b, 4)}
        for p, a, b in zip(PARTS, mine, other, strict=False)
    ]


def main(argv: list[str]) -> None:
    """Write the rows."""
    scratch, theirs = Path(argv[0]), Path(argv[1])
    with FITS.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        columns = list(reader.fieldnames or [])
        rows: list[dict[str, object]] = [dict(r) for r in reader if not r["fit_id"].startswith("P4J-")]
    for name in pd.read_csv(f"{HERE}/second.csv")["ajuste"]:
        r = json.loads((scratch / "second" / f"{name}.json").read_text(encoding="utf-8"))
        what = "a slope that differs by department" if "slope" in name else "leave-one-out fit, smallest department SD"
        note = f"{what}; coefficients within {r['far']:.4f} errors"
        rows += rows_of(f"P4J-{name}", r["sds"], r["sds_other"], FITTER, note)
    for slope in sorted(PUBLISHED):
        mine = json.loads((scratch / "fits" / f"main__slope-{slope}.json").read_text(encoding="utf-8"))["sds"]
        old = pd.read_csv(theirs / f"r_00_{slope}_coef.csv")[list(PARTS.values())].iloc[0].astype(float).tolist()
        rows += rows_of(f"P4J-slope-{slope}", mine, old, MGCV, "a slope that differs by department")
    with FITS.open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, columns, restval="", lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1:])
