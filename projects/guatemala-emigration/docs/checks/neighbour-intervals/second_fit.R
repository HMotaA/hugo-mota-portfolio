# Model A of RULE.md by mgcv, a second program: full Laplace REML, the neighbours as columns under one ridge penalty.
# Usage: Rscript second_fit.R WORK second_fit.csv ; `intervals.py frame WORK` writes the inputs and the first rows.
suppressMessages(library(mgcv))
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(file.path(args[1], "frame.csv"))
d$departamento <- factor(d$departamento)
d$muni <- factor(d$muni_2002)
d$near <- as.matrix(read.csv(file.path(args[1], "root.csv"), header = FALSE))
hot <- model.matrix(~ 0 + departamento, d)
rows <- read.csv(args[2])
rows <- rows[rows$program != "mgcv, full Laplace REML", ]
for (condition in unique(rows$condition)) {
  terms <- readLines(file.path(args[1], paste0("terms_", condition, ".txt")))
  d$slopes <- hot * d[[condition]]
  f <- as.formula(paste("cbind(y, n - y) ~", paste(terms, collapse = " + "), "+ near + slopes + s(departamento, bs = 're') + s(muni, bs = 're')"))
  fit <- gam(f, family = binomial, data = d, method = "REML", paraPen = list(near = list(diag(ncol(d$near))), slopes = list(diag(ncol(hot)))))
  v <- gam.vcomp(fit)
  sd <- if (is.matrix(v)) v[, 1] else v
  pick <- function(word) unname(sd[grep(word, names(sd))])
  # near and slopes come first among the smoothing parameters, in the order of the formula
  rows <- rbind(rows, data.frame(condition = condition, program = "mgcv, full Laplace REML",
    estimate = unname(coef(fit)[condition]), se = sqrt(vcov(fit)[condition, condition]), sd_municipality = pick("s\\(muni"),
    sd_department = pick("s\\(departamento"), sd_neighbours = 1 / sqrt(unname(fit$sp[1])), sd_slope = 1 / sqrt(unname(fit$sp[2]))))
  print(fit$converged)
  print(fit$sp)
}
rows[, -(1:2)] <- round(rows[, -(1:2)], 4)
write.csv(rows, args[2], row.names = FALSE, quote = 2)
