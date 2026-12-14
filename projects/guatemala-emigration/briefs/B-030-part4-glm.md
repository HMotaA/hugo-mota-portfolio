# Brief B-030: Part 4 logistic model in R (exact-code brief)

## Goal
Create `src/part4_glm.R` exactly as written below. The tests in `tests/test_part4_glm.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_part4_glm.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`.** Do not open other files in `src/`.
- **Do not run the script on real data**; the judge runs it.

## Context
Part 4's logistic model: a binomial model on person-year cells with a department random intercept and, if the timing
run allows, a municipality one. It is fitted on the training departments and predicts held-out cells with the random
intercepts set to 0. The tests call it through `Rscript` on synthetic cells from a known model.

## File: `src/part4_glm.R` (copy exactly; end the file with a newline)
```r
# Part 4 logistic model: mgcv bam, binomial on person-year cells, department random intercept (and optionally a
# municipality one). Fits on training cells, predicts held-out cells with every random intercept set to 0.
# Usage: Rscript part4_glm.R train.csv test.csv pred.csv info.json muni_re keys
#   muni_re: TRUE adds s(muni_2002, bs = "re"); keys: comma list of the categorical cell keys (factors).
#   test.csv with no rows: fit only (the timing run). info.json: seconds, convergence, smooth terms, row counts.
suppressMessages(library(mgcv))
args <- commandArgs(trailingOnly = TRUE)
inputs <- c("Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
            "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km")
keys <- strsplit(args[6], ",")[[1]]
tr <- read.csv(args[1])
for (k in c(keys, "dep", "muni_2002")) tr[[k]] <- factor(tr[[k]])
re <- "s(dep, bs = \"re\")"
if (args[5] == "TRUE") re <- c(re, "s(muni_2002, bs = \"re\")")
f <- as.formula(paste("cbind(ev, py - ev) ~", paste(c(keys, inputs, re), collapse = " + ")))
t0 <- proc.time()[["elapsed"]]
fit <- bam(f, family = binomial, data = tr, method = "fREML", discrete = TRUE, nthreads = 8)
secs <- proc.time()[["elapsed"]] - t0
te <- read.csv(args[2])
if (nrow(te) > 0) {
  for (k in keys) te[[k]] <- factor(te[[k]], levels = levels(tr[[k]]))
  te$dep <- factor(levels(tr$dep)[1], levels = levels(tr$dep))
  te$muni_2002 <- factor(levels(tr$muni_2002)[1], levels = levels(tr$muni_2002))
  p <- predict(fit, te, type = "response", exclude = c("s(dep)", "s(muni_2002)"))
  write.csv(data.frame(p = as.numeric(p)), args[3], row.names = FALSE)
}
writeLines(sprintf(paste0("{\"segundos\": %.1f, \"convergio\": %s, \"suaves\": %d, ",
                          "\"filas_entrenamiento\": %d, \"filas_prueba\": %d}"),
                   secs, tolower(as.character(fit$converged)), length(fit$smooth), nrow(tr), nrow(te)), args[4])
```

## How to work
- Write the file once with the write tool, exactly as above; then run the checks. Fix only what a check reports,
  with small targeted edits. Keep your reasoning short.
- Run commands from the current folder; don't `cd`.

## Rules
- Only create `src/part4_glm.R`. No other file. Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m pytest -q tests/test_part4_glm.py` and
  `/opt/anaconda3/bin/python3 -m ruff check src tests`
