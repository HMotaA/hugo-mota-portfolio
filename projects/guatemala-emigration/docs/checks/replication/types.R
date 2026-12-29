source("common.R"); T0 <- Sys.time()
X <- indices(rep(TRUE,266))[, INP!="previa"]; stopifnot(ncol(X)==11); n <- 266; dd <- 11
# Diagonal-covariance mixture as design-part3 section 2 states it: k-means start, reg 1e-6, tol 1e-6 on the mean log-likelihood, 1000 iterations
kpp <- function(X,k){ C <- X[sample(nrow(X),1),,drop=FALSE]; while(nrow(C)<k){ d <- Reduce(pmin,lapply(seq_len(nrow(C)),function(i) colSums((t(X)-C[i,])^2))); C <- rbind(C,X[sample(nrow(X),1,prob=d),]) }; C }
em <- function(X,k){ n <- nrow(X); d <- ncol(X); X2 <- X^2
  if (k==1) z <- rep(1,n) else z <- suppressWarnings(tryCatch(kmeans(X,kpp(X,k),iter.max=300)$cluster, error=function(e) sample(rep_len(1:k,n))))
  R <- outer(z,1:k,"==")*1; old <- -Inf; conv <- FALSE
  for (it in 0:1000) { nk <- colSums(R)+1e-15; mu <- crossprod(R,X)/nk; v <- pmax(crossprod(R,X2)/nk-mu^2,0)+1e-6; pi <- nk/n
    iv <- 1/v; L <- -0.5*(X2%*%t(iv)-2*X%*%t(mu*iv)+rep(rowSums(mu^2*iv)+rowSums(log(v))+d*log(2*base::pi)-2*log(pi),each=n))
    m <- L[cbind(1:n,max.col(L,"first"))]; ll <- m+log(rowSums(exp(L-m))); R <- exp(L-ll); a <- mean(ll)
    if (it>0 && abs(a-old)<1e-6) { conv <- TRUE; break }; old <- a }
  list(ll=a,mu=mu,v=v,pi=pi,conv=conv) }
best <- function(X,k,s){ B <- NULL; for(i in 1:s){ f <- em(X,k); if (is.null(B)||f$ll>B$ll) B <- f }; B }
asg <- function(f,X){ L <- sapply(seq_along(f$pi),function(j) log(f$pi[j])-.5*colSums((t(X)-f$mu[j,])^2/f$v[j,])-.5*sum(log(f$v[j,]))); max.col(L,"first") }
ari <- function(a,b){ t <- table(a,b); c2 <- function(x) sum(x*(x-1)/2); s <- c2(t); r <- c2(rowSums(t)); c <- c2(colSums(t)); e <- r*c/(n*(n-1)/2); if (r==c && s==r) 1 else (s-e)/((r+c)/2-e) }
RNGkind("L'Ecuyer-CMRG"); set.seed(20261210)     # GUESS: own seeds
FT <- mclapply(1:9, function(k) best(X,k,20), mc.cores=5)
bic <- sapply(1:9,function(k) -2*n*FT[[k]]$ll+(2*k*dd+k-1)*log(n)); gain <- -diff(bic)
Z <- lapply(FT,function(f) asg(f,X))
BT <- mclapply(1:200, function(b){ Y <- X[sample(n,n,TRUE),]; sapply(2:8,function(k) ari(Z[[k]],asg(best(Y,k,5),X))) }, mc.cores=5)
med <- apply(do.call(cbind,BT),1,median)
o <- data.frame(k=1:9,bic=round(bic,1),gain_to_next=round(c(gain,NA),1),gain_ratio=round(c(gain,NA)/gain[1],3),median_ari=c(NA,round(med,3),NA),min_size=sapply(Z,function(z) min(table(z))),converged=sapply(FT,`[[`,"conv"))
o$a <- o$gain_ratio<.10; o$b <- o$median_ari>=.8; o$c <- o$min_size>=15; o$passes <- o$a&o$b&o$c; o[c(1,9),c("a","b","c","passes")] <- NA
write.csv(o,"types_k_rule.csv",row.names=FALSE); print(o)
ok <- which(o$passes); cat("chosen k:", if (length(ok)) ok[1] else "none passes; k = 2 reported as unstable","\n")
K <- if (length(ok)) ok[1] else 2; z <- Z[[K]]; z <- match(z, order(-tapply(RAW[,"urbana"],z,mean)))
S <- do.call(rbind,lapply(1:K,function(t){ i <- which(z==t); q <- quantile(replicate(2000,{j <- sample(i,length(i),TRUE); sum(k[j])/sum(N[j])}),c(.025,.975))
  data.frame(type=t,municipalities=length(i),urban_mean=round(mean(RAW[i,"urbana"]),3),earlier_rate_mean=round(mean(RAW[i,"previa"]),2),share=round(100*sum(k[i])/sum(N[i]),2),lo=round(100*q[1],2),hi=round(100*q[2],2)) }))
write.csv(S,"types_shares.csv",row.names=FALSE); print(S); print(Sys.time()-T0)
