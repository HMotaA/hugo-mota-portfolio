# Brief B-005: outcome-free checks of the causal diagram (exact-code brief: the statistics are pre-registered decisions)

## Goal
Create `src/dagchecks.py`. The tests in `tests/test_dagchecks.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_dagchecks.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/` or any file in `src/` other than the names below.**
  You may import `build_indices` and `load_config` from `src.themes` (signatures:
  `build_indices(data: pd.DataFrame, config: dict, fit_rows: pd.Series) -> tuple[pd.DataFrame, dict]`,
  `load_config(path: Path) -> dict`).

## Context
The causal diagram implies that some pairs of 2002 municipal measures are unrelated once others are held fixed. Each
check is a partial correlation with a department-cluster bootstrap, an effective sample size from the intra-class
correlation, a power figure, and Holm correction across all rows. No outcome is read.

## The module, written out (copy it; the algorithm is the specification)
```python
"""Outcome-free checks of the causal diagram: partial correlations, cluster bootstrap, effective n, power, Holm."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from src.themes import build_indices, load_config

SEED = 20261208
N_BOOT = 2000
RHO = 0.3
ALPHA = 0.05


def residual(y: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Residual of y after least squares on an intercept plus the columns of z (z may have 0 columns)."""
    a = np.column_stack([np.ones(len(y)), z])
    coef, *_ = np.linalg.lstsq(a, y, rcond=None)
    return y - a @ coef


def icc(r: np.ndarray, groups: np.ndarray) -> float:
    """One-way ANOVA intra-class correlation of r by group (unbalanced n0), floored at 0."""
    df = pd.DataFrame({"r": r, "g": groups})
    k = df.groupby("g").size()
    n, g = len(df), len(k)
    n0 = (n - float((k ** 2).sum()) / n) / (g - 1)
    means = df.groupby("g")["r"].mean()
    msb = float((k * (means - df["r"].mean()) ** 2).sum()) / (g - 1)
    msw = float(((df["r"] - df.groupby("g")["r"].transform("mean")) ** 2).sum()) / (n - g)
    return max(0.0, (msb - msw) / (msb + (n0 - 1) * msw))


def power(n_eff: float, k: int) -> float:
    """Power of a two-sided 5% Fisher-z test to detect partial r = RHO with effective n and k conditioning columns."""
    dof = n_eff - k - 3
    if dof <= 0:
        return 0.0
    return float(stats.norm.cdf(np.sqrt(dof) * np.arctanh(RHO) - stats.norm.ppf(1 - ALPHA / 2)))


def boot_rows(groups: np.ndarray, n_boot: int, seed: int) -> list[np.ndarray]:
    """Department-cluster bootstrap: each draw resamples sorted groups with replacement and stacks their row indices."""
    rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(1)[0])
    levels = np.array(sorted(set(groups.tolist())))
    members = {lv: np.flatnonzero(groups == lv) for lv in levels}
    return [np.concatenate([members[lv] for lv in rng.choice(levels, len(levels), replace=True)])
            for _ in range(n_boot)]


def run_checks(x: pd.DataFrame, nodes: dict, implications: list, boots: list[np.ndarray]) -> pd.DataFrame:
    """One row per variable pair of every implication: partial r, effective n, power, bootstrap p and 95% interval."""
    groups = x["departamento"].to_numpy()
    rows = []
    for a, b, given in implications:
        zcols = [c for node in given for c in nodes[node]]
        z = x[zcols].to_numpy(dtype="float64")
        for va in nodes[a]:
            for vb in nodes[b]:
                ya, yb = x[va].to_numpy(dtype="float64"), x[vb].to_numpy(dtype="float64")
                ra, rb = residual(ya, z), residual(yb, z)
                r = float(np.corrcoef(ra, rb)[0, 1])
                m = len(x) / len(set(groups.tolist()))
                rho_icc = max(icc(ra, groups), icc(rb, groups))
                n_eff = len(x) / (1 + (m - 1) * rho_icc)
                bs = np.array([np.corrcoef(residual(ya[i], z[i]), residual(yb[i], z[i]))[0, 1] for i in boots])
                p = min(1.0, 2 * min(float((bs <= 0).mean()), float((bs >= 0).mean())))
                rows.append({"nodo_a": a, "nodo_b": b, "var_a": va, "var_b": vb, "dado": "+".join(given),
                             "r_parcial": round(r, 4), "n_efectivo": round(n_eff, 2),
                             "potencia": round(power(n_eff, len(zcols)), 4), "p_boot": max(p, 1 / len(boots)),
                             "ic_inf": round(float(np.quantile(bs, 0.025)), 4),
                             "ic_sup": round(float(np.quantile(bs, 0.975)), 4)})
    out = pd.DataFrame(rows)
    out["falla_holm"] = multipletests(out["p_boot"], alpha=ALPHA, method="holm")[0]
    out["falla_sin_ajuste"] = out["p_boot"] < ALPHA
    out["estado"] = np.where(out["falla_holm"], "falla", np.where(out["potencia"] >= 0.8, "pasa", "no informativa"))
    return out


def main(argv: list[str]) -> int:
    """CLI: dataset_csv geo_csv themes_json implications_json out_csv; runs rounds 1 and 2, prints a JSON summary."""
    data_csv, geo_csv, themes_json, imp_json, out_csv = (Path(a) for a in argv)
    data = pd.read_csv(data_csv)
    idx, _ = build_indices(data, load_config(themes_json), pd.Series(True, index=data.index))
    geo = pd.read_csv(geo_csv)[["muni_2002", "dist_capital_km", "dist_frontera_mx_km"]]
    x = idx.merge(geo, on="muni_2002", how="left", validate="one_to_one")
    x["emig_previa_1992_2002_pct"] = data["emig_previa_1992_2002_pct"].to_numpy()
    x["departamento"] = data["departamento"].to_numpy()
    cfg = json.loads(imp_json.read_text(encoding="utf-8"))
    boots = boot_rows(x["departamento"].to_numpy(), N_BOOT, SEED)
    parts = []
    for rnd in ["round_1", "round_2"]:
        res = run_checks(x, cfg["nodes"], cfg[rnd], boots)
        res.insert(0, "ronda", int(rnd[-1]))
        parts.append(res)
    out = pd.concat(parts, ignore_index=True)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_csv, index=False)
    summary = {f"ronda_{k}": out[out["ronda"] == k]["estado"].value_counts().to_dict() for k in (1, 2)}
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## Known pitfalls
- The bootstrap resamples whole departments, never single rows.
- Holm runs across **all** rows; a failure counts at any power; a non-failure with power below 0.8 is
  "no informativa", never "pasa".

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/dagchecks.py`. No other file.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_dagchecks.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
