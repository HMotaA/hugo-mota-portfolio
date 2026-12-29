# The fits of src/glmm.R with one more term: the first input's slope may differ by department (a random slope).
# Usage: Rscript slopes.R data.csv spec.tsv out.csv
suppressMessages(library(mgcv))
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1])
d$departamento <- factor(d$departamento)
d$muni <- factor(d$muni_2002)
spec <- read.delim(args[2], header = FALSE, col.names = c("name", "terms"), stringsAsFactors = FALSE)
rows <- list()
for (i in seq_len(nrow(spec))) {
  terms <- strsplit(spec$terms[i], ",")[[1]]
  f <- as.formula(paste("cbind(y, n - y) ~", paste(terms, collapse = " + "), "+ s(departamento, bs = 're') +",
                        "s(departamento, by =", terms[1], ", bs = 're') + s(muni, bs = 're')"))
  fit <- gam(f, family = binomial, data = d, method = "REML")
  rows[[i]] <- data.frame(termino = terms[1], estimado = unname(coef(fit)[terms[1]]),
                          ee = sqrt(diag(fit$Vp))[[match(terms[1], names(coef(fit)))]],
                          sd_pendiente = unname(gam.vcomp(fit)[2, 1]))
}
write.csv(do.call(rbind, rows), args[3], row.names = FALSE)
