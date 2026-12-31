# Model (c) as in src/glmm_pred.R, from a chosen start: fixed part and interval variance of the held-out rows, and the
# criterion. Usage: Rscript second_start.R train.csv test.csv neighbours.csv out.csv terms far|usual
suppressMessages(library(mgcv))
a <- commandArgs(trailingOnly = TRUE)
tr <- read.csv(a[1])
te <- read.csv(a[2])
e <- read.csv(a[3])
tr$departamento <- factor(tr$departamento)
tr$muni <- factor(tr$muni_2002)
tr$sp <- tr$muni
lv <- levels(tr$muni)
e <- e[e$km <= 100 & e$muni_a %in% tr$muni_2002 & e$muni_b %in% tr$muni_2002, ]
nb <- lapply(as.integer(lv), function(m) match(as.character(c(e$muni_b[e$muni_a == m], e$muni_a[e$muni_b == m])), lv))
names(nb) <- lv
f <- as.formula(paste("cbind(y, n - y) ~", paste(strsplit(a[5], ",")[[1]], collapse = " + "),
                      "+ s(departamento, bs = 're') + s(muni, bs = 're') + s(sp, bs = 'mrf', xt = list(nb = nb))"))
from <- NULL
if (a[6] == "far") {
  set <- gam(f, family = binomial, data = tr, method = "REML", fit = FALSE)
  scale <- vapply(set$smooth, function(s) s$S.scale[1], numeric(1)) # an SD is sqrt(S.scale / sp)
  from <- list(sp = scale / c(1.2, 0.05, 0.3)^2, scale = 1)
}
fit <- gam(f, family = binomial, data = tr, method = "REML", in.out = from)
stopifnot(identical(fit$outer.info$conv, "full convergence"))
nd <- te
nd$departamento <- factor(rep(levels(tr$departamento)[1], nrow(te)), levels = levels(tr$departamento))
nd$muni <- factor(rep(lv[1], nrow(te)), levels = lv)
nd$sp <- nd$muni
x <- predict(fit, newdata = nd, type = "lpmatrix")
fixed <- !grepl("^s\\(", colnames(x))
x <- x[, fixed, drop = FALSE]
sds <- gam.vcomp(fit)[, 1]
var_all <- rowSums((x %*% fit$Vp[fixed, fixed]) * x) + sds["s(departamento)"]^2 + sds["s(muni)"]^2 +
  var(predict(fit, type = "terms")[, "s(sp)"])
write.csv(data.frame(eta = drop(x %*% coef(fit)[fixed]), var = var_all, reml = as.numeric(fit$gcv.ubre),
                     sd_dep = sds[[1]], sd_muni = sds[[2]], sd_map = sds[[3]]), a[4], row.names = FALSE)
