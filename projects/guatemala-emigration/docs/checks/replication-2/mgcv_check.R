# Same theme models with the map term in mgcv (the engine the pre-registration names): checks laml.py. Usage: Rscript mgcv_check.R
s <- readLines("../replication/common.R"); eval(parse(text=sub("apply(X[fit,,drop=FALSE],2,sd)", "apply(X[fit,,drop=FALSE],2,function(v) sqrt(mean((v-mean(v))^2)))", s, fixed=TRUE)))
p2 <- readLines("../replication/part2.R"); X <- indices(rep(TRUE,266)); eval(parse(text=p2[grep("^V <-",p2):(grep("^fitm",p2)-1)]))
adj <- function(f,cap){ e <- read.csv(paste0(P,"data/derived/",f)); e <- e[e$km<=cap & e$muni_a %in% D$muni_2002 & e$muni_b %in% D$muni_2002,]; i <- cbind(match(e$muni_a,D$muni_2002),match(e$muni_b,D$muni_2002)); lapply(setNames(1:266,1:266), function(z) as.character(c(i[i[,1]==z,2],i[i[,2]==z,1]))) }
G <- list(delaunay=adj("vecinos_2002.csv",100), knn5=adj("vecinos_knn5_dev.csv",Inf))
one <- function(j){ s <- specs[[j$m]]; nb <- G[[j$g]]; vs <- unlist(V[c(s$t,s$adj)],use.names=FALSE); d <- as.data.frame(X[,vs,drop=FALSE]); for (v in setdiff(vs,"previa")) d[[paste0("m_",v)]] <- ave(d[[v]],dep)
  rhs <- names(d); d$dep <- dep; d$muni <- d$m2 <- factor(1:266); d$k <- k; d$o <- N-k
  g <- gam(as.formula(paste("cbind(k,o) ~",paste(rhs,collapse="+"),"+s(dep,bs='re')+s(muni,bs='re')+s(m2,bs='mrf',xt=list(nb=nb))")),family=binomial,data=d,method="REML")
  own <- V[[s$t]]; b <- coef(g)[own]; se <- sqrt(diag(g$Vp))[match(own,names(coef(g)))]; data.frame(graph=j$g,theme=s$t,kind=s$kind,term=own,est=round(b,4),lo=round(b-qnorm(.975)*se,4),hi=round(b+qnorm(.975)*se,4),conv=g$converged) }
J <- expand.grid(m=1:12,g=names(G),stringsAsFactors=FALSE); r <- mclapply(1:24,function(i) one(J[i,]),mc.cores=3,mc.preschedule=FALSE)
r <- do.call(rbind,r); write.csv(r,"spatial_mgcv.csv",row.names=FALSE); print(r,row.names=FALSE)
