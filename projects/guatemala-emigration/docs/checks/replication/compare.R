# Second step, after the first commit: published against replicated, plus the reading that explains the one real gap.
source("common.R"); source("laml.R")
pub <- read.csv(paste0(P,"reports/part2_models.csv")); rep <- read.csv("part2_coefficients.csv"); X <- indices(rep(TRUE,266)); X0 <- X*sqrt(266/265)
nm <- c(dist_capital_km="dist_capital",dist_frontera_mx_km="dist_frontera",Identity__maya="maya",Identity__idioma_maya="idioma_maya",Urban__urbana="urbana",emig_previa_1992_2002_pct="previa")
V <- list(Geography=c("dist_frontera","dist_capital"),Identity=c("maya","idioma_maya"),Urban="urbana",Earlier="previa",Age="Age",Education="Education",Farm="Farm",Labour="Labour",Housing="Housing",Services="Services")
A <- list(Geography=c(),Identity="Geography",Urban=c("Earlier","Geography"),Earlier=c("Geography","Identity"),Age=c("Earlier","Identity","Urban"),Education=c("Earlier","Identity","Urban"),Farm=c("Earlier","Geography","Identity","Urban"),Labour=c("Earlier","Education","Farm","Urban"),Housing=c("Earlier","Farm","Identity","Urban"),Services=c("Earlier","Identity","Urban"),Geography_directo="Earlier",Identity_directo=c("Geography","Earlier"))
SB <- lapply(strsplit(readLines("subsets_published.txt")," "),as.integer)
o <- do.call(rbind, mclapply(names(A), function(m){ t <- sub("_directo","",m); v <- unlist(V[c(t,A[[m]])],use.names=FALSE); d <- X0[,v,drop=FALSE]
  mu <- sapply(setdiff(v,"previa"),function(q) ave(d[,q],dep)); colnames(mu) <- paste0("m_",colnames(mu)); d <- cbind(d,mu)   # department means in EVERY model, Earlier's too
  q <- laml_fit(d,dep,k,N); own <- V[[t]]; b <- q$b[own]; se <- q$se[own]
  sh <- rowMeans(matrix(sapply(SB,function(z){ i <- !(D$departamento %in% z); sign(laml_fit(d[i,,drop=FALSE],dep[i],k[i],N[i])$b[own])==sign(b)}),length(own)))
  data.frame(model=m,term=own,second_est=b,second_lo=b-qnorm(.975)*se,second_hi=b+qnorm(.975)*se,second_p=2*pnorm(-abs(b/se)),second_sign=sh) }, mc.cores=5))
pub$term <- ifelse(pub$termino %in% names(nm), nm[pub$termino], pub$termino); rep$model <- paste0(rep$theme,ifelse(rep$kind=="direct","_directo",""))
z <- merge(merge(pub[,c("modelo","term","estimado","ic_inf","ic_sup","signo_estable","estable")],rep[,c("model","term","est","lo","hi","share","stable","holm")],by.x=c("modelo","term"),by.y=c("model","term")),o,by.x=c("modelo","term"),by.y=c("model","term"))
z$diff_second <- abs(z$second_est-z$estimado); main <- !grepl("directo",z$modelo); z$second_holm <- NA; z$second_holm[main] <- p.adjust(z$second_p[main],"holm")
z$pub_holm <- NA; pz <- abs(z$estimado)/((z$ic_sup-z$ic_inf)/2/qnorm(.975)); z$pub_holm[main] <- p.adjust(2*pnorm(-pz[main]),"holm")
cat("largest gap, second run vs published: est",max(z$diff_second)," lo",max(abs(z$second_lo-z$ic_inf))," hi",max(abs(z$second_hi-z$ic_sup)),"\n")
cat("sign shares equal:",sum(abs(z$second_sign-z$signo_estable)<1e-9),"of 16; largest gap",max(abs(z$second_sign-z$signo_estable)),"\n")
r4 <- sapply(z,is.numeric); z[r4] <- lapply(z[r4],function(x) signif(round(x,6),4)); write.csv(z[,setdiff(names(z),"diff_second")],"compare_part2.csv",row.names=FALSE); options(width=220); print(z)
f <- file.path(Sys.getenv("REPL_TMP"),"repl_pred.rds")
if (file.exists(f)) { r <- readRDS(f); pp <- read.csv(paste0(P,"reports/prediccion/predicciones.csv")); aj <- readLines(paste0(P,"reports/prediccion/ajustes.json"))
  for (m in c("a","b","c","d")) { q <- pp[pp$modelo==m,]; q <- q[match(D$muni_2002,q$muni_2002),]; cat(m,"largest gap over 266, percentage points: pred",signif(100*max(abs(q$pred-r$PR[[m]][,1])),3)," lo",signif(100*max(abs(q$lo-r$PR[[m]][,2])),3)," hi",signif(100*max(abs(q$hi-r$PR[[m]][,3])),3),"\n") }
  tx <- paste(aj,collapse=""); d1 <- as.integer(gsub("\\D","",regmatches(tx,gregexpr('"depth": [0-9]+',tx))[[1]])); t1 <- as.integer(gsub("\\D","",regmatches(tx,gregexpr('"trees": [0-9]+',tx))[[1]]))
  cat("tuned (depth, trees) multiset equal:",identical(sort(paste(d1,t1)),sort(paste(r$pk[,1],r$pk[,2]))),"\n")
  write.csv(sapply(r$PR,function(o) 100*abs(obs-o[,1])), file.path(Sys.getenv("REPL_TMP"),"err.csv"), row.names=FALSE) }
