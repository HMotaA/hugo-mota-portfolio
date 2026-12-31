# Part 4 logistic model: mgcv bam, binomial on person-year cells, department random intercept (and optionally a
# municipality one). Fits on training cells, predicts held-out cells with every random intercept set to 0.
# Usage: Rscript part4_glm.R train.csv test.csv pred.csv info.json muni_re keys
#   muni_re: TRUE adds s(muni_2002, bs = "re"); keys: comma list of the categorical cell keys (factors).
#   test.csv with no rows: fit only (the timing run). info.json: seconds, convergence, smooth terms, row counts.
suppressMessages(library(mgcv))
# Rscript writes a space of its own path as "~+~"
here <- gsub("~+~", " ", sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1]), fixed = TRUE)
source(file.path(dirname(here), "fit_check.R"))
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
# Known fault (2026-12-26): this call loses the department variance on many sparse rows and still reports convergence.
# Use docs/checks/part4-variance/fit.R for any new fit; this one is kept because it made the published numbers.
fit <- bam(f, family = binomial, data = tr, method = "fREML", discrete = TRUE, nthreads = 8)
secs <- proc.time()[["elapsed"]] - t0
check_fit(fit, "part 4 logistic")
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
