"""Rebuild the main results of Part 2 and the prediction step from the committed data; compare with the published ones.

Usage: python -m scripts.reproduce (from the project folder). Needs R with mgcv and the packages of requirements.txt;
no microdata. Writes only to a temporary folder. Exit 0 when every number of the three published tables comes back, at
the decimals they print, 1 when one does not. The Gaussian process, models (e) and (e_lineal), may differ by GP_SLACK:
its fit depends on the linear algebra library, and in a clean install on 2026-12-26 its error moved by 0.006 points.
"""

import sys
from pathlib import Path

import pandas as pd

from src.sensitivity import ROUND_GAINS, ROUND_SCORES, run_variant

DATA = "data/derived/dataset_dev.csv"
INPUTS = [
    "data/derived/geo_2002.csv",
    "config/themes.json",
    "src/glmm.R",
    "src/glmm_pred.R",
    "data/derived/vecinos_2002.csv",
]
PUBLISHED = {
    "modelos": Path("reports/part2_models.csv"),
    "puntajes": Path("reports/prediccion/puntajes.csv"),
    "comparacion": Path("reports/prediccion/comparacion.csv"),
}
PLACES: dict[str, dict[str, int]] = {"modelos": {}, "puntajes": ROUND_SCORES, "comparacion": ROUND_GAINS}
GP_MODELS, GP_SLACK = ("e", "e_lineal"), 0.02


def differences(name: str, got: pd.DataFrame, shown: pd.DataFrame) -> list[str]:
    """Return one line per number of the table that is not the published one."""
    if got.shape != shown.shape or list(got.columns) != list(shown.columns):
        return [f"{name}: another shape"]
    slack = shown["modelo"].isin(GP_MODELS) * GP_SLACK
    out = []
    for col in shown.columns:
        if pd.api.types.is_float_dtype(shown[col]):
            limit = 0.5 * 10.0 ** -PLACES[name].get(col, 6) + 1e-9
            bad = ~((shown[col] - got[col]).abs() <= limit + slack)
        else:
            bad = shown[col] != got[col]
        out += [
            f"{name}, {shown['modelo'][i]}, {col}: {got[col][i]}, published {shown[col][i]}" for i in shown.index[bad]
        ]
    return out


def main(argv: list[str] | None = None) -> int:
    """Run both pipelines and print PASS or every difference; with any argument, only print the usage."""
    if argv:
        print(__doc__)
        return 0 if argv[0] in {"-h", "--help"} else 2
    got = run_variant(pd.read_csv(DATA), INPUTS)
    bad = [line for name, path in PUBLISHED.items() for line in differences(name, got[name], pd.read_csv(path))]
    for line in bad:
        print(f"FAIL  {line}")
    if not bad:
        print("PASS  " + ", ".join(f"{path}: {len(got[name])} rows" for name, path in PUBLISHED.items()))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
