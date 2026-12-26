# Models (a) to (e) and e_lineal over 18 department folds, GP seeds, and the detectable gain (docs/rule-mde.md).
# (a) to (d) are the first replicator's code, run in memory; no municipal value is printed or saved.
T0 <- Sys.time(); CORES <- 3
src <- readLines("../replication/common.R")   # one change: SD with n, as the first replication found the study does
s2 <- sub("apply(X[fit,,drop=FALSE],2,sd)", "apply(X[fit,,drop=FALSE],2,function(v) sqrt(mean((v-mean(v))^2)))", src, fixed=TRUE); stopifnot(!identical(src,s2)); eval(parse(text=s2))
pr <- readLines("../replication/prediction.R"); m0 <- pr[2:(grep("^fs <- list",pr)-1)]
m1 <- sub('file.copy("gbm.c"','file.copy("../replication/gbm.c"',m0,fixed=TRUE); stopifnot(!identical(m0,m1)); eval(parse(text=m1)); source("gp.R")
fs <- list(a=f_a,b=f_b,c=f_c,d=f_d); L <- levels(dep)
jobs <- rbind(expand.grid(f=L,m=c("c","d","a","b"),rep=0,stringsAsFactors=FALSE), expand.grid(f=L,m=c("e","e_lineal"),rep=1:4,stringsAsFactors=FALSE),
  expand.grid(f=L,m=c("e_scaled","e_lineal_scaled"),rep=1,stringsAsFactors=FALSE))
one <- function(i) { j <- jobs[i,]; te <- dep==j$f; if (j$rep==0) return(fs[[j$m]](!te,te))
  f_e(!te, te, seed=1000*j$rep+match(j$f,L), linear=grepl("lineal",j$m), rescale=grepl("scaled",j$m)) }
res <- mclapply(seq_len(nrow(jobs)), one, mc.cores=CORES, mc.preschedule=FALSE); stopifnot(!any(sapply(res,inherits,"try-error")))
key <- ifelse(jobs$rep<=1, jobs$m, paste0(jobs$m,"#",jobs$rep)); ks <- unique(key)
PR <- lapply(setNames(ks,ks), function(m){ o <- matrix(NA,266,4); for (i in which(key==m)) o[dep==jobs$f[i],] <- res[[i]]; o })
err <- sapply(PR,function(o) 100*abs(obs-o[,1])); stopifnot(!anyNA(err))
sc <- data.frame(model=ks, mae=colMeans(err), mae_hh=colSums(err*N)/sum(N), slope=sapply(PR,function(o) coef(lm(elogit~o[,4]))[2]), coverage=sapply(PR,function(o) mean(obs>=o[,2]&obs<=o[,3])))
sc$calibrated <- sc$slope>=.8&sc$slope<=1.2&sc$coverage>=.8&sc$coverage<=.97
set.seed(2); idx <- split(1:266,dep); B <- replicate(2000, colMeans(err[unlist(idx[sample(L,18,TRUE)]),]))
cmp <- do.call(rbind,lapply(setdiff(ks,"b"),function(m){ q <- quantile(B["b",]-B[m,],c(.025,.975)); g <- sc["b","mae"]-sc[m,"mae"]; data.frame(model=m,gain=g,lo=q[[1]],hi=q[[2]],beats=g>=.5&q[[1]]>0) }))
rd <- function(x){ for (n in intersect(names(x),c("mae","mae_hh","slope","gain","lo","hi"))) x[[n]] <- round(x[[n]],2); if ("coverage" %in% names(x)) x$coverage <- round(x$coverage,3); x }
w <- function(x,n) { write.csv(x, paste0(n,".csv"), row.names=FALSE); print(x, row.names=FALSE) }
w(rd(sc),"prediction_scores"); w(rd(cmp),"prediction_gains")
# length-scale rule: a "second reading" only if an input is in the top 3 by 1/length scale in at least 80% of the folds
w(do.call(rbind,lapply(1:4,function(r) { ls <- sapply(which(key==if (r==1) "e" else paste0("e#",r)), function(i) attr(res[[i]],"par"))[2:13,]
  data.frame(rep=r, input=rownames(ls), top3_share=round(rowMeans(apply(ls,2,rank,ties.method="first")<=3),3), median_length_scale=signif(exp(apply(ls,1,median)),3), share_at_upper_bound=round(rowMeans(ls>log(999)),3)) })),"gp_length_scales")
cat("of 11 starts, how many reach the best optimum\n"); print(table(unlist(lapply(res,attr,"near"))))
mm <- c("a","c","d","e","e_lineal"); DF <- err[,"b"]-err[,mm]; R0 <- sweep(DF,2,colMeans(DF)); n_d <- as.vector(table(dep)); SM <- rowsum(R0,dep); g <- colMeans(DF)
sim <- function(seed) { set.seed(seed); q <- replicate(1000, { u <- sample(18,18,TRUE); s <- SM[u,]; n <- n_d[u]; ix <- matrix(sample(18,36000,TRUE),18); nb <- colSums(matrix(n[ix],18))
    est <- colSums(s)/sum(n); lo <- sapply(1:5,function(j) quantile(colSums(matrix(s[ix,j],18))/nb,.025)); c(est,pmax(.5-est,-lo)) })
  data.frame(model=mm, seed=seed, observed_gain=round(g,2), mde80=round(apply(q[6:10,],1,function(v) sort(v)[800]),2), power_at_observed=round(rowMeans(q[6:10,]<g),3), sd_estimate=round(apply(q[1:5,],1,sd),2)) }
w(do.call(rbind,mclapply(1:4,sim,mc.cores=CORES)),"mde")
print(Sys.time()-T0)
