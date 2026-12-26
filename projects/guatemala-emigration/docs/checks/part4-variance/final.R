# The corrected final model: fitted on every development cell at the SDs fit.R found, predicting the same cells with every
# random effect at 0, as src/part4_glm.R does. Usage: Rscript final.R train.csv full_coef.csv pred.csv [deps sd_dep]
# deps (department codes joined by commas, with repeats): fit on that resample instead, each copy a department of its own, and
# still predict every cell of train.csv. sd_dep replaces the department SD of full_coef.csv.
suppressMessages(library(mgcv))
a <- commandArgs(TRUE)
keys <- c("sex", "age_b", "t", "area", "ident", "size_b", "kids_b")
inputs <- c("Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
            "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km")
d <- read.csv(a[1])
for (k in keys) d[[k]] <- factor(d[[k]])
s <- read.csv(a[2])[1, ]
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
if (length(a) >= 5) s$sd_dep <- as.numeric(a[5])
for (k in c("dep", "muni_2002")) d[[k]] <- factor(d[[k]])
f <- as.formula(paste("cbind(ev, py - ev) ~", paste(c(keys, inputs, "s(dep, bs = 're')", "s(muni_2002, bs = 're')"), collapse = " + ")))
scale <- sapply(bam(f, family = binomial, data = d, method = "fREML", discrete = TRUE, fit = FALSE)$smooth, `[[`, "S.scale")
fit <- bam(f, family = binomial, data = d, method = "fREML", discrete = TRUE, sp = scale / c(s$sd_dep, s$sd_muni)^2)
for (k in c("dep", "muni_2002")) target[[k]] <- factor(levels(d[[k]])[1], levels = levels(d[[k]]))
p <- predict(fit, target, type = "response", exclude = c("s(dep)", "s(muni_2002)"))
write.csv(data.frame(p = as.numeric(p)), a[3], row.names = FALSE)
cat("intercept", coef(fit)[[1]], "\n")
