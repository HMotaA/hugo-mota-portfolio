# Part 4 logistic coefficients: the core model of part4_glm.R (department and municipality random intercepts) on
# all development cells, its fixed effects as odds ratios with 95% intervals from mgcv's Bayesian covariance (Vp).
# Usage: Rscript part4_coef.R train.csv coef.csv info.json keys
#   keys: comma list of the categorical cell keys (factors; reference = first level in sorted order).
#   coef.csv: termino, estimado, ee, or, or_inf, or_sup (no intercept). info.json: seconds, convergence, smooth terms, rows.
suppressMessages(library(mgcv))
# Rscript writes a space of its own path as "~+~"
here <- gsub("~+~", " ", sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1]), fixed = TRUE)
source(file.path(dirname(here), "fit_check.R"))
args <- commandArgs(trailingOnly = TRUE)
inputs <- c("Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
            "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km")
keys <- strsplit(args[4], ",")[[1]]
tr <- read.csv(args[1])
for (k in c(keys, "dep", "muni_2002")) tr[[k]] <- factor(tr[[k]])
f <- as.formula(paste("cbind(ev, py - ev) ~",
                      paste(c(keys, inputs, "s(dep, bs = \"re\")", "s(muni_2002, bs = \"re\")"), collapse = " + ")))
t0 <- proc.time()[["elapsed"]]
# Known fault (2026-12-26): this call loses the department variance on many sparse rows and still reports convergence.
# Use docs/checks/part4-variance/fit.R for any new fit; this one is kept because it made the published numbers.
fit <- bam(f, family = binomial, data = tr, method = "fREML", discrete = TRUE, nthreads = 8)
secs <- proc.time()[["elapsed"]] - t0
check_fit(fit, "part 4 logistic")
k <- seq_len(fit$nsdf)[-1]
b <- coef(fit)[k]
se <- sqrt(diag(vcov(fit))[k])
write.csv(data.frame(termino = names(b), estimado = b, ee = se, or = exp(b), or_inf = exp(b - 1.96 * se),
                     or_sup = exp(b + 1.96 * se)), args[2], row.names = FALSE)
writeLines(sprintf("{\"segundos\": %.1f, \"convergio\": %s, \"suaves\": %d, \"filas\": %d}", secs,
                   tolower(as.character(fit$converged)), length(fit$smooth), nrow(tr)), args[3])
