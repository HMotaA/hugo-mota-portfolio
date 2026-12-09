suppressMessages(library(mgcv))
a <- commandArgs(TRUE); d <- read.csv(a[1]); d$departamento <- factor(d$departamento); d$muni <- factor(d$muni_2002)
d$sp <- d$muni
e <- read.csv(a[2]); e <- e[e$km <= 100 & e$muni_a %in% d$muni_2002 & e$muni_b %in% d$muni_2002, ]
nb <- lapply(levels(d$muni), function(m) { m <- as.integer(m)
  as.character(c(e$muni_b[e$muni_a == m], e$muni_a[e$muni_b == m])) })
names(nb) <- levels(d$muni)
nb <- lapply(nb, function(v) match(v, levels(d$muni)))
spec <- read.delim(a[3], header=FALSE, col.names=c("name","terms"), stringsAsFactors=FALSE)
rows <- list()
for (i in seq_len(nrow(spec))) {
  terms <- strsplit(spec$terms[i], ",")[[1]]
  f <- as.formula(paste("cbind(y, n - y) ~", paste(terms, collapse=" + "),
       "+ s(departamento, bs='re') + s(muni, bs='re') + s(sp, bs='mrf', xt=list(nb=nb))"))
  t <- system.time(fit <- gam(f, family=binomial, data=d, method="REML"))[3]
  se <- sqrt(diag(fit$Vp)); names(se) <- names(coef(fit))
  for (tt in terms) rows[[length(rows)+1]] <- data.frame(modelo=spec$name[i], termino=tt, estimado=unname(coef(fit)[tt]),
     ee=unname(se[tt]), edf_sp=sum(summary(fit)$s.table[3,1]), secs=t)
}
write.csv(do.call(rbind, rows), a[4], row.names=FALSE)
