# Fit binomial multilevel models (mgcv, REML), one per line of a spec file ("name<TAB>term1,term2,...").
# Writes one row per model term: estimate, standard error (Bayesian covariance Vp), department and municipality SDs.
# Usage: Rscript glmm.R data.csv spec.tsv out.csv engine   (engine: "gam" = gam REML, "bam" = bam fREML)
suppressMessages(library(mgcv))
# Rscript writes a space of its own path as "~+~"
here <- gsub("~+~", " ", sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1]), fixed = TRUE)
source(file.path(dirname(here), "fit_check.R"))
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
  check_fit(fit, spec$name[i])
  se <- sqrt(diag(fit$Vp))
  names(se) <- names(coef(fit))
  vc <- gam.vcomp(fit)
  for (t in terms) {
    rows[[length(rows) + 1]] <- data.frame(modelo = spec$name[i], termino = t, estimado = unname(coef(fit)[t]),
                                           ee = unname(se[t]), sd_dep = unname(vc[1, 1]), sd_muni = unname(vc[2, 1]))
  }
}
write.csv(do.call(rbind, rows), args[3], row.names = FALSE)
