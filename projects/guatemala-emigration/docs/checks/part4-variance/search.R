# One corrected refit on a resample of departments, with its department SD searched (RULE-refits.md, amendment 1).
# Usage: Rscript search.R train.csv full_coef.csv pred.csv [deps]
# deps: department codes joined by commas, with repeats; each copy is a department of its own. Without it: the full data.
# Predicts every cell of train.csv with the random effects at 0 and prints: sd_dep, score, rounds, convex, at a bound.
suppressMessages(library(mgcv))
a <- commandArgs(TRUE)
keys <- c("sex", "age_b", "t", "area", "ident", "size_b", "kids_b")
inputs <- c("Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
            "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km")
d <- read.csv(a[1])
for (k in keys) d[[k]] <- factor(d[[k]])
sd_muni <- read.csv(a[2])[1, "sd_muni"]
target <- d
if (length(a) >= 4) {
  drawn <- as.integer(strsplit(a[4], ",")[[1]])
  d <- do.call(rbind, lapply(seq_along(drawn), function(j) {
    x <- d[d$dep == drawn[j], ]
    x$dep <- j - 1
    x$muni_2002 <- x$muni_2002 * 100 + j - 1
    x
  }))
}
for (k in c("dep", "muni_2002")) d[[k]] <- factor(d[[k]])
f <- as.formula(paste("cbind(ev, py - ev) ~", paste(c(keys, inputs, "s(dep, bs = 're')", "s(muni_2002, bs = 're')"), collapse = " + ")))
ready <- bam(f, family = binomial, data = d, method = "fREML", discrete = TRUE, fit = FALSE)
scale <- sapply(ready$smooth, `[[`, "S.scale")
one <- function(lsd) bam(G = ready, method = "fREML", sp = scale / c(exp(lsd), sd_muni)^2)
low <- log(0.05)
high <- log(2)
at <- log(0.5)
convex <- FALSE
for (round in 1:4) {
  h <- if (round == 1) 0.4 else 0.25
  y <- sapply(c(at - h, at, at + h), function(x) one(x)$gcv.ubre[[1]])
  bend <- (y[1] - 2 * y[2] + y[3]) / h^2
  convex <- bend > 0
  to <- if (convex) at - (y[3] - y[1]) / (2 * h) / bend else at + h * (which.min(y) - 2)
  to <- min(max(to, at - 1, low), at + 1, high)
  moved <- abs(to - at)
  at <- to
  if (convex && moved < 0.1) break
}
fit <- one(at)
for (k in c("dep", "muni_2002")) target[[k]] <- factor(levels(d[[k]])[1], levels = levels(d[[k]]))
p <- predict(fit, target, type = "response", exclude = c("s(dep)", "s(muni_2002)"))
write.csv(data.frame(p = as.numeric(p)), a[3], row.names = FALSE)
cat("sd_dep", exp(at), "score", format(fit$gcv.ubre[[1]], nsmall = 2), "rounds", round, "convex", convex, "bound", at <= low || at >= high, "\n")
