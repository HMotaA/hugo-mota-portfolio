# Check of a fitted mgcv model, sourced by every fitting script in src/. A fit can report convergence and still
# be wrong: docs/checks/part4-variance/ found a department SD of 0.02 where a second search found 0.60. So every
# fit's convergence flags and every random-effect SD are looked at. A finding is a warning on stderr, which
# src/rlog.py keeps in the log or raises as a Python warning; the fit itself is not changed.
COLLAPSED_SD <- 0.05

check_fit <- function(fit, name) {
  flags <- c(iterations = isTRUE(fit$converged))
  # the outer search for the smoothing parameters, when the fitter ran one
  if (!is.null(fit$outer.info$conv)) flags["smoothing"] <- identical(fit$outer.info$conv, "full convergence")
  if (!all(flags)) {
    warning(name, ": fit did not converge (", paste(names(flags)[!flags], collapse = ", "), ")", call. = FALSE)
  }
  est <- coef(fit)
  if (any(!is.finite(est)) || any(!is.finite(diag(fit$Vp)))) {
    stop(name, ": an estimate or its variance is not finite", call. = FALSE)
  }
  re <- Filter(function(s) inherits(s, "random.effect"), fit$smooth)
  # the SDs that gam.vcomp prints: mgcv rescales each penalty by S.scale
  sds <- vapply(re, function(s) sqrt(fit$sig2 * s$S.scale[1] / fit$sp[[s$label]]), numeric(1))
  names(sds) <- vapply(re, function(s) s$label, character(1))
  low <- sds < COLLAPSED_SD
  if (any(low)) {
    warning(name, ": random-effect SD near 0, check it with a second search: ",
            paste(sprintf("%s = %.4f", names(sds)[low], sds[low]), collapse = ", "), call. = FALSE)
  }
  invisible(sds)
}
