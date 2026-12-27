source("common.R"); T0 <- Sys.time()
so <- file.path(tempdir(),"gbm.so"); Sys.setenv(PKG_CFLAGS="-O2")
file.copy("gbm.c", tempdir()); stopifnot(system(paste("cd",tempdir(),"&& R CMD SHLIB -o gbm.so gbm.c"), ignore.stdout=TRUE)==0); dyn.load(so)
E0 <- read.csv(paste0(P,"data/derived/vecinos_2002.csv")); E0 <- E0[E0$km<=100 & E0$muni_a %in% D$muni_2002 & E0$muni_b %in% D$muni_2002,]
a <- match(E0$muni_a,D$muni_2002); b <- match(E0$muni_b,D$muni_2002); AD <- matrix(0,266,266); AD[cbind(a,b)] <- 1; AD[cbind(b,a)] <- 1
z <- qnorm(.95); out <- function(eta,sd) cbind(p=plogis(eta), lo=plogis(eta-z*sd), hi=plogis(eta+z*sd), eta=eta)
f_a <- function(tr,te){ m <- qlogis(sum(k[tr])/sum(N[tr])); out(rep(m,sum(te)), sd(elogit[tr]-m)) }
f_b <- function(tr,te){ d <- data.frame(k=k,o=N-k,x=D$emig_previa_1992_2002_pct); g <- glm(cbind(k,o)~x,binomial,d[tr,])
  out(predict(g,d[te,]), sd(elogit[tr]-predict(g))) }
f_c <- function(tr,te){ X <- indices(tr); d <- data.frame(X,k=k,o=N-k,dep=dep,muni=factor(1:266)); dt <- droplevels(d[tr,])
  dt$m2 <- dt$muni; id <- levels(dt$muni); ii <- as.integer(id); nb <- setNames(lapply(ii, function(i) id[ii %in% which(AD[i,]>0)]), id)
  g <- gam(as.formula(paste("cbind(k,o) ~",paste(INP,collapse="+"),"+s(dep,bs='re')+s(muni,bs='re')+s(m2,bs='mrf',xt=list(nb=nb))")),
    family=binomial, data=dt, method="REML")
  capture.output(vc <- gam.vcomp(g)); vc <- vc[,1]^2   # GUESS: gam.vcomp SDs squared
  fi <- c("(Intercept)",INP); stopifnot(names(coef(g))[1:13]==fi); Xt <- cbind(1,X[te,]); eta <- drop(Xt %*% coef(g)[fi]); vf <- rowSums((Xt %*% g$Vp[seq_along(fi),seq_along(fi)])*Xt)
  sp <- predict(g,type="terms",terms="s(m2)"); out(eta, sqrt(vf+vc[1]+vc[2]+var(drop(sp)))) }
gb <- function(X,tr,te,depth,trees){ x <- X[tr,]; xt <- X[te,,drop=FALSE]
  r <- .C("gbm",nrow(x),ncol(x),nrow(xt),as.double(x),as.double(xt),as.double(k[tr]),as.double(N[tr]),as.integer(apply(x,2,order)-1L),
    as.integer(depth),as.integer(trees),50L,20L,.05,out=double(nrow(xt)*trees/50)); matrix(r$out,nrow(xt)) }
f_d <- function(tr,te){ X <- indices(tr); dv <- list(); et <- list()
  for (dp in 2:3) { e <- matrix(NA,266,40); for (h in unique(dep[tr])) { v <- tr & dep==h; e[v,] <- gb(X,tr & dep!=h,v,dp,2000) }
    et[[dp]] <- e; dv[[dp]] <- apply(e[tr,],2,function(q) -2*sum(k[tr]*q-N[tr]*log1p(exp(q)))) }
  ch <- sapply(2:3,function(dp){ w <- which(diff(dv[[dp]])>=0); if (length(w)) w[1] else 40 })
  bd <- if (dv[[3]][ch[2]] < dv[[2]][ch[1]]) 3 else 2; j <- ch[bd-1]
  r <- out(gb(X,tr,te,bd,50*j)[,j], sd(elogit[tr]-et[[bd]][tr,j])); attr(r,"pick") <- c(bd,50*j); r }
fs <- list(a=f_a,b=f_b,c=f_c,d=f_d); jobs <- expand.grid(f=levels(dep), m=c("c","d","a","b"), stringsAsFactors=FALSE)
res <- mclapply(seq_len(nrow(jobs)), function(i) { te <- dep==jobs$f[i]; fs[[jobs$m[i]]](!te,te) }, mc.cores=5, mc.preschedule=FALSE)
stopifnot(!any(sapply(res,inherits,"try-error")))
PR <- lapply(c(a="a",b="b",c="c",d="d"), function(m){ o <- matrix(NA,266,4); for (i in which(jobs$m==m)) o[dep==jobs$f[i],] <- res[[i]]; o })
err <- sapply(PR,function(o) 100*abs(obs-o[,1]))
sc <- data.frame(model=names(PR), mae=colMeans(err), mae_hh=colSums(err*N)/sum(N), slope=sapply(PR,function(o) coef(lm(elogit~o[,4]))[2]),
  coverage=sapply(PR,function(o) mean(obs>=o[,2]&obs<=o[,3])))
sc$calibrated <- sc$slope>=.8&sc$slope<=1.2&sc$coverage>=.8&sc$coverage<=.97
set.seed(1); L <- levels(dep); idx <- split(1:266,dep); B <- replicate(2000, { i <- unlist(idx[sample(L,18,TRUE)]); c(colMeans(err[i,]),mean(i)) })
cmp <- do.call(rbind,lapply(c("a","c","d"),function(m){ q <- quantile(B["b",]-B[m,],c(.025,.975)); g <- sc["b","mae"]-sc[m,"mae"]
  data.frame(model=m,gain=g,lo=q[1],hi=q[2],beats=g>=.5&q[1]>0) }))
pk <- t(sapply(res[jobs$m=="d"],attr,"pick")); print(table(depth=pk[,1],trees=pk[,2]))
rd <- function(x){ for (n in intersect(names(x),c("mae","mae_hh","slope","gain","lo","hi"))) x[[n]] <- round(x[[n]],2); if ("coverage" %in% names(x)) x$coverage <- round(x$coverage,3); x }
write.csv(rd(sc),"prediction_scores.csv",row.names=FALSE); write.csv(rd(cmp),"prediction_gains.csv",row.names=FALSE); print(rd(sc)); print(rd(cmp)); print(Sys.time()-T0)
# only for the comparison step; municipal rows stay in the scratch folder, never in the repository
if (nzchar(Sys.getenv("REPL_TMP"))) saveRDS(list(PR=PR,pk=pk), file.path(Sys.getenv("REPL_TMP"),"repl_pred.rds"))
