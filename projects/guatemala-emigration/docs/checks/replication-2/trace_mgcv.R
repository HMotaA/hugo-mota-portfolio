# Second step: mgcv on the refits whose estimate is closest to 0, against trace_signs.py. Usage: Rscript trace_mgcv.R trace.csv subsets.csv processes
a <- commandArgs(TRUE); source("base.R"); X <- indices(rep(TRUE,n)); tr <- read.csv(a[1]); SB <- as.matrix(read.csv(a[2])); G <- list(delaunay=edges("vecinos_2002.csv",100), knn5=edges("vecinos_knn5_dev.csv",100))
pick <- function(g,t,m) { q <- tr[tr$graph==g & tr$term==t,]; q[order(abs(q$best))[1:m],] }; J <- rbind(pick("delaunay","previa",20),pick("knn5","Services",4),pick("knn5","maya",4))
one <- function(i){ j <- J[i,]; s <- specs[[j$m]]; keep <- which(!(D$departamento %in% SB[j$subset+1,])); e <- G[[j$graph]]; d <- with_means(s,X); rhs <- names(d); d$dep <- dep; d$muni <- d$m2 <- factor(1:n); d$k <- k; d$o <- N-k; d <- droplevels(d[keep,]); lv <- levels(d$m2)
  nb <- lapply(setNames(lv,lv), function(v) match(intersect(lv,as.character(c(e[e[,1]==as.integer(v),2],e[e[,2]==as.integer(v),1]))),lv))
  g <- gam(as.formula(paste("cbind(k,o) ~",paste(rhs,collapse="+"),"+s(dep,bs='re')+s(muni,bs='re')+s(m2,bs='mrf',xt=list(nb=nb))")),family=binomial,data=d,method="REML")
  capture.output(vc <- gam.vcomp(g)); vc <- vc[,1]
  data.frame(graph=j$graph,term=j$term,subset=j$subset,pieces=j$pieces,mine=round(j$best,5),mgcv=round(coef(g)[[j$term]],5),se=round(j$se,4),sd_dep=vc[[1]],sd_iid=vc[[2]],sd_map=vc[[3]]) }
r <- mclapply(seq_len(nrow(J)),one,mc.cores=as.integer(a[3]),mc.preschedule=FALSE); stopifnot(!any(sapply(r,inherits,"try-error"))); r <- do.call(rbind,r); r$sign_differs <- sign(r$mine)!=sign(r$mgcv); write.csv(r,"trace_mgcv.csv",row.names=FALSE); print(r)
