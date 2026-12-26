# The follow-up fits of RULE.md, addendum 2: one model per spec line ("name<TAB>t1,t2"), gam with REML throughout.
# Usage: Rscript addendum.R form inputs.csv dataset.csv spec.tsv out.csv family count base edges.csv
#   form    plain | slope (the first term's slope may differ by department) | spatial (src/spatial.R's two-part term)
#   family  poisson, or binomial with base = households (both keep the municipality effect); nb has none: its own
#           dispersion takes that place
#   count   a column of the study's table, or "planted": negative binomial counts simulated here, never a real one
# Counts are read from the study's own table and never written; every output is a coefficient or an aggregate.
suppressMessages(library(mgcv))
a <- commandArgs(trailingOnly = TRUE)
form <- a[1]
d <- read.csv(a[2])
raw <- read.csv(a[3])
raw <- raw[match(d$muni_2002, raw$muni_2002), ]
stopifnot(!anyNA(raw$muni_2002), all(raw$departamento == d$departamento))
d$departamento <- factor(d$departamento)
d$muni <- factor(d$muni_2002)
d$sp <- d$muni
d$base <- raw[[a[8]]]
if (a[7] != "planted") d$y <- raw[[a[7]]]
spec <- read.delim(a[4], header = FALSE, col.names = c("name", "terms"), stringsAsFactors = FALSE)
if (form == "spatial") {
  lv <- levels(d$muni)
  e <- read.csv(a[9])
  e <- e[e$km <= 100 & e$muni_a %in% d$muni_2002 & e$muni_b %in% d$muni_2002, ]
  nb_list <- lapply(as.integer(lv), function(m) {
    match(as.character(c(e$muni_b[e$muni_a == m], e$muni_a[e$muni_b == m])), lv)
  })
  names(nb_list) <- lv
}
one <- function(name, terms) {
  if (a[7] == "planted") {
    set.seed(20261208 + 300000 + as.integer(sub(".*#", "", name)))
    dep <- rnorm(nlevels(d$departamento), 0, 0.4)[as.integer(d$departamento)]
    slope <- if (form == "slope") rnorm(nlevels(d$departamento), 0, 0.24)[as.integer(d$departamento)] else 0
    beta <- c(-0.3, rep(0.1, length(terms) - 1))
    eta <- log(0.0155) + as.matrix(d[terms]) %*% beta + dep + slope * d[[terms[1]]]
    d$y <- rnbinom(nrow(d), mu = d$base * exp(eta), size = 1.5)
  }
  f <- paste(if (a[6] == "binomial") "cbind(y, base - y) ~" else "y ~ offset(log(base)) +",
             paste(terms, collapse = " + "), "+ s(departamento, bs = 're')")
  if (a[6] != "nb") f <- paste(f, "+ s(muni, bs = 're')")
  if (form == "slope") f <- paste0(f, " + s(departamento, by = ", terms[1], ", bs = 're')")
  if (form == "spatial") f <- paste(f, "+ s(sp, bs = 'mrf', xt = list(nb = nb_list))")
  family <- switch(a[6], poisson = poisson(), binomial = binomial(), nb = nb())
  fit <- gam(as.formula(f), family = family, data = d, method = "REML")
  se <- sqrt(diag(fit$Vp))
  names(se) <- names(coef(fit))
  vc <- gam.vcomp(fit)
  vc <- if (is.list(vc)) vc$vc else vc
  by <- grep(":", rownames(vc), fixed = TRUE)
  data.frame(modelo = name, termino = terms, estimado = unname(coef(fit)[terms]), ee = unname(se[terms]),
             sd_pendiente = if (form == "slope") unname(vc[by[1], 1]) else NA,
             edf_espacial = if (form == "spatial") sum(fit$edf[grep("^s\\(sp\\)", names(coef(fit)))]) else NA,
             suma_pearson = sum(residuals(fit, "pearson")^2), gl_residual = nrow(d) - sum(fit$edf),
             theta = if (a[6] == "nb") fit$family$getTheta(TRUE) else NA, converge = fit$converged)
}
rows <- lapply(seq_len(nrow(spec)), function(i) one(spec$name[i], strsplit(spec$terms[i], ",")[[1]]))
write.csv(do.call(rbind, rows), a[5], row.names = FALSE)
