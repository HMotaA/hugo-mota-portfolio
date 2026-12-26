# The ten theme models with the map term in mgcv, the engine the pre-registration names, against laml.py on the same graphs
# (100 km cap on both). Usage: Rscript mgcv_check.R processes
CORES <- as.integer(commandArgs(TRUE)[1]); T0 <- Sys.time(); source("base.R"); X <- indices(rep(TRUE,n)); G <- list(delaunay=edges("vecinos_2002.csv",100), knn5=edges("vecinos_knn5_dev.csv",100))
one <- function(j){ s <- specs[[j$m]]; e <- G[[j$g]]; nb <- lapply(setNames(1:n,1:n), function(i) as.character(c(e[e[,1]==i,2],e[e[,2]==i,1]))); d <- with_means(s,X); rhs <- names(d); d$dep <- dep; d$muni <- d$m2 <- factor(1:n); d$k <- k; d$o <- N-k
  g <- gam(as.formula(paste("cbind(k,o) ~",paste(rhs,collapse="+"),"+s(dep,bs='re')+s(muni,bs='re')+s(m2,bs='mrf',xt=list(nb=nb))")),family=binomial,data=d,method="REML")
  own <- V[[s$t]]; data.frame(graph=j$g,theme=s$t,term=own,est=coef(g)[own],se=sqrt(diag(g$Vp))[match(own,names(coef(g)))],conv=g$converged) }
J <- expand.grid(m=1:10,g=names(G),stringsAsFactors=FALSE); r <- mclapply(1:20,function(i) one(J[i,]),mc.cores=CORES,mc.preschedule=FALSE); stopifnot(!any(sapply(r,inherits,"try-error")))
r <- do.call(rbind,r); r[4:5] <- round(r[4:5],5); write.csv(r,"spatial_mgcv.csv",row.names=FALSE); print(r,row.names=FALSE); print(Sys.time()-T0)
