# Independent recompute of (h)'s error and its gain over (b), with its own fold loop in R's glm. Prints totals only.
# Run from the project root: Rscript docs/checks/municipal-history/recompute.R
t <- read.csv(path.expand("~/gtm-work/municipal-history/municipal_history.csv"))
s <- read.csv("data/derived/dataset_dev.csv")
t$prev <- s$emig_previa_1992_2002_pct[match(t$muni_2002, s$muni_2002)]
mae <- function(k, y, n) {
  hist <- log((k + 0.5) / (n - k + 0.5))
  err <- sapply(list(b = t$prev, h = hist), function(x) {
    p <- numeric(nrow(t))
    for (g in unique(t$departamento)) {
      out <- t$departamento == g
      fit <- glm(cbind(y, n - y)[!out, ] ~ x[!out], family = binomial)
      p[out] <- plogis(coef(fit)[1] + coef(fit)[2] * x[out])
    }
    mean(abs(100 * (p - y / n)))
  })
  round(c(err, gain = unname(err["b"] - err["h"])), 3)
}
print(rbind(any = mae(t$early, t$late, t$n),
            one = mae(t$early - t$both_periods, t$late - t$both_periods, t$n - t$both_periods),
            w09 = mae(t$early, t$late09, t$n)))
