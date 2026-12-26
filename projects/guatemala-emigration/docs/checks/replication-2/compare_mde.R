# Second step: the same simulation on the study's own errors (read in memory; only model-level numbers are printed).
p <- read.csv("../../../reports/prediccion/predicciones.csv"); p$e <- 100*abs(p$pred-p$y/p$n); mm <- c("a","c","d","e","e_lineal")
bad <- unique(p$muni_2002[is.na(p$e)]); cat("municipalities without a published count:", length(bad), "\n"); d <- read.csv("../../../data/derived/target_2018_dev.csv")
p$e <- 100*abs(p$pred-with(d,hogares_emig_2008_2018/hogares)[match(p$muni_2002,d$muni_2002)])
g <- function(m) { q <- p[p$modelo==m,]; q <- q[order(q$muni_2002),]; q$e }; dp <- p[p$modelo=="b",]; dp <- factor(dp$departamento[order(dp$muni_2002)])
DF <- g("b")-sapply(mm,g); SM <- rowsum(sweep(DF,2,colMeans(DF)),dp); n_d <- as.vector(table(dp)); gain <- colMeans(DF)
for (seed in 1:4) { set.seed(seed); q <- replicate(1000, { u <- sample(18,18,TRUE); s <- SM[u,]; n <- n_d[u]; ix <- matrix(sample(18,36000,TRUE),18); nb <- colSums(matrix(n[ix],18))
    est <- colSums(s)/sum(n); lo <- sapply(1:5,function(j) quantile(colSums(matrix(s[ix,j],18))/nb,.025)); c(est,pmax(.5-est,-lo)) })
  r <- data.frame(model=mm, seed=seed, observed_gain=round(gain,2), mde80=round(apply(q[6:10,],1,function(v) sort(v)[800]),2), power_at_observed=round(rowMeans(q[6:10,]<gain),3), sd_estimate=round(apply(q[1:5,],1,sd),2)); R <- if (seed==1) r else rbind(R,r) }
write.csv(R,"compare_mde.csv",row.names=FALSE); print(R)
