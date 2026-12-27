# SD between municipalities within departments (logit scale, sampling noise removed), with its 95% interval.
# Usage: Rscript quality.R counts.csv out.csv  (columns: what, muni_2002, departamento, k, n)
suppressMessages(library(mgcv))
a <- commandArgs(trailingOnly = TRUE)
d <- read.csv(a[1])
rows <- lapply(split(d, d$what), function(x) {
  x <- x[x$n > 0, ]
  x$dep <- factor(x$departamento)
  x$muni <- factor(x$muni_2002)
  fit <- gam(cbind(k, n - k) ~ s(dep, bs = "re") + s(muni, bs = "re"), family = binomial, data = x, method = "REML")
  v <- gam.vcomp(fit, rescale = FALSE)
  v <- if (is.list(v)) v$vc else v
  data.frame(what = x$what[1], level = unname(coef(fit)[1]), sd = v[2, 1], lo = v[2, 2], hi = v[2, 3], sd_dep = v[1, 1])
})
write.csv(do.call(rbind, rows), a[2], row.names = FALSE)
