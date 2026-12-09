# Brief B-006: one binomial multilevel model per theme, and its stability (exact-code brief: every modelling choice is a pre-registered decision)

## Goal
Create `src/part2.py` and `src/glmm.R` exactly as written below. The tests in `tests/test_part2.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part2.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/` or any file in `src/`.** `src.themes` already
  exists and gives `build_indices(data, config, fit_rows) -> tuple[pd.DataFrame, dict]` and
  `load_config(path) -> dict`.

## Context
For each theme of the causal diagram, a binomial multilevel model (R `mgcv`, department and municipality random
effects) estimates its link with 2008–2018 emigration, holding its measured parents and their department means fixed.
Stability refits each model 200 times with three departments left out.

## File 1: `src/glmm.R` (copy exactly)
```r
# Fit binomial multilevel models (mgcv, REML), one per line of a spec file ("name<TAB>term1,term2,...").
# Writes one row per model term: estimate, standard error (Bayesian covariance Vp), department and municipality SDs.
# Usage: Rscript glmm.R data.csv spec.tsv out.csv engine   (engine: "gam" = gam REML, "bam" = bam fREML)
suppressMessages(library(mgcv))
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1])
d$departamento <- factor(d$departamento)
d$muni <- factor(d$muni_2002)
spec <- read.delim(args[2], header = FALSE, col.names = c("name", "terms"), stringsAsFactors = FALSE)
rows <- list()
for (i in seq_len(nrow(spec))) {
  terms <- strsplit(spec$terms[i], ",")[[1]]
  f <- as.formula(paste("cbind(y, n - y) ~", paste(terms, collapse = " + "),
                        "+ s(departamento, bs = 're') + s(muni, bs = 're')"))
  fit <- if (args[4] == "bam") bam(f, family = binomial, data = d, method = "fREML") else
    gam(f, family = binomial, data = d, method = "REML")
  se <- sqrt(diag(fit$Vp))
  names(se) <- names(coef(fit))
  vc <- gam.vcomp(fit)
  for (t in terms) {
    rows[[length(rows) + 1]] <- data.frame(modelo = spec$name[i], termino = t, estimado = unname(coef(fit)[t]),
                                           ee = unname(se[t]), sd_dep = unname(vc[1, 1]), sd_muni = unname(vc[2, 1]))
  }
}
write.csv(do.call(rbind, rows), args[3], row.names = FALSE)
```

## File 2: `src/part2.py` (copy exactly)
```python
"""Part 2: one binomial multilevel model per theme (pre-registration §3), with department means, and its stability."""

import itertools
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from src.themes import build_indices, load_config

SEED = 20261208
N_SUB = 200
DROP = 3
WORKERS = 8
EARLIER = "emig_previa_1992_2002_pct"
NODES = {
    "Geography": ["dist_capital_km", "dist_frontera_mx_km"], "Identity": ["Identity__maya", "Identity__idioma_maya"],
    "Urban": ["Urban__urbana"], "Earlier": [EARLIER], "Age": ["Age"], "Education": ["Education"], "Farm": ["Farm"],
    "Labour": ["Labour"], "Housing": ["Housing"], "Services": ["Services"],
}
PARENTS = {
    "Geography": [], "Identity": ["Geography"], "Urban": ["Earlier", "Geography"], "Earlier": ["Geography", "Identity"],
    "Age": ["Earlier", "Identity", "Urban"], "Education": ["Earlier", "Identity", "Urban"],
    "Farm": ["Earlier", "Geography", "Identity", "Urban"], "Labour": ["Earlier", "Education", "Farm", "Urban"],
    "Housing": ["Earlier", "Farm", "Identity", "Urban"], "Services": ["Earlier", "Identity", "Urban"],
}
EFFECT = "efecto total, dentro de departamentos"
WITHIN = "asociación ajustada, dentro de departamentos"
LABEL = {
    "Geography": EFFECT, "Identity": EFFECT, "Urban": EFFECT, "Labour": EFFECT,
    "Earlier": "asociación ajustada, entre 18 departamentos",
    "Education": WITHIN, "Housing": WITHIN, "Services": WITHIN, "Farm": WITHIN, "Age": WITHIN,
}


def model_frame(data: pd.DataFrame, geo: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Z-scored inputs (development fit), department means of municipal inputs, outcome counts and keys."""
    idx, _ = build_indices(data, config, pd.Series(True, index=data.index))
    x = idx.merge(geo[["muni_2002", "dist_capital_km", "dist_frontera_mx_km"]], on="muni_2002", how="left",
                  validate="one_to_one")
    x[EARLIER] = data[EARLIER].to_numpy()
    cols = [c for node in NODES.values() for c in node]
    for c in cols:
        x[c] = (x[c] - x[c].mean()) / x[c].std(ddof=0)
    x["departamento"] = data["departamento"].to_numpy()
    for c in cols:
        if c != EARLIER:
            x["m_" + c] = x.groupby("departamento")[c].transform("mean")
    x["y"] = data["hogares_emig_2008_2018"].to_numpy()
    x["n"] = data["hogares"].to_numpy()
    return x


def model_specs() -> list[tuple[str, list[str]]]:
    """One (name, terms) per theme: its variables, its parents' variables, department means; plus two direct models."""
    specs = []
    for theme, parents in PARENTS.items():
        vars_ = NODES[theme] + [c for p in parents for c in NODES[p]]
        specs.append((theme, vars_ + ["m_" + c for c in vars_ if c != EARLIER]))
    for theme in ["Geography", "Identity"]:
        vars_ = NODES[theme] + [c for p in PARENTS[theme] for c in NODES[p]] + [EARLIER]
        specs.append((theme + "_directo", vars_ + ["m_" + c for c in vars_ if c != EARLIER]))
    return specs


def fit(frame: pd.DataFrame, specs: list[tuple[str, list[str]]], r_script: Path, engine: str) -> pd.DataFrame:
    """Write the frame and spec to a temporary folder, run the R fitter with the engine, return its table."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        frame.to_csv(t / "d.csv", index=False)
        (t / "s.tsv").write_text("".join(f"{n}\t{','.join(v)}\n" for n, v in specs), encoding="utf-8")
        subprocess.run(["Rscript", str(r_script), str(t / "d.csv"), str(t / "s.tsv"), str(t / "o.csv"), engine],
                       check=True, capture_output=True)
        return pd.read_csv(t / "o.csv")


def subsets(depts: list[int], n_sub: int, drop: int, seed: int) -> list[tuple[int, ...]]:
    """n_sub distinct department triples to drop, drawn without repeats from all combinations (seed stream 2)."""
    combos = list(itertools.combinations(sorted(depts), drop))
    rng = np.random.default_rng(np.random.SeedSequence(seed).spawn(3)[2])
    pick = rng.choice(len(combos), n_sub, replace=False)
    return [combos[i] for i in sorted(pick)]


def summarise(main: pd.DataFrame, subs: list[pd.DataFrame], specs: list[tuple[str, list[str]]]) -> pd.DataFrame:
    """Keep each model's own variables; add 95% interval, label, sign-agreement share and the stability call."""
    own = {name: set(NODES[name.replace("_directo", "")]) for name, _ in specs}
    m = main[[t in own[mo] for mo, t in zip(main["modelo"], main["termino"], strict=True)]].copy()
    m["ic_inf"] = m["estimado"] - 1.959963984540054 * m["ee"]
    m["ic_sup"] = m["estimado"] + 1.959963984540054 * m["ee"]
    m["etiqueta"] = [LABEL[mo.replace("_directo", "")] + (" (directo, con emigración previa)" if "_directo" in mo
                     else "") for mo in m["modelo"]]
    agree = []
    for _, r in m.iterrows():
        signs = [np.sign(s.loc[(s["modelo"] == r["modelo"]) & (s["termino"] == r["termino"]), "estimado"].iloc[0])
                 for s in subs]
        agree.append(float(np.mean(np.array(signs) == np.sign(r["estimado"]))))
    m["signo_estable"] = agree
    m["estable"] = ((m["ic_inf"] > 0) | (m["ic_sup"] < 0)) & (m["signo_estable"] >= 0.8)
    return m.reset_index(drop=True)


def main(argv: list[str]) -> int:
    """CLI: dataset_csv geo_csv themes_json r_script out_csv; prints a one-line JSON summary."""
    data_csv, geo_csv, themes_json, r_script, out_csv = (Path(a) for a in argv)
    data = pd.read_csv(data_csv)
    frame = model_frame(data, pd.read_csv(geo_csv), load_config(themes_json))
    specs = model_specs()
    main_fit = fit(frame, specs, r_script, "gam")
    drops = subsets(sorted(frame["departamento"].unique().tolist()), N_SUB, DROP, SEED)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        subs = list(pool.map(lambda dr: fit(frame[~frame["departamento"].isin(dr)], specs, r_script, "bam"), drops))
    out = summarise(main_fit, subs, specs)
    out.to_csv(out_csv, index=False)
    print(json.dumps({"filas": len(out), "estables": int(out["estable"].sum())}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## Known pitfalls
- `fit` passes the engine (`"gam"` or `"bam"`) as the fourth argument to the R script.
- Department means are never made for the earlier-emigration column.

## How to work
- Write each file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.
- **Do not run `python -m src.part2` or `main`**: the full run takes many minutes; the judge runs it.

## Rules
- Only create `src/part2.py` and `src/glmm.R`. No other file.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part2.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
