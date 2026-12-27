# Moran's I (pre-registration section 5) and the residual checks (docs/rule-residuals.md). Residual = municipality effect, from
# ../replication/laml.R (not mgcv). Kept in memory; only tenths of 26 or 27 municipalities are written.
source("base.R"); source("../replication/laml.R"); X <- indices(rep(TRUE,n))
W <- adjm(edges("vecinos_2002.csv",100)); W5 <- adjm(edges("vecinos_knn5_dev.csv",Inf)); cat("links",sum(W)/2,sum(W5)/2,"\n")
moran <- function(u,W) { set.seed(20261208); I <- function(v){ v <- v-mean(v); length(v)/sum(W)*sum(v*(W%*%v))/sum(v^2) }; i0 <- I(u); p <- replicate(999,I(sample(u))); c(I=round(i0,4), p=(1+sum(p>=i0))/1000) }   # GUESS: 0/1 weights, one-sided
re <- lapply(specs, function(s) laml_fit(as.matrix(with_means(s,X)),dep,k,N)$u); prim <- laml_fit(X,dep,k,N)$u   # primary: 12 inputs, no department means
nm <- sapply(specs,function(s) paste(s$t,s$kind)); f <- function(u) c(delaunay=moran(u,W),delaunay_rowstd=moran(u,W/rowSums(W)),knn5=moran(u,W5))
M <- data.frame(model=c("all_themes",nm), t(sapply(c(list(prim),re),f))); write.csv(M,"moran.csv",row.names=FALSE); print(M)
C <- do.call(rbind,lapply(seq_along(specs),function(m) do.call(rbind,lapply(V[[specs[[m]]$t]],function(v){ x <- X[,v]; q <- summary(lm(re[[m]]~x+I(x^2)))$coefficients[3,]; data.frame(theme=specs[[m]]$t,kind=specs[[m]]$kind,term=v,square=q[1],p=q[4]) }))))
C$holm <- p.adjust(C$p,"holm"); C[4:6] <- signif(C[4:6],5); write.csv(C,"curvature.csv",row.names=FALSE); print(C,row.names=FALSE)
DC <- do.call(rbind,lapply(seq_along(specs),function(m) do.call(rbind,lapply(V[[specs[[m]]$t]],function(v){ g <- ceiling(rank(X[,v],ties.method="first")/n*10); data.frame(theme=specs[[m]]$t,kind=specs[[m]]$kind,term=v,decile=1:10,n=as.vector(table(g)),mean=round(tapply(re[[m]],g,mean),4),se=round(tapply(re[[m]],g,function(r) sd(r)/sqrt(length(r))),4)) }))))
write.csv(DC,"deciles.csv",row.names=FALSE)
