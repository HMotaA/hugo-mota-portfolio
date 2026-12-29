# Is the best answer really where the fit stopped? Written after Part 4's bam(fREML, discrete = TRUE) left a department SD
# at 0.02 (best: 0.60) and reported convergence (docs/checks/part4-variance). check_variances() scores the model again on a
# coarse grid of SDs and STOPS with an error if any point beats the fit.
#
# How to use it, right after any fit with random effects and before its results are written:
#   source("src/variance_check.R")
#   fit <- bam(f, family = binomial, data = d, method = "fREML", discrete = TRUE)
#   check_mgcv(fit, function(sp) bam(f, family = binomial, data = d, method = "fREML", discrete = TRUE, sp = sp))
# The second argument is the SAME call with `sp = sp` added. For another tool, call check_variances(score, sd) with a
# function that gives the criterion (lower is better) at fixed SDs, and the named SDs of the fit. Copy the SDs it prints
# into docs/checks/fit-audit/fits.csv. It costs up to 7 fits per variance plus 5, each with its SDs fixed. The grid moves one
# SD at a time, then all to the same value. It also STOPS when moving one SD never changes the score: then
# refit() ignores `sp`, or the data say nothing about that variance, and nothing was tested. A pass means no point of it is
# better, not that the optimum is proven.

GRID <- c(0.4, 0.8, 0.2, 1.6, 0.1)  # log-odds scale, the likeliest first: the check stops at the first better point
NO_CHANGE <- 1e-6  # score units: over a grid that spans 0.1 to 1.6, a score that moves less does not depend on the SD

# score: function(sd) giving the criterion, lower is better. sd: the fitted SDs, named. tolerance: how much better a point
# must be; bam's own noise is about 0.1. Prints the fitted SDs; returns the grid and its scores, invisibly.
check_variances <- function(score, sd, grid = GRID, tolerance = 0.5) {
  stopifnot(is.numeric(sd), length(sd) > 0, !is.null(names(sd)), all(is.finite(sd)), all(sd > 0), length(grid) > 0)
  cat(sprintf("SD %s = %.4g\n", names(sd), sd), sep = "")
  fitted <- score(sd)
  if (!is.finite(fitted)) stop("variance check: the criterion at the fitted SDs is not a number")
  points <- list()
  moved <- integer(0)  # which SD each point moves; 0 for all of them
  for (i in order(sd)) for (s in c(grid, sd[[i]] * c(0.5, 2))) {
    points <- c(points, list(replace(sd, i, s)))
    moved <- c(moved, i)
  }
  if (length(sd) > 1) for (s in grid) {
    points <- c(points, list(replace(sd, seq_along(sd), s)))
    moved <- c(moved, 0)
  }
  values <- numeric(0)
  for (p in points) {
    value <- score(p)
    at <- paste(names(sd), signif(p, 3), sep = " = ", collapse = ", ")
    if (!is.finite(value)) stop("variance check: no criterion at SDs ", at)
    if (value < fitted - tolerance)
      stop(sprintf("variance check: the fit is not at its best answer. SDs %s score %.2f better than the fitted %s",
                   at, fitted - value, paste(names(sd), signif(sd, 3), sep = " = ", collapse = ", ")))
    values <- c(values, value)
  }
  for (i in seq_along(sd)) if (all(abs(values[moved == i] - fitted) <= NO_CHANGE))
    stop("variance check: the score never changes when the SD of ", names(sd)[i], " does, so nothing was tested: ",
         "does refit() pass `sp` on?")
  invisible(data.frame(do.call(rbind, points), score = values, fitted = fitted, check.names = FALSE))
}

# The same check for an mgcv fit (gam with REML or ML, bam with fREML) whose smooth terms have one penalty each.
check_mgcv <- function(fit, refit, grid = GRID, tolerance = 0.5) {
  if (!fit$method %in% c("REML", "ML", "fREML")) stop("variance check: fit with REML, ML or fREML, not ", fit$method)
  if (length(fit$sp) != length(fit$smooth)) stop("variance check: needs exactly one penalty per smooth term")
  sd <- sqrt(fit$sig2 * sapply(fit$smooth, `[[`, "S.scale") / fit$sp)
  names(sd) <- sapply(fit$smooth, `[[`, "label")
  score <- function(new) refit(unname(fit$sp * (sd / new)^2))$gcv.ubre[[1]]
  again <- score(sd)
  if (!isTRUE(abs(again - fit$gcv.ubre[[1]]) <= tolerance))
    stop(sprintf("variance check: refit() is not the same model: criterion %.2f, the fit has %.2f", again, fit$gcv.ubre[[1]]))
  check_variances(score, sd, grid, tolerance)
}
