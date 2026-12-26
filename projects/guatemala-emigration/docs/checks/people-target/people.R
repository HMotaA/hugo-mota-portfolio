# Poisson multilevel models of emigrant counts with a log(base) offset, one per line of a spec file ("name<TAB>t1,t2").
# The formula is that of src/glmm.R (department and municipality random effects, REML); only the family and offset differ.
# Real counts are read from the study's own table and never written; every output is a coefficient or an aggregate.
# Usage: Rscript people.R mode inputs.csv dataset.csv spec.tsv out.csv [count base engine | reps seed effect offset]
#   fit   count base engine     estimates of each model (engine: gam = REML, bam = fREML)
#   engine reps seed 0.3 TRUE   both engines on the same simulated counts
#   diag  count base edges.csv  overdispersion, convergence and residual checks, one row per model
#   plant reps seed effect offset   counts simulated from known coefficients (no real count is used)
suppressMessages(library(mgcv))
args <- commandArgs(trailingOnly = TRUE)
mode <- args[1]
d <- read.csv(args[2])
raw <- read.csv(args[3])
raw <- raw[match(d$muni_2002, raw$muni_2002), ]
stopifnot(!anyNA(raw$muni_2002), all(raw$departamento == d$departamento))
d$departamento <- factor(d$departamento)
d$muni <- factor(d$muni_2002)
spec <- read.delim(args[4], header = FALSE, col.names = c("name", "terms"), stringsAsFactors = FALSE)
RE <- "+ s(departamento, bs = 're') + s(muni, bs = 're')"

fit_one <- function(terms, data, offset = TRUE, extra = "", engine = "gam") {
  f <- as.formula(paste("y ~", paste(terms, collapse = " + "), extra, RE, if (offset) "+ offset(log(base))"))
  if (engine == "bam") bam(f, family = poisson, data = data, method = "fREML") else
    gam(f, family = poisson, data = data, method = "REML")
}
table_of <- function(fit, name, terms) {
  se <- sqrt(diag(fit$Vp))
  names(se) <- names(coef(fit))
  vc <- gam.vcomp(fit)
  data.frame(modelo = name, termino = terms, estimado = unname(coef(fit)[terms]), ee = unname(se[terms]),
             sd_dep = unname(vc[1, 1]), sd_muni = unname(vc[2, 1]))
}
moran <- function(z, w) { z <- z - mean(z); length(z) / sum(w) * sum(z * (w %*% z)) / sum(z^2) }

diag_one <- function(name, terms, w) {
  fit <- fit_one(terms, d)
  plain <- gam(as.formula(paste("y ~", paste(terms, collapse = " + "),
                                "+ s(departamento, bs = 're') + offset(log(base))")),
               family = poisson, data = d, method = "REML")
  phi <- function(m) sum(residuals(m, "pearson")^2) / (nrow(d) - sum(m$edf))
  sd_muni <- gam.vcomp(fit)[2, 1]
  u <- coef(fit)[grepl("^s\\(muni\\)", names(coef(fit)))]
  names(u) <- NULL
  u <- u[as.integer(d$muni)]
  # Predictive check: new municipality effects and new counts around the fixed part and the department effect
  set.seed(20261208)
  eta <- predict(fit, type = "link") - u
  sims <- replicate(2000, rpois(nrow(d), exp(eta + rnorm(nrow(d), 0, sd_muni))))
  pit <- rowMeans(sims < d$y) + runif(nrow(d)) * rowMeans(sims == d$y)
  z <- (u - mean(u)) / sd(u)
  free <- fit_one(terms, d, extra = "+ log(base)", engine = "bam")
  perm <- replicate(999, moran(sample(u), w))
  i <- moran(u, w)
  data.frame(modelo = name, converge = fit$converged, gradiente_max = max(abs(fit$outer.info$grad)),
             dispersion_sin_efecto_muni = phi(plain), dispersion_con_efecto_muni = phi(fit),
             ks_p = suppressWarnings(ks.test(pit, "punif")$p.value),
             dentro_50 = mean(pit > 0.25 & pit < 0.75), dentro_90 = mean(pit > 0.05 & pit < 0.95),
             shapiro_p = shapiro.test(u)$p.value, asimetria = mean(z^3), mas_de_3_sd = sum(abs(z) > 3),
             rho_efecto_ajustado = cor(u, eta - log(d$base), method = "spearman"),
             rho_abs_efecto_poblacion = cor(abs(u), log(d$base), method = "spearman"),
             moran_i = i, moran_p = (1 + sum(perm >= i)) / 1000,
             exceso_log_base = unname(coef(free)["log(base)"]),
             ee_exceso = sqrt(diag(free$Vp))[[match("log(base)", names(coef(free)))]],
             propio_1_base_libre = unname(coef(free)[terms[1]]))
}

plant_one <- function(name, terms, own, rep, seed, effect, offset) {
  set.seed(seed + rep)
  beta <- setNames(rep_len(0.1, length(terms)), terms)
  beta[seq_len(own)] <- effect * c(1, -1)[seq_len(own)]
  s <- d
  s$base <- raw$a1__poblacion_total
  dep <- rnorm(nlevels(d$departamento), 0, 0.4)
  s$y <- rpois(nrow(d), s$base * exp(log(0.0155) + as.matrix(d[terms]) %*% beta + dep[as.integer(d$departamento)] +
                                       rnorm(nrow(d), 0, 0.5)))
  out <- table_of(fit_one(terms, s, offset, engine = "bam"), name, terms[seq_len(own)])
  if (mode == "engine") {
    g <- table_of(fit_one(terms, s, offset), name, terms[seq_len(own)])
    out$estimado_gam <- g$estimado
    out$ee_gam <- g$ee
  }
  out$verdad <- unname(beta[seq_len(own)])
  out$rep <- rep
  out
}

rows <- list()
if (mode %in% c("plant", "engine")) {
  reps <- as.integer(strsplit(args[6], ":")[[1]])
  for (r in reps[1]:reps[2]) for (i in seq_len(nrow(spec))) {
    own <- if (spec$name[i] %in% c("Geography", "Identity")) 2 else 1
    rows[[length(rows) + 1]] <- plant_one(spec$name[i], strsplit(spec$terms[i], ",")[[1]], own, r,
                                          as.integer(args[7]) + 1000 * i, as.numeric(args[8]), args[9] == "TRUE")
  }
} else {
  d$y <- raw[[args[6]]]
  d$base <- raw[[args[7]]]
  stopifnot(!anyNA(d$y), all(d$base > 0))
  if (mode == "diag") {
    e <- read.csv(args[8])
    e <- e[e$km <= 100 & e$muni_a %in% d$muni_2002 & e$muni_b %in% d$muni_2002, ]
    w <- matrix(0, nrow(d), nrow(d))
    ij <- cbind(match(e$muni_a, d$muni_2002), match(e$muni_b, d$muni_2002))
    w[ij] <- 1
    w[ij[, 2:1]] <- 1
    stopifnot(all(rowSums(w) > 0))
    w <- w / rowSums(w)
  }
  for (i in seq_len(nrow(spec))) {
    terms <- strsplit(spec$terms[i], ",")[[1]]
    rows[[i]] <- if (mode == "diag") diag_one(spec$name[i], terms, w) else
      table_of(fit_one(terms, d, engine = args[8]), spec$name[i], terms)
  }
}
write.csv(do.call(rbind, rows), args[5], row.names = FALSE)
