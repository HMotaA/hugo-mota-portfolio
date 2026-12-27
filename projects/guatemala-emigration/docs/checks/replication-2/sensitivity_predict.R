# The three runs of docs/rule-sensitivity.md for models (a) to (e). Usage: Rscript sensitivity_predict.R run processes
# (a) to (d) are the first replicator's code; the GP noise is divided by the target's variance (settled by B2). Nothing municipal is saved.
arg <- commandArgs(TRUE); run <- arg[1]; CORES <- as.integer(arg[2]); T0 <- Sys.time(); source("base.R")
pr <- readLines("../replication/prediction.R"); m0 <- pr[2:(grep("^fs <- list",pr)-1)]
eval(parse(text=gsub("266","n",sub('file.copy("gbm.c"','file.copy("../replication/gbm.c"',m0,fixed=TRUE)))); source("gp.R")
fs <- list(a=f_a,b=f_b,c=f_c,d=f_d,e=function(tr,te) f_e(tr,te,1000+match(dep[te][1],L),FALSE,TRUE),e_lineal=function(tr,te) f_e(tr,te,1000+match(dep[te][1],L),TRUE,TRUE)); L <- levels(dep)
jobs <- expand.grid(f=L,m=c("d","c","e","e_lineal","a","b"),stringsAsFactors=FALSE)
res <- mclapply(seq_len(nrow(jobs)), function(i) { te <- dep==jobs$f[i]; fs[[jobs$m[i]]](!te,te) }, mc.cores=CORES, mc.preschedule=FALSE); stopifnot(!any(sapply(res,inherits,"try-error")))
ks <- c("a","b","c","d","e","e_lineal"); PR <- lapply(setNames(ks,ks), function(m){ o <- matrix(NA,n,4); for (i in which(jobs$m==m)) o[dep==jobs$f[i],] <- res[[i]]; o })
err <- sapply(PR,function(o) 100*abs(obs-o[,1])); stopifnot(!anyNA(err)); set.seed(2); idx <- split(1:n,dep); B <- replicate(2000, colMeans(err[unlist(idx[sample(L,18,TRUE)]),]))
R <- do.call(rbind,lapply(ks,function(m){ o <- PR[[m]]; q <- quantile(B["b",]-B[m,],c(.025,.975)); g <- mean(err[,"b"]-err[,m]); s <- coef(lm(elogit~o[,4]))[[2]]; cv <- mean(obs>=o[,2]&obs<=o[,3])
  data.frame(run=run,model=m,mae=round(mean(err[,m]),2),mae_hh=round(sum(err[,m]*N)/sum(N),2),slope=round(s,2),coverage=round(cv,3),calibrated=s>=.8&s<=1.2&cv>=.8&cv<=.97,gain=round(g,2),lo=round(q[[1]],2),hi=round(q[[2]],2),beats=m!="b"&g>=.5&q[[1]]>0) }))
write.csv(R,paste0("sensitivity_predict_",run,".csv"),row.names=FALSE); print(R); print(Sys.time()-T0)
