# Fit the primary binomial multilevel model with a spatial term on training municipalities; predict held-out ones
# from the fixed part only, with a 90% interval variance (prereg amendment 3, item 6).
# Usage: Rscript glmm_pred.R train.csv test.csv neighbours.csv out.csv term1,term2,...
suppressMessages(library(mgcv))
# Rscript writes a space of its own path as "~+~"
here <- gsub("~+~", " ", sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1]), fixed = TRUE)
source(file.path(dirname(here), "fit_check.R"))
a <- commandArgs(trailingOnly = TRUE)
tr <- read.csv(a[1])
te <- read.csv(a[2])
e <- read.csv(a[3])
terms <- strsplit(a[5], ",")[[1]]
tr$departamento <- factor(tr$departamento)
tr$muni <- factor(tr$muni_2002)
tr$sp <- tr$muni
lv <- levels(tr$muni)
e <- e[e$km <= 100 & e$muni_a %in% tr$muni_2002 & e$muni_b %in% tr$muni_2002, ]
nb <- lapply(lv, function(m) {
  m <- as.integer(m)
  match(as.character(c(e$muni_b[e$muni_a == m], e$muni_a[e$muni_b == m])), lv)
})
names(nb) <- lv
f <- as.formula(paste("cbind(y, n - y) ~", paste(terms, collapse = " + "),
                      "+ s(departamento, bs = 're') + s(muni, bs = 're') + s(sp, bs = 'mrf', xt = list(nb = nb))"))
fit <- gam(f, family = binomial, data = tr, method = "REML")
check_fit(fit, "model c")
nd <- te
nd$departamento <- factor(rep(levels(tr$departamento)[1], nrow(te)), levels = levels(tr$departamento))
nd$muni <- factor(rep(lv[1], nrow(te)), levels = lv)
nd$sp <- nd$muni
X <- predict(fit, newdata = nd, type = "lpmatrix")
fixed <- !grepl("^s\\(", colnames(X))
Xf <- X[, fixed, drop = FALSE]
eta <- drop(Xf %*% coef(fit)[fixed])
var_fixed <- rowSums((Xf %*% fit$Vp[fixed, fixed]) * Xf)
vc <- gam.vcomp(fit)
sp_fit <- predict(fit, type = "terms")[, "s(sp)"]
var_total <- var_fixed + vc["s(departamento)", 1]^2 + vc["s(muni)", 1]^2 + var(sp_fit)
write.csv(data.frame(muni_2002 = te$muni_2002, eta = eta, var = var_total), a[4], row.names = FALSE)
