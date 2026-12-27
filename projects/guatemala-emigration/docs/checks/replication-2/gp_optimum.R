# Second step: which optimum is better? Per fold and GP version, with alpha rescaled as the study does: the likelihood reached
# from the study's published length scales, from 11 starts, and from 41 starts; and the scores of the 41-start fits.
CORES <- 3; T0 <- Sys.time()
src <- readLines("../replication/common.R"); eval(parse(text=sub("apply(X[fit,,drop=FALSE],2,sd)", "apply(X[fit,,drop=FALSE],2,function(v) sqrt(mean((v-mean(v))^2)))", src, fixed=TRUE)))
z <- qnorm(.95); out <- function(eta,sd) cbind(p=plogis(eta), lo=plogis(eta-z*sd), hi=plogis(eta+z*sd), eta=eta); source("gp.R")
g0 <- paste(deparse(gp_fit), collapse="\n"); g1 <- sub("set.seed(seed)", "set.seed(seed); extra <- get0('EXTRA', envir=globalenv())", g0, fixed=TRUE); g1 <- sub("best <- NULL", "if (!is.null(extra)) st <- extra; best <- NULL", g1, fixed=TRUE); g1 <- sub("near = ", "nll = best$value, near = ", g1, fixed=TRUE); stopifnot(grepl('st <- extra',g1), grepl("get0('EXTRA'",g1,fixed=TRUE), grepl('nll = best$value',g1,fixed=TRUE)); gp_fit <- eval(parse(text=g1))
g2 <- sub('attr(o, "near") <- m$near', 'attr(o, "near") <- m$nll', paste(deparse(f_e),collapse="\n"), fixed=TRUE); stopifnot(grepl("m$nll",g2,fixed=TRUE)); f_e <- eval(parse(text=g2))
pub <- read.csv(file.path(Sys.getenv("REPL2_TMP", tempdir()),"ls.csv")); L <- levels(dep); J <- expand.grid(f=L,lin=c(FALSE,TRUE),stringsAsFactors=FALSE); formals(gp_fit)$restarts <- as.integer(commandArgs(TRUE)[1])
r <- mclapply(1:36, function(i) { te <- dep==J$f[i]; q <- pub[pub$fold==J$f[i] & pub$lin==J$lin[i],]; nm <- if (J$lin[i]) setdiff(INP,"previa") else INP; l <- log(q$ls[match(nm,q$input)]); stopifnot(!anyNA(l))
  EXTRA <<- do.call(rbind,lapply(c(-1,0,1,3), function(a) rbind(c(a,l,-2),c(a,l,-6),c(a,l,-13)))); a <- f_e(!te,te,1,J$lin[i],TRUE); EXTRA <<- NULL; b <- f_e(!te,te,5000+i,J$lin[i],TRUE); list(pub=attr(a,"near"), many=attr(b,"near"), o=b) }, mc.cores=CORES, mc.preschedule=FALSE); stopifnot(!any(sapply(r,inherits,"try-error")))
A <- data.frame(fold=J$f,lin=J$lin,from_published=sapply(r,`[[`,"pub"),many=sapply(r,`[[`,"many")); A$published_worse_by <- round(A$from_published-A$many,3)
cat("starts:",as.integer(commandArgs(TRUE)[1])+1,"\n"); print(A)
S <- do.call(rbind,lapply(c(FALSE,TRUE),function(l){ o <- matrix(NA,266,4); for (i in which(J$lin==l)) o[dep==J$f[i],] <- r[[i]]$o; e <- 100*abs(obs-o[,1]); eb <- numeric(266); for (f in L) { tr <- dep!=f; d <- data.frame(k=k,o=N-k,x=D$emig_previa_1992_2002_pct); eb[!tr] <- 100*abs(obs[!tr]-plogis(predict(glm(cbind(k,o)~x,binomial,d[tr,]),d[!tr,]))) }
  data.frame(model=if(l)"e_lineal" else "e", mae=round(mean(e),2), gain=round(mean(eb-e),2), slope=round(coef(lm(elogit~o[,4]))[[2]],2), coverage=round(mean(obs>=o[,2]&obs<=o[,3]),3), folds_published_worse_by_0.1=sum(A$published_worse_by[A$lin==l]>.1), folds_published_better_by_0.1=sum(A$published_worse_by[A$lin==l]< -.1)) }))
write.csv(S,"gp_optimum.csv",row.names=FALSE); print(S); print(Sys.time()-T0)
