# The published model form (src/glmm.R) with what the checks need. The output file holds municipality values: the
# caller keeps it in a temporary folder and never saves or prints it.
# Usage: Rscript extra.R work|mrf data.csv edges.csv out.csv term1,term2,...
#   work: linear predictor, working weights, working response, municipality effect, variance terms, dispersion
#   mrf : the same model plus a neighbour-smoothed municipality term on the given edges; the first term's estimate
suppressMessages(library(mgcv))
a <- commandArgs(trailingOnly = TRUE)
d <- read.csv(a[2])
d$departamento <- factor(d$departamento)
d$muni <- factor(d$muni_2002)
d$sp <- d$muni
terms <- strsplit(a[5], ",")[[1]]
base <- paste("cbind(y, n - y) ~", paste(terms, collapse = " + "), "+ s(departamento, bs = 're') + s(muni, bs = 're')")
if (a[1] == "work") {
  fit <- gam(as.formula(base), family = binomial, data = d, method = "REML")
  vc <- gam.vcomp(fit)
  re <- coef(fit)[grep("^s\\(muni\\)", names(coef(fit)))]
  names(re) <- levels(d$muni)
  pooled <- glm(as.formula(paste("cbind(y, n - y) ~", paste(terms, collapse = " + "))), family = binomial, data = d)
  write.csv(data.frame(muni_2002 = d$muni_2002, eta = as.numeric(fit$linear.predictors), w = as.numeric(fit$working.weights),
                       z = as.numeric(fit$linear.predictors) + as.numeric(residuals(fit, "working")),
                       re = unname(re[as.character(d$muni_2002)]), estimate = unname(coef(fit)[terms[1]]),
                       sd_dep = vc[1, 1], sd_muni = vc[2, 1], converged = fit$converged,
                       dispersion_pooled = sum(residuals(pooled, "pearson")^2) / pooled$df.residual,
                       dispersion_mixed = sum(residuals(fit, "pearson")^2) / fit$df.residual), a[4], row.names = FALSE)
} else {
  lv <- levels(d$muni)
  e <- read.csv(a[3])
  nb <- lapply(lv, function(m) {
    m <- as.integer(m)
    match(as.character(c(e$muni_b[e$muni_a == m], e$muni_a[e$muni_b == m])), lv)
  })
  names(nb) <- lv
  fit <- gam(as.formula(paste(base, "+ s(sp, bs = 'mrf', xt = list(nb = nb))")), family = binomial, data = d,
             method = "REML")
  k <- match(terms[1], names(coef(fit)))
  write.csv(data.frame(estimate = unname(coef(fit)[k]), se = sqrt(diag(fit$Vp))[[k]],
                       edf = summary(fit)$s.table["s(sp)", "edf"], converged = fit$converged), a[4], row.names = FALSE)
}
