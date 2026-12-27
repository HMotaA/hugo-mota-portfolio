# Second step: do more starts close the gap of the Gaussian processes in a sensitivity run? 11 starts (as blind) and 41 starts per fold.
# Usage: Rscript sensitivity_gp_starts.R run processes model...
arg <- commandArgs(TRUE); run <- arg[1]; source("base.R"); source("gp.R"); z <- qnorm(.95); out <- function(eta,sd) cbind(p=plogis(eta), lo=plogis(eta-z*sd), hi=plogis(eta+z*sd), eta=eta)
sw <- function(f,a,b) { s <- paste(deparse(f),collapse="\n"); stopifnot(grepl(a,s,fixed=TRUE)); eval(parse(text=sub(a,b,s,fixed=TRUE)),globalenv()) }
gp_fit <- sw(gp_fit,"near = ","nll = best$value, near = "); f_e <- sw(f_e,'attr(o, "near") <- m$near','attr(o, "near") <- m$nll'); L <- levels(dep); err_b <- numeric(n)
for (f in L) { tr <- dep!=f; d <- data.frame(k=k,o=N-k,x=D$emig_previa_1992_2002_pct); err_b[!tr] <- 100*abs(obs[!tr]-plogis(predict(glm(cbind(k,o)~x,binomial,d[tr,]),d[!tr,]))) }
J <- expand.grid(f=L,m=arg[-(1:2)],stringsAsFactors=FALSE)
r <- mclapply(seq_len(nrow(J)),function(i){ te <- dep==J$f[i]; l <- J$m[i]=="e_lineal"; formals(gp_fit)$restarts <<- 10; a <- f_e(!te,te,1000+match(J$f[i],L),l,TRUE); formals(gp_fit)$restarts <<- 40; b <- f_e(!te,te,7000+match(J$f[i],L),l,TRUE); if (attr(a,"near")<attr(b,"near")) list(a,0,attr(b,"near")-attr(a,"near")) else list(b,attr(a,"near")-attr(b,"near"),0) },mc.cores=as.integer(arg[2]),mc.preschedule=FALSE); stopifnot(!any(sapply(r,inherits,"try-error")))
S <- do.call(rbind,lapply(arg[-(1:2)],function(m){ i <- which(J$m==m); o <- matrix(NA,n,4); for (j in i) o[dep==J$f[j],] <- r[[j]][[1]]; e <- 100*abs(obs-o[,1]); g <- err_b-e; set.seed(2); idx <- split(1:n,dep); q <- quantile(replicate(2000,mean(g[unlist(idx[sample(L,18,TRUE)])])),c(.025,.975)); w <- sapply(r[i],`[[`,2)
  data.frame(run=run,model=m,mae=round(mean(e),2),gain=round(mean(g),2),lo=round(q[[1]],2),hi=round(q[[2]],2),slope=round(coef(lm(elogit~o[,4]))[[2]],2),coverage=round(mean(obs>=o[,2]&obs<=o[,3]),3),folds_blind_fit_was_worse_by_0.1=sum(w>.1),largest=round(max(w),2)) }))
write.csv(S,paste0("sensitivity_gp_starts_",run,".csv"),row.names=FALSE); print(S)
