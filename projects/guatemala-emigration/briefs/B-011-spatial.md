# Brief B-011: the spatial step: Moran's I and the per-theme spatial sensitivity (exact-code brief: every choice is pre-registered or disclosed)

## Goal
Create `src/spatial.py` and `src/spatial.R` exactly as written below. The tests in `tests/test_spatial.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_spatial.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/` or any file in `src/`.** These already exist:
  `src.part2.model_frame(data, geo, config) -> pd.DataFrame`, `src.part2.model_specs() -> list[tuple[str, list[str]]]`,
  `src.predict_base.INPUTS` (12 column names), `src.themes.load_config(path) -> dict`.

## Context
The pre-registration says: if neighbouring municipalities stay alike after the department effect (Moran's I on the
primary model's municipality effects, permutation p < 0.05), a spatial term is added. This file computes that check
and refits each theme's model once with the spatial term, as a disclosed sensitivity analysis.

## File: `src/spatial.R` (copy exactly; end the file with a newline)
```r
# Spatial step of the pre-registration (amendment 2 item 3): mode "re" fits the primary model without a spatial term
# and writes each municipality's random effect; mode "sens" fits one model with the spatial term and writes the
# estimates of its terms (the per-theme sensitivity of docs/results-part2.md).
# Usage: Rscript spatial.R re   data.csv neighbours.csv out.csv term1,term2,...
#        Rscript spatial.R sens data.csv neighbours.csv out.csv term1,term2,... model_name
suppressMessages(library(mgcv))
a <- commandArgs(trailingOnly = TRUE)
d <- read.csv(a[2])
d$departamento <- factor(d$departamento)
d$muni <- factor(d$muni_2002)
d$sp <- d$muni
terms <- strsplit(a[5], ",")[[1]]
base <- paste("cbind(y, n - y) ~", paste(terms, collapse = " + "), "+ s(departamento, bs = 're') + s(muni, bs = 're')")
if (a[1] == "re") {
  fit <- gam(as.formula(base), family = binomial, data = d, method = "REML")
  re <- coef(fit)[grep("^s\\(muni\\)", names(coef(fit)))]
  write.csv(data.frame(muni_2002 = as.integer(levels(d$muni)), re = unname(re)), a[4], row.names = FALSE)
} else {
  lv <- levels(d$muni)
  e <- read.csv(a[3])
  e <- e[e$km <= 100 & e$muni_a %in% d$muni_2002 & e$muni_b %in% d$muni_2002, ]
  nb <- lapply(lv, function(m) {
    m <- as.integer(m)
    match(as.character(c(e$muni_b[e$muni_a == m], e$muni_a[e$muni_b == m])), lv)
  })
  names(nb) <- lv
  fit <- gam(as.formula(paste(base, "+ s(sp, bs = 'mrf', xt = list(nb = nb))")), family = binomial, data = d,
             method = "REML")
  se <- sqrt(diag(fit$Vp))
  names(se) <- names(coef(fit))
  edf <- summary(fit)$s.table["s(sp)", "edf"]
  write.csv(data.frame(modelo = a[6], termino = terms, estimado = unname(coef(fit)[terms]), ee = unname(se[terms]),
                       edf_espacial = edf), a[4], row.names = FALSE)
}
```

## File: `src/spatial.py` (copy exactly; end the file with a newline)
```python
"""Spatial step (prereg amendment 2 item 3): Moran's I on municipality effects; per-theme spatial sensitivity."""

import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from src.part2 import model_frame, model_specs
from src.predict_base import INPUTS
from src.themes import load_config

SEED = 20261208
N_PERM = 999
CAP_KM = 100.0
WORKERS = 6


def weights(edges: pd.DataFrame, ids: list[int], cap_km: float) -> np.ndarray:
    """Row-standardised symmetric neighbour matrix over ids, dropping edges longer than cap_km."""
    pos = {m: i for i, m in enumerate(ids)}
    e = edges[(edges["km"] <= cap_km) & edges["muni_a"].isin(pos) & edges["muni_b"].isin(pos)]
    w = np.zeros((len(ids), len(ids)))
    for a, b in zip(e["muni_a"], e["muni_b"], strict=True):
        w[pos[a], pos[b]] = w[pos[b], pos[a]] = 1.0
    if (w.sum(axis=1) == 0).any():
        raise ValueError("municipality without neighbours")
    return w / w.sum(axis=1, keepdims=True)


def moran(z: np.ndarray, w: np.ndarray) -> float:
    """Moran's I of z under weights w."""
    c = z - z.mean()
    return float(len(z) / w.sum() * (c @ w @ c) / (c @ c))


def moran_test(z: np.ndarray, w: np.ndarray, n_perm: int, seed: int) -> tuple[float, float]:
    """Moran's I and its one-sided permutation p-value (seed stream 4): (1 + #{I_perm >= I}) / (n_perm + 1)."""
    rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(5)[4])
    i = moran(z, w)
    perm = np.array([moran(rng.permutation(z), w) for _ in range(n_perm)])
    return i, float((1 + (perm >= i).sum()) / (n_perm + 1))


def run_r(r_script: Path, mode: str, frame: pd.DataFrame, neighbours: Path, terms: list[str],
          name: str = "") -> pd.DataFrame:
    """Run the R script in one mode on a temporary copy of the frame; return its table."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        frame.to_csv(t / "d.csv", index=False)
        cmd = ["Rscript", str(r_script), mode, str(t / "d.csv"), str(neighbours), str(t / "o.csv"), ",".join(terms)]
        subprocess.run(cmd + ([name] if name else []), check=True, capture_output=True)
        return pd.read_csv(t / "o.csv")


def main(argv: list[str]) -> int:
    """CLI: dataset geo themes neighbours r_script out_dir; writes moran.json and sensibilidad_espacial.csv."""
    data_csv, geo_csv, themes_json, nb_csv, r_script, out_dir = (Path(a) for a in argv)
    frame = model_frame(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(themes_json))
    edges = pd.read_csv(nb_csv)
    re = run_r(r_script, "re", frame, nb_csv, INPUTS)
    w = weights(edges, re["muni_2002"].tolist(), CAP_KM)
    i, p = moran_test(re["re"].to_numpy(), w, N_PERM, SEED)
    os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"], "1"))
    specs = model_specs()[:10]
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        sens = list(pool.map(lambda s: run_r(r_script, "sens", frame, nb_csv, s[1], s[0]), specs))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    summary = {"moran_i": round(i, 6), "p_permutacion": p, "enlaces": int((w > 0).sum() // 2), "municipios": len(w),
               "dispara": bool(p < 0.05)}
    (out / "moran.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    pd.concat(sens, ignore_index=True).to_csv(out / "sensibilidad_espacial.csv", index=False)
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## How to work
- Write each file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.
- **Do not run `python -m src.spatial` or `main`**: the full run takes several minutes; the judge runs it.

## Rules
- Only create `src/spatial.py` and `src/spatial.R`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_spatial.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
