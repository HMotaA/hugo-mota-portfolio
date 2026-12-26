# Part 3: seed runs of docs/rule-seeds.md and the full-covariance check of docs/rule-full-cov.md. Usage: Rscript types_checks.R processes
# The diagonal mixture is the first replicator's (../replication/types.R); the full-covariance one is written here.
CORES <- as.integer(commandArgs(TRUE)[1]); T0 <- Sys.time(); source("base.R"); ty <- readLines("../replication/types.R"); eval(parse(text=ty[2:grep("^ari <-",ty)]))
RNGkind("L'Ecuyer-CMRG"); set.seed(20261211); dd <- ncol(X)
em_full <- function(X,k){ d <- ncol(X); z <- if (k==1) rep(1,nrow(X)) else suppressWarnings(kmeans(X,kpp(X,k),iter.max=300)$cluster); R <- outer(z,1:k,"==")*1; old <- -Inf; conv <- FALSE
  for (it in 0:1000) { nk <- colSums(R)+1e-15; mu <- crossprod(R,X)/nk; Ch <- lapply(1:k,function(j){ Y <- sweep(X,2,mu[j,]); chol(crossprod(Y*R[,j],Y)/nk[j]+diag(1e-6,d)) }); L <- dens(X,list(pi=nk/nrow(X),mu=mu,Ch=Ch))
    m <- apply(L,1,max); ll <- m+log(rowSums(exp(L-m))); R <- exp(L-ll); a <- mean(ll); if (it>0 && abs(a-old)<1e-6) { conv <- TRUE; break }; old <- a }
  list(ll=a,pi=nk/nrow(X),mu=mu,Ch=Ch,conv=conv) }
dens <- function(X,f) sapply(seq_along(f$pi),function(j) log(f$pi[j])-.5*colSums(backsolve(f$Ch[[j]],t(X)-f$mu[j,],transpose=TRUE)^2)-sum(log(diag(f$Ch[[j]])))-ncol(X)/2*log(2*base::pi))
bestf <- function(X,k,s){ B <- NULL; for (i in 1:s) { f <- tryCatch(em_full(X,k),error=function(e) NULL); if (!is.null(f) && (is.null(B)||f$ll>B$ll)) B <- f }; B }
DG <- mclapply(1:9,function(k) best(X,k,20),mc.cores=CORES); FU <- mclapply(1:9,function(k) bestf(X,k,20),mc.cores=CORES)
bd <- sapply(1:9,function(k) -2*n*DG[[k]]$ll+(2*k*dd+k-1)*log(n)); bf <- sapply(1:9,function(k) -2*n*FU[[k]]$ll+(k*dd+k*dd*(dd+1)/2+k-1)*log(n))
O <- data.frame(k=1:9,bic_diag=round(bd,1),bic_full=round(bf,1),smallest_full_type=sapply(FU,function(f) min(tabulate(max.col(dens(X,f),"first"),length(f$pi)))),converged=sapply(FU,`[[`,"conv")); write.csv(O,"types_full_bic.csv",row.names=FALSE); print(O)
zd <- asg(DG[[2]],X); zf <- max.col(dens(X,FU[[2]]),"first")
sh <- function(z,form) do.call(rbind,lapply(1:2,function(t){ i <- which(z==t); q <- quantile(replicate(2000,{j <- sample(i,length(i),TRUE); sum(k[j])/sum(N[j])}),c(.025,.975)); data.frame(form=form,type=t,municipalities=length(i),share=round(100*sum(k[i])/sum(N[i]),2),lo=round(100*q[[1]],2),hi=round(100*q[[2]],2)) }))
S <- rbind(sh(zd,"diagonal"),sh(zf,"full")); a <- ari(zd,zf); hd <- which.max(S$share[1:2]); match <- which.max(tabulate(zf[zd==hd],2)); held <- a>=.8 && which.max(S$share[3:4])==match
S$ari_full_diag <- round(a,3); S$reading <- if (held) "held" else "changed"; write.csv(S,"types_full_k2.csv",row.names=FALSE); print(S); cat("best k, full:",which.min(bf),"\n")
Z <- lapply(DG,function(f) asg(f,X)); H <- do.call(rbind,lapply(1:3,function(s){ set.seed(20261211+s); B <- do.call(cbind,mclapply(1:200,function(b){ Y <- X[sample(n,n,TRUE),]; sapply(2:3,function(k) ari(Z[[k]],asg(best(Y,k,5),X))) },mc.cores=CORES)); data.frame(replicate=s,k=2:3,median_ari=round(apply(B,1,median),3),share_at_least_0.8=rowMeans(B>=.8)) }))
write.csv(H,"types_seeds.csv",row.names=FALSE); print(H); print(Sys.time()-T0)
