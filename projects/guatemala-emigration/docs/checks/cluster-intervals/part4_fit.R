# One fit of src/part4_coef.R's model, without one department or with one more term: a slope that may differ by department.
# Usage: Rscript part4_fit.R train.csv out.csv keys left_out slope
#   left_out: a department code, or 0 for none. slope: "none", "mujer" (women against men) or the name of a 2002 input.
#   out.csv: termino, estimado, ee, sd_pendiente, convergio, segundos.
suppressMessages(library(mgcv))
args <- commandArgs(trailingOnly = TRUE)
inputs <- c("Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
            "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km")
keys <- strsplit(args[3], ",")[[1]]
tr <- read.csv(args[1])
tr <- tr[tr$dep != as.integer(args[4]), ]
tr$mujer <- as.numeric(tr$sex == 2)
for (k in c(keys, "dep", "muni_2002")) tr[[k]] <- factor(tr[[k]])
terms <- c(keys, inputs, "s(dep, bs = \"re\")", "s(muni_2002, bs = \"re\")")
if (args[5] != "none") terms <- c(terms, paste0("s(dep, by = ", args[5], ", bs = \"re\")"))
f <- as.formula(paste("cbind(ev, py - ev) ~", paste(terms, collapse = " + ")))
t0 <- proc.time()[["elapsed"]]
fit <- bam(f, family = binomial, data = tr, method = "fREML", discrete = TRUE, nthreads = 6)
secs <- proc.time()[["elapsed"]] - t0
k <- seq_len(fit$nsdf)[-1]
last <- length(fit$smooth)
sdp <- if (args[5] == "none") NA else sqrt(fit$sig2 * fit$smooth[[last]]$S.scale / fit$sp[[last]])
write.csv(data.frame(termino = names(coef(fit))[k], estimado = coef(fit)[k], ee = sqrt(diag(vcov(fit))[k]),
                     sd_pendiente = sdp, convergio = fit$converged, segundos = secs), args[2], row.names = FALSE)
