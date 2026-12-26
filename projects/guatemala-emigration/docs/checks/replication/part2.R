source("common.R"); source("laml.R")
X <- indices(rep(TRUE,266), TRUE)
write.csv(data.frame(theme=names(attr(X,"ev")), explained=round(attr(X,"ev"),4)), "pca_explained.csv", row.names=FALSE)
V <- list(Geography=c("dist_frontera","dist_capital"), Identity=c("maya","idioma_maya"), Urban="urbana", Earlier="previa",
 Age="Age", Education="Education", Farm="Farm", Labour="Labour", Housing="Housing", Services="Services")
A <- list(Geography=c(), Identity="Geography", Urban=c("Earlier","Geography"), Earlier=c("Geography","Identity"),
 Age=c("Earlier","Identity","Urban"), Education=c("Earlier","Identity","Urban"), Farm=c("Earlier","Geography","Identity","Urban"),
 Labour=c("Earlier","Education","Farm","Urban"), Housing=c("Earlier","Farm","Identity","Urban"), Services=c("Earlier","Identity","Urban"))
# plus the two "direct" models: Earlier added
specs <- c(lapply(names(V), function(t) list(t=t, kind="main", adj=A[[t]])),
  list(list(t="Geography",kind="direct",adj="Earlier"), list(t="Identity",kind="direct",adj=c("Geography","Earlier"))))
fitm <- function(s, keep=rep(TRUE,266), full=FALSE) {
  vars <- unlist(V[c(s$t, s$adj)], use.names=FALSE); d <- as.data.frame(X[,vars,drop=FALSE])
  if (s$t!="Earlier") for (v in setdiff(vars,"previa")) d[[paste0("m_",v)]] <- ave(d[[v]], dep)  # Mundlak means
  if (!full) { q <- laml_fit(as.matrix(d[keep,,drop=FALSE]), dep[keep], k[keep], N[keep]); return(q$b[V[[s$t]]]) }
  q <- laml_fit(as.matrix(d), dep, k, N)
  rhs <- names(d); d$dep <- dep; d$muni <- factor(seq_len(266)); d$k <- k; d$o <- N-k
  d <- droplevels(d[keep,])
  g <- gam(as.formula(paste("cbind(k,o) ~", paste(rhs,collapse="+"), "+ s(dep,bs='re') + s(muni,bs='re')")), family=binomial, data=d, method="REML")
  own <- V[[s$t]]; b <- coef(g)[own]
  se <- sqrt(diag(g$Vp))[match(own,names(coef(g)))]
  data.frame(theme=s$t, kind=s$kind, term=own, est=b, lo=b-qnorm(.975)*se, hi=b+qnorm(.975)*se, p=2*pnorm(-abs(b/se)), conv=g$converged, laml_est=round(q$b[own],4), laml_se_ratio=round(q$se[own]/se,4)) }
t0 <- Sys.time(); R <- do.call(rbind, mclapply(specs, fitm, full=TRUE, mc.cores=5)); print(R); print(Sys.time()-t0)
set.seed(20261208); all3 <- combn(levels(dep),3); sub <- all3[,sample(ncol(all3),200)]   # GUESS: own R seed; numpy stream not available
jobs <- expand.grid(j=1:200, m=seq_along(specs))
S <- mclapply(seq_len(nrow(jobs)), function(i) { s <- specs[[jobs$m[i]]]
  tryCatch(fitm(s, !(dep %in% sub[,jobs$j[i]])), error=function(e) rep(NA_real_, length(V[[s$t]]))) }, mc.cores=5)
R$share <- unlist(lapply(seq_along(specs), function(m){ M <- do.call(rbind, S[jobs$m==m]); full <- R$est[R$theme==specs[[m]]$t & R$kind==specs[[m]]$kind]
  colMeans(sweep(sign(M),2,sign(full),"=="), na.rm=TRUE) }))
ALL <- do.call(rbind, mclapply(specs, function(s) { M <- apply(all3,2,function(z) fitm(s, !(dep %in% z))); if (is.null(dim(M))) M <- t(M)
  data.frame(share816=rowMeans(sign(M)==sign(R$est[R$theme==s$t & R$kind==s$kind]))) }, mc.cores=5)); R$share_all816 <- round(ALL$share816,4)
R$failed <- unlist(lapply(seq_along(specs), function(m){ M <- do.call(rbind,S[jobs$m==m]); colSums(is.na(M)) }))
R$stable <- (R$lo>0 | R$hi<0) & R$share>=.8
R$holm <- NA; i <- R$kind=="main"; stopifnot(sum(i)==12); R$holm[i] <- p.adjust(R$p[i],"holm")
R[c("est","lo","hi")] <- round(R[c("est","lo","hi")],4); R$p <- signif(R$p,4); R$holm <- signif(R$holm,4)
write.csv(R,"part2_coefficients.csv",row.names=FALSE); print(R); print(attr(X,"ev")); print(Sys.time()-t0)
