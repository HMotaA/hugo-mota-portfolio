# The shared spread by mgcv, a second program: 11 sets of department slopes under one ridge penalty (paraPen).
# Usage: Rscript second_fit.R frame.csv out.csv ; the frame is what spread.py writes with the step `frame`.
suppressMessages(library(mgcv))
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1])
own <- grep("^v_", names(d), value = TRUE)
fixed <- grep("^(v|f)_", names(d), value = TRUE)
d$departamento <- factor(d$departamento)
d$muni <- factor(d$muni_2002)
hot <- model.matrix(~ 0 + departamento, d)
d$Z <- do.call(cbind, lapply(own, function(v) hot * d[[v]]))
f <- as.formula(paste("cbind(y, n - y) ~", paste(fixed, collapse = " + "), "+ Z + s(departamento, bs = 're') + s(muni, bs = 're')"))
fit <- gam(f, family = binomial, data = d, method = "REML", paraPen = list(Z = list(diag(ncol(d$Z)))))
v <- gam.vcomp(fit)
sd <- if (is.matrix(v)) v[, 1] else v
out <- data.frame(component = c("department slopes", "department", "municipality"),
                  sd = c(1 / sqrt(unname(fit$sp[1])), unname(sd[grep("departamento", names(sd))]), unname(sd[grep("muni", names(sd))])),
                  criterion = as.numeric(fit$gcv.ubre), converged = fit$converged)
print(out)
print(sd)
write.csv(out, args[2], row.names = FALSE)
