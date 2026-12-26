# The causal diagram's implied independences (pre-registration section 4 and amendment 1). No 2018 outcome is read.
source("base.R"); X <- indices(rep(TRUE,n))
B <- c("Earlier","Identity","Urban"); Bl <- c("Earlier","Education","Farm","Urban"); Bh <- c("Earlier","Farm","Identity","Urban"); Bg <- c("Earlier","Geography")
r1 <- list(list("Geography","Age",B),list("Geography","Education",B),list("Geography","Labour",Bl),list("Geography","Housing",Bh),list("Geography","Services",B),list("Identity","Urban",Bg),list("Identity","Labour",Bl),list("Farm","Age",B),list("Farm","Education",B),list("Farm","Services",B),list("Age","Education",B),list("Age","Labour",Bl),list("Age","Housing",Bh),list("Age","Services",B))
r2 <- r1[c(1,2,3,5,6,7,12)]; nd <- as.vector(table(dep)); idx <- split(1:n,dep); m <- n/18
icc <- function(v){ ms <- tapply(v,dep,mean); b <- sum(nd*(ms-mean(v))^2)/17; w <- sum((v-ms[as.character(dep)])^2)/(n-18); max(0,(b-w)/(b+(m-1)*w)) }   # one-way ANOVA estimator
rs <- function(v,S,i) lm.fit(cbind(1,X[i,S,drop=FALSE]),X[i,v])$residuals
pw <- function(ne,S){ q <- sqrt(pmax(ne-S-3,0))*atanh(.3); pnorm(q-qnorm(.975))+pnorm(-q-qnorm(.975)) }
test <- function(a,b,S,rd){ ea <- rs(a,S,1:n); eb <- rs(b,S,1:n)
  bt <- replicate(2000,{ i <- unlist(idx[sample(18,18,TRUE)],use.names=FALSE); cor(rs(a,S,i),rs(b,S,i)) })
  # GUESS: "the ICC of the residualised pair" = mean of the two residuals' ICCs. Variants: larger one, their product (z-scored), ICC_a * ICC_b.
  ia <- icc(ea); ib <- icc(eb); cand <- c(mean=(ia+ib)/2,max=max(ia,ib),product=icc(scale(ea)[,1]*scale(eb)[,1]),axb=ia*ib); ne <- n/(1+(m-1)*cand); w <- pw(ne,length(S)); names(ne) <- paste0("neff_",names(cand)); names(w) <- paste0("power_",names(cand))
  data.frame(round=rd,a=a,b=b,given=paste(S,collapse=" "),r=round(cor(ea,eb),4),p=min(1,2*min(mean(bt<=0),mean(bt>=0))),t(round(ne,1)),t(round(w,3))) }
run_round <- function(R,rd){ set.seed(20261208+rd); o <- do.call(rbind,lapply(R,function(q) do.call(rbind,lapply(V[[q[[1]]]],function(a) do.call(rbind,lapply(V[[q[[2]]]],function(b) test(a,b,unlist(V[q[[3]]],use.names=FALSE),rd)))))))
  o$holm <- p.adjust(o$p,"holm"); o$reading <- ifelse(o$holm<.05,"fails",ifelse(o$power_mean<.8,"uninformative","passes")); o }
Q <- rbind(run_round(r1,1),run_round(r2,2)); write.csv(Q,"diagram.csv",row.names=FALSE); options(width=230); print(Q[,-4]); print(table(Q$round,Q$reading)); cat("raw failures",tapply(Q$p<.05,Q$round,sum),"\n")
