# Repeat one published mgcv call and read every variance component and the criterion.
# Usage: Rscript published.R data.csv out.csv form family engine edges.csv term1,term2,...
#   form    plain (src/glmm.R), spatial (src/spatial.R, src/glmm_pred.R), slope (people-target/addendum.R),
#           slope_first (cluster-intervals/slopes.R: the same model, the slope written before the municipality)
#   data    columns muni_2002, departamento, y, n (trials or base) and the terms
# out.csv holds coefficients and SDs only.
suppressMessages(library(mgcv))
a <- commandArgs(trailingOnly = TRUE)
d <- read.csv(a[1])
d$departamento <- factor(d$departamento)
d$muni <- factor(d$muni_2002)
d$sp <- d$muni
terms <- if (length(a) < 7 || a[7] == "") character(0) else strsplit(a[7], ",")[[1]]
dep <- "s(departamento, bs = 're')"
mun <- "s(muni, bs = 're')"
slope <- if (length(terms)) sprintf("s(departamento, by = %s, bs = 're')", terms[1]) else ""
if (a[3] == "spatial") {
  lv <- levels(d$muni)
  e <- read.csv(a[6])
  e <- e[e$km <= 100 & e$muni_a %in% d$muni_2002 & e$muni_b %in% d$muni_2002, ]
  nb_list <- lapply(as.integer(lv), function(m) {
    match(as.character(c(e$muni_b[e$muni_a == m], e$muni_a[e$muni_b == m])), lv)
  })
  names(nb_list) <- lv
}
re <- switch(a[3], plain = c(dep, mun), slope = c(dep, mun, slope), slope_first = c(dep, slope, mun),
             spatial = c(dep, mun, "s(sp, bs = 'mrf', xt = list(nb = nb_list))"))
part <- switch(a[3], plain = c("dep", "muni"), slope = c("dep", "muni", "slope"), slope_first = c("dep", "slope", "muni"),
               spatial = c("dep", "muni", "map"))
if (a[4] == "nb") {
  re <- re[part != "muni"]
  part <- part[part != "muni"]
}
left <- if (a[4] == "binomial") "cbind(y, n - y) ~" else "y ~ offset(log(n)) +"
f <- as.formula(paste(left, paste(c(if (length(terms)) terms else "1", re), collapse = " + ")))
family <- switch(a[4], poisson = poisson(), binomial = binomial(), nb = nb())
fit <- if (a[5] == "bam") bam(f, family = family, data = d, method = "fREML") else
  gam(f, family = family, data = d, method = "REML")
vc <- gam.vcomp(fit)
vc <- if (is.list(vc)) vc$vc else vc
sds <- if (is.matrix(vc)) vc[seq_along(part), 1] else vc[seq_along(part)]
b <- coef(fit)[c("(Intercept)", terms)]
se <- sqrt(diag(fit$Vp))[match(names(b), names(coef(fit)))]
out <- data.frame(what = c(paste0("b:", names(b)), paste0("sd:", part), "theta", "reml", "converged"),
                  value = c(b, sds, if (a[4] == "nb") fit$family$getTheta(TRUE) else NA, fit$gcv.ubre[[1]], fit$converged),
                  se = c(se, rep(NA, length(part) + 3)))
out$value <- sprintf("%.12g", out$value)
write.csv(out, a[2], row.names = FALSE)
