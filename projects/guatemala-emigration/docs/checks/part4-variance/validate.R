# Simulated data with known variances: the usual call and the corrected search, on few rows and on many sparse rows.
# Usage: Rscript validate.R folder (writes few.csv, many.csv and usual.csv there). Then run fit.R on each file; both answers are in validacion.csv.
suppressMessages(library(mgcv))
folder <- commandArgs(TRUE)[1]
set.seed(20261226)
inputs <- c("Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
            "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km")
m <- data.frame(muni_2002 = 1:252, dep = rep(1:18, each = 14))
for (v in inputs) m[[v]] <- rnorm(252)
m$emig_previa_1992_2002_pct <- rnorm(18)[m$dep]
m$u <- rnorm(18, 0, 0.6)[m$dep] + rnorm(252, 0, 0.8) + 0.3 * m$Education - 0.3 * m$Urban__urbana
d <- merge(expand.grid(muni_2002 = 1:252, sex = 1:2, age_b = c(15, 20), t = 2008:2009, area = 1:2, ident = 1:2,
                       size_b = c("1-2", "3-4"), kids_b = c("0", "1-2"), stringsAsFactors = FALSE), m)
d$py <- 1200
p <- plogis(-5.5 + d$u - 1.4 * (d$sex == 2) + 0.2 * (d$area == 2))
d$ev <- rbinom(nrow(d), d$py, p)
d$u <- NULL
write.csv(d, file.path(folder, "few.csv"), row.names = FALSE)
many <- d[rep(seq_len(nrow(d)), each = 100), ]
many$py <- 12
who <- unlist(lapply(d$ev, function(e) tabulate(sample.int(100, e, replace = TRUE), 100)))
many$ev <- pmin(who, 12)
write.csv(many, file.path(folder, "many.csv"), row.names = FALSE)
usual <- function(x) {
  for (k in c("sex", "age_b", "t", "area", "ident", "size_b", "kids_b", "dep", "muni_2002")) x[[k]] <- factor(x[[k]])
  f <- as.formula(paste("cbind(ev, py - ev) ~ sex + age_b + t + area + ident + size_b + kids_b +", paste(inputs, collapse = "+"),
                        "+ s(dep, bs = 're') + s(muni_2002, bs = 're')"))
  b <- bam(f, family = binomial, data = x, method = "fREML", discrete = TRUE)
  sd <- sqrt(b$sig2 * sapply(b$smooth, `[[`, "S.scale") / b$sp)
  c(sd_dep = sd[[1]], sd_muni = sd[[2]], Urban = coef(b)[["Urban__urbana"]], ee = sqrt(vcov(b)["Urban__urbana", "Urban__urbana"]),
    freml = b$gcv.ubre[[1]], converged = b$converged)
}
out <- data.frame(filas = c("pocas", "muchas"), rbind(usual(d), usual(many)))
write.csv(out, file.path(folder, "usual.csv"), row.names = FALSE)
print(out, digits = 4)
