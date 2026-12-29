# The model of src/part4_coef.R and src/part4_glm.R, with its variances found by a direct search.
# Usage: Rscript fit.R train.csv out_prefix left_out slope
#   left_out: a department code, or 0. slope: none, mujer, or a 2002 input: a slope that may differ by department.
# bam(fREML, discrete) can stop with a variance near 0 and still report convergence when rows are many and sparse. Here the
# standard deviations (SD) of the random effects are fixed, the fREML score is read, and the SDs with the lowest score are used.
# Writes out_prefix_coef.csv and, when a department is left out, out_prefix_pred.csv: its cells, every random effect at 0.
suppressMessages(library(mgcv))
a <- commandArgs(TRUE)
keys <- c("sex", "age_b", "t", "area", "ident", "size_b", "kids_b")
inputs <- c("Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
            "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km")
all <- read.csv(a[1])
all$mujer <- as.numeric(all$sex == 2)
for (k in keys) all[[k]] <- factor(all[[k]])
out <- all$dep == as.integer(a[3])
te <- all[out, ]
tr <- all[!out, ]
rm(all)
for (k in c("dep", "muni_2002")) tr[[k]] <- factor(tr[[k]])
re <- c("s(dep, bs = 're')", "s(muni_2002, bs = 're')")
start <- c(0.6, 0.8)
if (a[4] != "none") {
  re <- c(re, sprintf("s(dep, by = %s, bs = 're')", a[4]))
  start <- c(start, 0.3)
}
f <- as.formula(paste("cbind(ev, py - ev) ~", paste(c(keys, inputs, re), collapse = " + ")))
# mgcv rescales each penalty by S.scale: sp = S.scale / SD^2 (the binomial scale is 1)
scale <- sapply(bam(f, family = binomial, data = tr, method = "fREML", discrete = TRUE, fit = FALSE)$smooth, `[[`, "S.scale")
runs <- 0
one <- function(lsd) {
  runs <<- runs + 1
  bam(f, family = binomial, data = tr, method = "fREML", discrete = TRUE, sp = scale / exp(2 * lsd))
}
score <- function(lsd) one(lsd)$gcv.ubre[[1]]
# a quadratic through the score on the log SDs: the centre, both sides of each axis, and one point per pair
step <- function(centre, h) {
  k <- length(centre)
  pts <- list(centre)
  for (i in 1:k) for (s in c(-h, h)) pts <- c(pts, list(replace(centre, i, centre[i] + s)))
  if (k > 1) for (i in 1:(k - 1)) for (j in (i + 1):k) {
    p <- centre; p[c(i, j)] <- p[c(i, j)] + h; pts <- c(pts, list(p))
  }
  y <- sapply(pts, score)
  g <- sapply(1:k, function(i) (y[2 * i + 1] - y[2 * i]) / (2 * h))
  H <- diag(sapply(1:k, function(i) (y[2 * i + 1] - 2 * y[1] + y[2 * i]) / h^2), k)
  n <- 2 * k + 1
  if (k > 1) for (i in 1:(k - 1)) for (j in (i + 1):k) {
    n <- n + 1
    H[i, j] <- H[j, i] <- (y[n] - y[2 * i + 1] - y[2 * j + 1] + y[1]) / h^2
  }
  ok <- all(eigen(H, only.values = TRUE)$values > 0)
  best <- pts[[which.min(y)]]
  to <- if (ok) centre - solve(H, g) else best
  list(to = pmin(pmax(to, centre - 1), centre + 1), best = best, low = min(y), convex = ok)
}
at <- log(start)
for (round in 1:4) {
  s <- step(at, if (round == 1) 0.35 else 0.2)
  moved <- max(abs(s$to - at))
  at <- s$to
  if (s$convex && moved < 0.1) break
}
fit <- one(at)
if (fit$gcv.ubre > s$low + 0.05) {
  at <- s$best
  fit <- one(at)
}
k <- seq_len(fit$nsdf)[-1]
sds <- c(exp(at), NA)[1:3]
write.csv(data.frame(termino = names(coef(fit))[k], estimado = coef(fit)[k], ee = sqrt(diag(vcov(fit))[k]), sd_dep = sds[1],
                     sd_muni = sds[2], sd_pendiente = sds[3], freml = fit$gcv.ubre[[1]], movimiento = moved,
                     convexo = s$convex, ajustes = runs, convergio = fit$converged), paste0(a[2], "_coef.csv"), row.names = FALSE)
if (nrow(te) > 0) {
  te$dep <- factor(levels(tr$dep)[1], levels = levels(tr$dep))
  te$muni_2002 <- factor(levels(tr$muni_2002)[1], levels = levels(tr$muni_2002))
  p <- predict(fit, te, type = "response", exclude = sapply(fit$smooth, `[[`, "label"))
  write.csv(data.frame(p = as.numeric(p)), paste0(a[2], "_pred.csv"), row.names = FALSE)
}
