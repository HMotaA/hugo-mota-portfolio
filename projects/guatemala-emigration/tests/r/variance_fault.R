# Part 4's fault on made-up data, for tests/test_variance_check.py. Usage: Rscript variance_fault.R src/variance_check.R out.csv
# 144 places in 18 departments; planted SDs 0.6 (department) and 0.8 (place). "few": 1,152 rows. "many": the same people and
# events split into 1,152,000 rows of 12 people each. Splitting does not change the likelihood, so both have one right answer.
# Each fit is the usual bam call, then the project's check. "lied" gives the check a refit() of another model.
# "normal", "deaf" and "gcv" are a normal outcome, a refit that ignores what it is given, and a fit without REML.
suppressMessages(library(mgcv)); a <- commandArgs(TRUE); source(a[1]); set.seed(1)
split <- 1000
m <- data.frame(muni = 1:144, dep = rep(1:18, each = 8), x = rnorm(144))
m$u <- rnorm(18, 0, 0.6)[m$dep] + rnorm(144, 0, 0.8) - 0.3 * m$x
few <- merge(expand.grid(muni = 1:144, sex = 1:2, age = 1:4), m)
few$py <- 12 * split
few$ev <- rbinom(nrow(few), few$py, plogis(-3 + few$u - 1.4 * (few$sex == 2)))
many <- few[rep(seq_len(nrow(few)), each = split), ]  # the split does not change the likelihood: one right answer
many$py <- 12
many$ev <- unlist(lapply(few$ev, function(e) tabulate((sample.int(12 * split, e) - 1) %/% 12 + 1, split)))
stopifnot(sum(many$ev) == sum(few$ev), sum(many$py) == sum(few$py))
run <- function(name, d, other = d) {
  for (k in c("sex", "age", "dep", "muni")) { d[[k]] <- factor(d[[k]]); other[[k]] <- factor(other[[k]]) }
  f <- cbind(ev, py - ev) ~ sex + age + x + s(dep, bs = "re") + s(muni, bs = "re")
  fit <- bam(f, family = binomial, data = d, method = "fREML", discrete = TRUE)
  again <- function(sp) bam(f, family = binomial, data = other, method = "fREML", discrete = TRUE, sp = sp)
  said <- tryCatch({ check_mgcv(fit, again); "passed" }, error = conditionMessage)
  sd <- sqrt(sapply(fit$smooth, `[[`, "S.scale") / fit$sp)
  data.frame(name, rows = nrow(d), sd_dep = sd[1], sd_muni = sd[2], converged = fit$converged, said)
}
g <- transform(few, y = u * 3 + rnorm(nrow(few), 0, 2), dep = factor(dep), muni = factor(muni))
h <- y ~ x + s(dep, bs = "re") + s(muni, bs = "re")
normal <- gam(h, data = g, method = "REML")
said <- function(code) tryCatch({ code; "passed" }, error = conditionMessage)
sds <- capture.output(ok <- said(check_mgcv(normal, function(sp) gam(h, data = g, method = "REML", sp = sp))))
right <- gam.vcomp(normal)[1:2, 1]
same <- all(abs(as.numeric(sub(".*= ", "", sds)) / right - 1) < 0.01)
kind <- function(name, said) data.frame(name, rows = nrow(g), sd_dep = right[1], sd_muni = right[2], converged = same, said)
gcv <- gam(h, data = g, method = "GCV.Cp")
write.csv(rbind(run("few", few), run("many", many), run("lied", few, few[few$x > 0, ]), kind("normal", ok),
                kind("deaf", said(check_mgcv(normal, function(sp) normal))),
                kind("gcv", said(check_mgcv(gcv, function(sp) gcv)))), a[2], row.names = FALSE)
