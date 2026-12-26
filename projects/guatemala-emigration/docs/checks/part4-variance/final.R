# The corrected final model: fitted on every development cell at the SDs fit.R found, predicting the same cells with every
# random effect at 0, as src/part4_glm.R does. Usage: Rscript final.R train.csv full_coef.csv pred.csv [rows.csv]
# rows.csv (one column "dep", with repeats): fit on that resample of departments instead, for the refits behind the intervals.
suppressMessages(library(mgcv))
a <- commandArgs(TRUE)
keys <- c("sex", "age_b", "t", "area", "ident", "size_b", "kids_b")
inputs <- c("Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
            "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km")
d <- read.csv(a[1])
for (k in c(keys, "dep", "muni_2002")) d[[k]] <- factor(d[[k]])
s <- read.csv(a[2])[1, ]
f <- as.formula(paste("cbind(ev, py - ev) ~", paste(c(keys, inputs, "s(dep, bs = 're')", "s(muni_2002, bs = 're')"), collapse = " + ")))
scale <- sapply(bam(f, family = binomial, data = d, method = "fREML", discrete = TRUE, fit = FALSE)$smooth, `[[`, "S.scale")
fit <- bam(f, family = binomial, data = d, method = "fREML", discrete = TRUE, sp = scale / c(s$sd_dep, s$sd_muni)^2)
p <- predict(fit, d, type = "response", exclude = c("s(dep)", "s(muni_2002)"))
write.csv(data.frame(p = as.numeric(p)), a[3], row.names = FALSE)
cat("intercept", coef(fit)[[1]], "\n")
