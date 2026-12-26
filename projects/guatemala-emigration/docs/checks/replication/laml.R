# Same criterion as mgcv's REML for this model (Laplace approximate restricted likelihood, binomial-logit),
# with the diagonal municipality effect eliminated by a Schur complement, so 2,400 refits take minutes, not hours.
laml_fit <- function(Xf, dep, k, N) {
  dep <- droplevels(dep); Zd <- model.matrix(~dep-1); W <- cbind(1,Xf,Zd); q <- ncol(Zd); p <- ncol(W)-q; n <- length(k)
  st <- list(b=rep(0,ncol(W)), u=rep(0,n)); st$b[1] <- qlogis(sum(k)/sum(N))
  inner <- function(th, s0) { ld <- exp(-th[1]); lm <- exp(-th[2]); b <- s0$b; u <- s0$u; pen <- c(rep(0,p),rep(ld,q))
    ob <- function(b,u){ e <- drop(W%*%b)+u; sum(k*e-N*log1p(exp(e)))-sum(pen*b^2)/2-lm*sum(u^2)/2 }; f <- ob(b,u)
    for (it in 1:200) { e <- drop(W%*%b)+u; mu <- plogis(e); w <- N*mu*(1-mu); gr <- k-N*mu
      gu <- gr-lm*u; gb <- drop(crossprod(W,gr))-pen*b; dg <- w+lm
      H <- crossprod(W, W*(w-w^2/dg)); diag(H) <- diag(H)+pen; R <- chol(H)
      db <- backsolve(R, forwardsolve(t(R), gb-drop(crossprod(W, w*gu/dg)))); du <- (gu-w*drop(W%*%db))/dg
      s <- 1; repeat { f1 <- ob(b+s*db,u+s*du); if (is.finite(f1) && f1>=f-1e-9*abs(f)*1e-3 || s<1e-8) break; s <- s/2 }
      b <- b+s*db; u <- u+s*du; if (max(abs(c(db,du)))<1e-9) break; f <- f1 }
    e <- drop(W%*%b)+u; mu <- plogis(e); w <- N*mu*(1-mu); dg <- w+lm; H <- crossprod(W,W*(w-w^2/dg)); diag(H) <- diag(H)+pen
    R <- chol(H); list(b=b,u=u,R=R,v= ob(b,u) + q*log(ld)/2 + n*log(lm)/2 - sum(log(dg))/2 - sum(log(diag(R)))) }
  env <- new.env(); env$s <- st
  fn <- function(th){ th <- pmin(pmax(th,-14),6); r <- inner(th, env$s); env$s <- r[c("b","u")]; -r$v }
  o <- optim(c(-1.5,-1), fn, method="BFGS", control=list(reltol=1e-12, maxit=200), gr=function(th){h<-1e-4; c(fn(th+c(h,0))-fn(th-c(h,0)), fn(th+c(0,h))-fn(th-c(0,h)))/(2*h)})
  r <- inner(o$par, env$s); Vb <- chol2inv(r$R); i <- 1+seq_len(ncol(Xf))
  list(b=setNames(r$b[i],colnames(Xf)), se=setNames(sqrt(diag(Vb)[i]),colnames(Xf)), var=exp(o$par), conv=o$convergence, u=r$u)
}
