# Brief B-038: Part 4 logistic odds ratios in R (exact-code brief)

## Goal
Create `src/part4_coef.R` exactly as written below. The tests in `tests/test_part4_coef.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_coef.py`, `tests/test_src_hygiene.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`.

## Context
Part 4 reports the core logistic model's fixed effects as odds ratios ("associations adjusted for the other listed
traits"), fitted on all development cells with department and municipality random intercepts, with 95% intervals from
mgcv's Bayesian covariance.

## File: `src/part4_coef.R` (copy exactly; end the file with a newline)
```r
# Part 4 logistic coefficients: the core model of part4_glm.R (department and municipality random intercepts) on
# all development cells, its fixed effects as odds ratios with 95% intervals from mgcv's Bayesian covariance (Vp).
# Usage: Rscript part4_coef.R train.csv coef.csv info.json keys
#   keys: comma list of the categorical cell keys (factors; reference = first level in sorted order).
#   coef.csv: termino, estimado, ee, or, or_inf, or_sup (no intercept). info.json: seconds, convergence, smooth terms, rows.
suppressMessages(library(mgcv))
args <- commandArgs(trailingOnly = TRUE)
inputs <- c("Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
            "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km")
keys <- strsplit(args[4], ",")[[1]]
tr <- read.csv(args[1])
for (k in c(keys, "dep", "muni_2002")) tr[[k]] <- factor(tr[[k]])
f <- as.formula(paste("cbind(ev, py - ev) ~",
                      paste(c(keys, inputs, "s(dep, bs = \"re\")", "s(muni_2002, bs = \"re\")"), collapse = " + ")))
t0 <- proc.time()[["elapsed"]]
fit <- bam(f, family = binomial, data = tr, method = "fREML", discrete = TRUE, nthreads = 8)
secs <- proc.time()[["elapsed"]] - t0
k <- seq_len(fit$nsdf)[-1]
b <- coef(fit)[k]
se <- sqrt(diag(vcov(fit))[k])
write.csv(data.frame(termino = names(b), estimado = b, ee = se, or = exp(b), or_inf = exp(b - 1.96 * se),
                     or_sup = exp(b + 1.96 * se)), args[2], row.names = FALSE)
writeLines(sprintf("{\"segundos\": %.1f, \"convergio\": %s, \"suaves\": %d, \"filas\": %d}", secs,
                   tolower(as.character(fit$converged)), length(fit$smooth), nrow(tr)), args[3])
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/part4_coef.R`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_coef.py tests/test_src_hygiene.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
