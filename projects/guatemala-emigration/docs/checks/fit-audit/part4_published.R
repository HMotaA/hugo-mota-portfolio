# Repeat the published Part 4 call (src/part4_glm.R, src/part4_coef.R) without some departments; read its SDs and fREML.
# Usage: Rscript part4_published.R train.csv out.csv left_out slope [extra trait]
#   left_out: department codes joined by commas, or 0. slope: none, mujer or a 2002 input (cluster-intervals/part4_fit.R).
# out.csv holds coefficients, SDs, the criterion and the convergence flag only.
suppressMessages(library(mgcv))
a <- commandArgs(TRUE)
keys <- c("sex", "age_b", "t", "area", "ident", "size_b", "kids_b")
if (length(a) > 4) keys <- c(keys, a[5])
inputs <- c("Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
            "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km")
d <- read.csv(a[1])
d <- d[!d$dep %in% as.integer(strsplit(a[3], ",")[[1]]), ]
d$mujer <- as.numeric(d$sex == 2)
for (k in c(keys, "dep", "muni_2002")) d[[k]] <- factor(d[[k]])
re <- c("s(dep, bs = 're')", "s(muni_2002, bs = 're')")
part <- c("dep", "muni")
if (a[4] != "none") {
  re <- c(re, sprintf("s(dep, by = %s, bs = 're')", a[4]))
  part <- c(part, "slope")
}
f <- as.formula(paste("cbind(ev, py - ev) ~", paste(c(keys, inputs, re), collapse = " + ")))
fit <- bam(f, family = binomial, data = d, method = "fREML", discrete = TRUE)
sds <- sqrt(fit$sig2 * sapply(fit$smooth, `[[`, "S.scale") / fit$sp)
k <- seq_len(fit$nsdf)
write.csv(data.frame(what = c(paste0("b:", names(coef(fit))[k]), paste0("sd:", part), "freml", "converged"),
                     value = sprintf("%.12g", c(coef(fit)[k], sds, fit$gcv.ubre[[1]], fit$converged)),
                     se = c(sqrt(diag(vcov(fit))[k]), rep(NA, length(part) + 2))), a[2], row.names = FALSE)
