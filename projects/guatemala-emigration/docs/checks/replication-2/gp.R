# Model (e): Gaussian process with one length scale per input, written in base R (the study uses scikit-learn).
# Kernel C * RBF(l_1..l_p) + White; known noise per municipality; targets centred and scaled (normalize_y); maximum marginal
# likelihood by L-BFGS-B with analytic gradient; start at 1 for every parameter, plus 10 log-uniform restarts in the bounds.
KB <- function(p) list(lo=log(c(1e-5, rep(.01,p), 1e-6)), hi=log(c(1e5, rep(1000,p), 10)))   # GUESS: constant 1e-5..1e5
gp_fit <- function(X, y, alpha, seed, restarts=10, rescale=FALSE) {
  n <- nrow(X); p <- ncol(X); mu <- mean(y); sc <- sqrt(mean((y-mu)^2)); yy <- (y-mu)/sc
  a <- if (rescale) alpha/sc^2 else alpha   # scikit-learn adds alpha, as given, to the kernel of the SCALED target
  DM <- vapply(1:p, function(j) as.vector(outer(X[,j],X[,j],"-")^2), numeric(n*n)); B <- KB(p)
  parts <- function(th) { S <- exp(th[1])*exp(-.5*matrix(DM %*% exp(-2*th[2:(p+1)]), n)); K <- S; diag(K) <- diag(K)+exp(th[p+2])+a; list(S=S,R=chol(K)) }
  cache <- new.env(); cache$th <- NULL
  ev <- function(th) { if (identical(th, cache$th)) return(cache$v); cache$th <- th
    q <- tryCatch(parts(th), error=function(e) NULL)
    if (is.null(q)) return(cache$v <- list(f=1e10, g=rep(0,p+2)))
    Ki <- chol2inv(q$R); al <- drop(Ki %*% yy); M <- outer(al,al)-Ki; MS <- as.vector(M*q$S)
    g <- c(.5*sum(MS), .5*drop(crossprod(DM, MS))*exp(-2*th[2:(p+1)]), .5*sum(diag(M))*exp(th[p+2]))
    cache$v <- list(f=.5*sum(yy*al)+sum(log(diag(q$R)))+n/2*log(2*pi), g=-g) }
  set.seed(seed); st <- rbind(rep(0,p+2), t(replicate(restarts, runif(p+2,B$lo,B$hi)))); best <- NULL; vals <- c()
  for (i in 1:nrow(st)) { o <- optim(st[i,], function(t) ev(t)$f, function(t) ev(t)$g, method="L-BFGS-B", lower=B$lo, upper=B$hi, control=list(maxit=1000, factr=1e7))
    vals[i] <- o$value; if (is.null(best) || o$value < best$value) best <- o }
  q <- parts(best$par); al <- backsolve(q$R, forwardsolve(t(q$R), yy))
  list(par=best$par, X=X, R=q$R, al=al, mu=mu, sc=sc, near=sum(vals < best$value+.01)) }
gp_pred <- function(m, Xn) { p <- ncol(Xn); w <- exp(-m$par[2:(p+1)]); Q <- t(t(m$X)*w); Bn <- t(t(Xn)*w)
  d2 <- outer(rowSums(Bn^2), rowSums(Q^2), "+") - 2*Bn %*% t(Q); Ks <- exp(m$par[1])*exp(-.5*pmax(d2,0))
  v <- forwardsolve(t(m$R), t(Ks)); s2 <- exp(m$par[1])+exp(m$par[p+2])-colSums(v^2)
  list(m=drop(Ks %*% m$al)*m$sc+m$mu, sd=sqrt(pmax(s2,0))*m$sc) }
f_e <- function(tr, te, seed, linear=FALSE, rescale=FALSE) { X <- indices(tr); alpha <- 1/(k+.5)+1/(N-k+.5); base <- rep(0,length(k))
  if (linear) { q <- lm.fit(cbind(1,X[tr,"previa"]), elogit[tr])$coefficients; base <- q[1]+q[2]*X[,"previa"]; X <- X[,colnames(X)!="previa"] }
  m <- gp_fit(X[tr,], elogit[tr]-base[tr], alpha[tr], seed, rescale=rescale); r <- gp_pred(m, X[te,,drop=FALSE])
  o <- out(r$m+base[te], r$sd); attr(o,"par") <- setNames(m$par, c("const",colnames(X),"white")); attr(o,"near") <- m$near; o }
