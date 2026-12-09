# Brief B-008: prediction model (c), the primary multilevel model with its spatial term (exact-code brief: every modelling choice is a pre-registered decision)

## Goal
Create `src/predict_glmm.py` and `src/glmm_pred.R` exactly as written below. The tests in `tests/test_predict_glmm.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_predict_glmm.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/` or any file in `src/`.** `src.predict_base` already exists: `INPUTS` (list of 12 column names), `interval(eta, sd) -> pd.DataFrame`, `standardise(tr, te, cols) -> tuple[np.ndarray, np.ndarray]`.

## Context
Model (c) is fitted in R (`mgcv`) on the training departments with department, municipality and spatial effects, and predicts the held-out department from its fixed part only, with a 90% interval.

## File: `src/predict_glmm.py` (copy exactly)
```python
"""Prediction model (c): the primary multilevel model with its spatial term, fitted in R (amendment 3 item 6)."""

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from src.predict_base import INPUTS, interval, standardise


def model_c(tr: pd.DataFrame, te: pd.DataFrame, r_script: Path, neighbours: Path) -> pd.DataFrame:
    """Predict (c): primary multilevel model with spatial term (R), fixed part only; interval variance from R."""
    xtr, xte = standardise(tr, te, INPUTS)
    a = tr[["muni_2002", "departamento", "y", "n"]].join(pd.DataFrame(xtr, columns=INPUTS))
    b = te[["muni_2002", "departamento", "y", "n"]].join(pd.DataFrame(xte, columns=INPUTS))
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        a.to_csv(t / "tr.csv", index=False)
        b.to_csv(t / "te.csv", index=False)
        subprocess.run(["Rscript", str(r_script), str(t / "tr.csv"), str(t / "te.csv"), str(neighbours),
                        str(t / "o.csv"), ",".join(INPUTS)], check=True, capture_output=True)
        o = pd.read_csv(t / "o.csv")
    return interval(o["eta"].to_numpy(), np.sqrt(o["var"].to_numpy()))
```

## File: `src/glmm_pred.R` (copy exactly)
```r
# Fit the primary binomial multilevel model with a spatial term on training municipalities; predict held-out ones
# from the fixed part only, with a 90% interval variance (prereg amendment 3, item 6).
# Usage: Rscript glmm_pred.R train.csv test.csv neighbours.csv out.csv term1,term2,...
suppressMessages(library(mgcv))
a <- commandArgs(trailingOnly = TRUE)
tr <- read.csv(a[1])
te <- read.csv(a[2])
e <- read.csv(a[3])
terms <- strsplit(a[5], ",")[[1]]
tr$departamento <- factor(tr$departamento)
tr$muni <- factor(tr$muni_2002)
tr$sp <- tr$muni
lv <- levels(tr$muni)
e <- e[e$km <= 100 & e$muni_a %in% tr$muni_2002 & e$muni_b %in% tr$muni_2002, ]
nb <- lapply(lv, function(m) {
  m <- as.integer(m)
  match(as.character(c(e$muni_b[e$muni_a == m], e$muni_a[e$muni_b == m])), lv)
})
names(nb) <- lv
f <- as.formula(paste("cbind(y, n - y) ~", paste(terms, collapse = " + "),
                      "+ s(departamento, bs = 're') + s(muni, bs = 're') + s(sp, bs = 'mrf', xt = list(nb = nb))"))
fit <- gam(f, family = binomial, data = tr, method = "REML")
nd <- te
nd$departamento <- factor(rep(levels(tr$departamento)[1], nrow(te)), levels = levels(tr$departamento))
nd$muni <- factor(rep(lv[1], nrow(te)), levels = lv)
nd$sp <- nd$muni
X <- predict(fit, newdata = nd, type = "lpmatrix")
fixed <- !grepl("^s\\(", colnames(X))
Xf <- X[, fixed, drop = FALSE]
eta <- drop(Xf %*% coef(fit)[fixed])
var_fixed <- rowSums((Xf %*% fit$Vp[fixed, fixed]) * Xf)
vc <- gam.vcomp(fit)
sp_fit <- predict(fit, type = "terms")[, "s(sp)"]
var_total <- var_fixed + vc["s(departamento)", 1]^2 + vc["s(muni)", 1]^2 + var(sp_fit)
write.csv(data.frame(muni_2002 = te$muni_2002, eta = eta, var = var_total), a[4], row.names = FALSE)
```

## How to work
- Write each file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.
- **Do not run `python -m src.compare` or any `main`**: the full run takes many minutes; the judge runs it.

## Rules
- Only create `src/predict_glmm.py` and `src/glmm_pred.R`. No other file.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_predict_glmm.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
