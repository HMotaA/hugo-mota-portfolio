# Independent check: errors of (b), (b) + one theme, all themes, and (h), with its own fold loop, prcomp and glm.
# Run from the project root: Rscript docs/checks/theme-gains/recompute.R   (prints errors only)
d <- read.csv("data/derived/dataset_dev.csv")
g <- read.csv("data/derived/geo_2002.csv")
g <- g[match(d$muni_2002, g$muni_2002), ]
# R has no JSON package here, so Python only lists the configuration: theme, method, share, numerators, denominator
list_config <- paste("import json", "for t, s in json.load(open('config/themes.json'))['themes'].items():",
                     " for n, v in s['shares'].items(): print(t, s['method'], n, '+'.join(v['num']), v['den'])", sep = "\n")
spec <- read.table(text = system2(".venv/bin/python", c("-c", shQuote(list_config)), stdout = TRUE),
                   col.names = c("theme", "method", "share", "num", "den"))
themes <- lapply(split(spec, factor(spec$theme, unique(spec$theme))), function(s) list(method = s$method[1]))
sh <- lapply(split(spec, factor(spec$theme, unique(spec$theme))), function(s) sapply(seq_len(nrow(s)), function(i)
  rowSums(d[, strsplit(s$num[i], "+", fixed = TRUE)[[1]], drop = FALSE]) / d[[s$den[i]]]))
prev <- d$emig_previa_1992_2002_pct
k <- d$hogares_pei1 - d$hogares_emig_cota_sup
hist <- log((k + 0.5) / (d$hogares - k + 0.5))
y <- d$hogares_emig_2008_2018
n <- d$hogares
x_of <- function(theme, tr) {
  if (theme == "Geography") return(cbind(g$dist_frontera_mx_km, g$dist_capital_km))
  if (themes[[theme]]$method == "shares") return(sh[[theme]])
  p <- prcomp(sh[[theme]][tr, ], center = TRUE, scale. = TRUE)
  predict(p, sh[[theme]])[, 1]
}
error <- function(base, add) {
  pred <- numeric(nrow(d))
  for (dep in unique(d$departamento)) {
    tr <- d$departamento != dep
    x <- cbind(base, do.call(cbind, lapply(add, x_of, tr = tr)))
    x <- scale(x, colMeans(x[tr, , drop = FALSE]), apply(x[tr, , drop = FALSE], 2, sd))
    f <- glm.fit(cbind(1, x)[tr, ], y[tr] / n[tr], weights = n[tr], family = binomial())
    pred[!tr] <- plogis(cbind(1, x)[!tr, ] %*% f$coefficients)
  }
  mean(abs(100 * (pred - y / n)))
}
nine <- c(names(themes), "Geography")
cat(sprintf("b %.6f\nh %.6f\n", error(cbind(prev), NULL), error(cbind(hist), NULL)))
for (t in nine) cat(sprintf("b+%s %.6f  all-%s %.6f  h+%s %.6f\n", t, error(cbind(prev), t), t,
                            error(cbind(prev), setdiff(nine, t)), t, error(cbind(hist), t)))
cat(sprintf("b+all %.6f\nall-Earlier %.6f\nh+Earlier %.6f\nh+all %.6f\n", error(cbind(prev), nine),
            error(NULL, nine), error(cbind(hist, prev), NULL), error(cbind(hist, prev), nine)))
