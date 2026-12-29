# Brief B-018: residual checks for the Part 2 models (exact-code brief: the rule is committed)

## Goal
Create `src/residual_checks.py` exactly as written below. The tests in `tests/test_residual_checks.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_residual_checks.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/` or any file in `src/`.**

## Context
The Part 2 models were never checked against the data. This file takes each model's municipality random effect (the
part of each municipality's outcome the model does not explain) from an existing R script, then checks three things:
curvature against each of the model's own inputs (with a Holm adjustment), the mean residual by tenths of each input,
and Moran's I on the map. It imports existing functions from src/ (listed in the imports); do not change them.

## File: `src/residual_checks.py` (copy exactly; end the file with a newline)
```python
"""Residual checks for the Part 2 models (docs/rule-residuals.md): curvature, deciles, Moran's I per model."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

from src import part2, spatial
from src.themes import load_config

WORKERS = 6
N_BINS = 10


def re_table(frame: pd.DataFrame, specs: list[tuple[str, list[str]]], r_script: Path, neighbours: Path) -> pd.DataFrame:
    """Municipality random effect of each model (spatial.R mode re), long: modelo, muni_2002, re; specs order."""
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        parts = list(pool.map(lambda s: spatial.run_r(r_script, "re", frame, neighbours, s[1]), specs))
    return pd.concat([p.assign(modelo=s[0])[["modelo", "muni_2002", "re"]] for s, p in zip(specs, parts, strict=True)],
                     ignore_index=True)


def curvature(re: np.ndarray, z: np.ndarray) -> dict:
    """OLS of re on [1, z, z^2]: the linear and square coefficients and the square's p-value."""
    fit = sm.OLS(re, np.column_stack([np.ones(len(z)), z, z**2])).fit()
    return {"b_lineal": float(fit.params[1]), "b_cuadrado": float(fit.params[2]), "p_cuadrado": float(fit.pvalues[2])}


def deciles(re: np.ndarray, z: np.ndarray) -> pd.DataFrame:
    """Mean residual, its standard error and count in each of N_BINS quantile bins of z (ties dropped)."""
    bins = pd.qcut(z, N_BINS, labels=False, duplicates="drop")
    df = pd.DataFrame({"decil": bins + 1, "re": re})
    g = df.groupby("decil")["re"]
    return pd.DataFrame({"decil": g.mean().index, "n": g.size().to_numpy(), "media": g.mean().to_numpy(),
                         "ee": (g.std(ddof=1) / np.sqrt(g.size())).to_numpy()})


def checks(table: pd.DataFrame, frame: pd.DataFrame, w: np.ndarray) -> tuple[pd.DataFrame, ...]:
    """Curvature rows (Holm across all), decile rows and one Moran row per model; frame and w in muni order."""
    curv, dec, mor = [], [], []
    for model, g in table.groupby("modelo", sort=False):
        g = g.set_index("muni_2002").loc[frame["muni_2002"]]
        re = g["re"].to_numpy()
        i, p = spatial.moran_test(re, w, spatial.N_PERM, spatial.SEED)
        mor.append({"modelo": model, "moran_i": i, "p_permutacion": p})
        for c in part2.NODES[model.removesuffix("_directo")]:
            z = frame[c].to_numpy()
            curv.append({"modelo": model, "termino": c} | curvature(re, z))
            dec.append(deciles(re, z).assign(modelo=model, termino=c))
    cv = pd.DataFrame(curv)
    cv["p_holm"] = multipletests(cv["p_cuadrado"], method="holm")[1]
    cv["curvatura"] = cv["p_holm"] < 0.05
    return cv, pd.concat(dec, ignore_index=True), pd.DataFrame(mor)


def main(argv: list[str]) -> int:
    """CLI: dataset geo themes neighbours r_script out_dir; writes curvatura, deciles and moran tables."""
    data_csv, geo_csv, themes_json, nb_csv, r_script, out_dir = (Path(a) for a in argv)
    frame = part2.model_frame(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(themes_json))
    table = re_table(frame, part2.model_specs(), r_script, nb_csv)
    w = spatial.weights(pd.read_csv(nb_csv), frame["muni_2002"].tolist(), spatial.CAP_KM)
    cv, dec, mor = checks(table, frame, w)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "efectos.csv", index=False)
    cv.to_csv(out / "curvatura.csv", index=False)
    dec.to_csv(out / "deciles.csv", index=False)
    mor.to_csv(out / "moran.csv", index=False)
    print(json.dumps({"modelos": len(mor), "curvatura": int(cv["curvatura"].sum()),
                      "moran_p05": int((mor["p_permutacion"] < 0.05).sum())}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.
- Do not run `python -m` on any module in `src/`; the judge runs the full data.
- The test file takes about a minute: one test fits a real R model.

## Rules
- Only create `src/residual_checks.py`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_residual_checks.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
