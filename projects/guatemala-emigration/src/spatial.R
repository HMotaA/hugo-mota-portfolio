# Spatial step of the pre-registration (amendment 2 item 3): mode "re" fits the primary model without a spatial term
# and writes each municipality's random effect; mode "sens" fits one model with the spatial term and writes the
# estimates of its terms (the per-theme sensitivity of docs/results-part2.md).
# Usage: Rscript spatial.R re   data.csv neighbours.csv out.csv term1,term2,...
#        Rscript spatial.R sens data.csv neighbours.csv out.csv term1,term2,... model_name
suppressMessages(library(mgcv))
# Rscript writes a space of its own path as "~+~"
here <- gsub("~+~", " ", sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1]), fixed = TRUE)
source(file.path(dirname(here), "fit_check.R"))
a <- commandArgs(trailingOnly = TRUE)
d <- read.csv(a[2])
d$departamento <- factor(d$departamento)
d$muni <- factor(d$muni_2002)
d$sp <- d$muni
terms <- strsplit(a[5], ",")[[1]]
base <- paste("cbind(y, n - y) ~", paste(terms, collapse = " + "), "+ s(departamento, bs = 're') + s(muni, bs = 're')")
if (a[1] == "re") {
  fit <- gam(as.formula(base), family = binomial, data = d, method = "REML")
  check_fit(fit, "re")
  re <- coef(fit)[grep("^s\\(muni\\)", names(coef(fit)))]
  write.csv(data.frame(muni_2002 = as.integer(levels(d$muni)), re = unname(re)), a[4], row.names = FALSE)
} else {
  lv <- levels(d$muni)
  e <- read.csv(a[3])
  e <- e[e$km <= 100 & e$muni_a %in% d$muni_2002 & e$muni_b %in% d$muni_2002, ]
  nb <- lapply(lv, function(m) {
    m <- as.integer(m)
    match(as.character(c(e$muni_b[e$muni_a == m], e$muni_a[e$muni_b == m])), lv)
  })
  names(nb) <- lv
  fit <- gam(as.formula(paste(base, "+ s(sp, bs = 'mrf', xt = list(nb = nb))")), family = binomial, data = d,
             method = "REML")
  check_fit(fit, a[6])
  se <- sqrt(diag(fit$Vp))
  names(se) <- names(coef(fit))
  edf <- summary(fit)$s.table["s(sp)", "edf"]
  write.csv(data.frame(modelo = a[6], termino = terms, estimado = unname(coef(fit)[terms]), ee = unname(se[terms]),
                       edf_espacial = edf), a[4], row.names = FALSE)
}
