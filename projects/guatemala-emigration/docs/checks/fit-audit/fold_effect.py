"""What the one wrong prediction fold of the second round changes: (c), upper-bound run, department 16 left out.

Usage, from the project root, after mixed.py: .venv/bin/python docs/checks/fit-audit/fold_effect.py <scratch>
Error and gain over (b) come from the error sums of the 18 folds (published calls and best fits). mgcv itself is then
started from the better SDs, as a third opinion on the criterion. Aggregates only.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402, S603

import json
import subprocess
import tempfile

sys.path[:0] = [".", "docs/checks/fit-audit"]
import jobs as jb
import numpy as np
import pandas as pd

from src import compare as cp
from src import predict_base as pb
from src.sensitivity import variants

RUN, DEPARTMENT = "cota_superior", 16
START = """
suppressMessages(library(mgcv))
a <- commandArgs(TRUE); d <- read.csv(a[1]); e <- read.csv(a[2]); terms <- strsplit(a[3], ",")[[1]]
sd <- as.numeric(strsplit(a[4], ",")[[1]])
d$departamento <- factor(d$departamento); d$muni <- factor(d$muni_2002); d$sp <- d$muni; lv <- levels(d$muni)
e <- e[e$km <= 100 & e$muni_a %in% d$muni_2002 & e$muni_b %in% d$muni_2002, ]
nb <- lapply(as.integer(lv), function(m) match(as.character(c(e$muni_b[e$muni_a == m], e$muni_a[e$muni_b == m])), lv))
names(nb) <- lv
f <- as.formula(paste("cbind(y, n - y) ~", paste(terms, collapse = " + "),
  "+ s(departamento, bs = 're') + s(muni, bs = 're') + s(sp, bs = 'mrf', xt = list(nb = nb))"))
g <- gam(f, family = binomial, data = d, method = "REML", fit = FALSE)
scale <- sapply(g$smooth, `[[`, "S.scale")
fit <- gam(f, family = binomial, data = d, method = "REML", in.out = list(sp = scale / sd^2, scale = 1))
cat(format(fit$gcv.ubre[[1]], digits = 10), sqrt(sapply(fit$smooth, `[[`, "S.scale") / fit$sp), fit$converged, "\\n")
"""


def main(argv: list[str]) -> None:
    """Print the published and the corrected error and gain, and mgcv's own answer from the better start."""
    data, geo, config = jb.tables()
    parents = set(pd.read_csv("data/crosswalk/crosswalk_2018_to_2002.csv")["cod_padre_2018"])
    d = variants(data, parents)[RUN]
    diff, size = [], []
    for g in sorted(d["departamento"].unique()):
        tr, te = pb.fold_frames(d, geo, config, g)
        b = pb.model_b(tr, te)["pred"].to_numpy() - (te["y"] / te["n"]).to_numpy()
        r = json.loads((Path(argv[0]) / "mixed" / f"SENS-{RUN}-c-fold-{g:02d}.json").read_text(encoding="utf-8"))
        diff.append(100 * np.abs(b).sum() - np.array(r["abs_error_sum"][:2]))
        size.append(len(te))
    s, n, base = np.array(diff), np.array(size), 0.0
    rng = np.random.default_rng(np.random.SeedSequence(pb.SEED).spawn(2)[1])  # src/compare.py: the published draws
    pick = [rng.choice(len(n), len(n), replace=True) for _ in range(cp.N_BOOT)]
    for name, k in (("published", 0), ("best", 1)):
        boot = np.array([s[i, k].sum() / n[i].sum() for i in pick])
        base = s[:, k].sum() / n.sum()
        sys.stdout.write(f"{name}: gain over (b) {base:.3f} ({np.quantile(boot, 0.025):.3f} to ")
        sys.stdout.write(f"{np.quantile(boot, 0.975):.3f})\n")
    job = next(j for j in jb.fold_jobs(d, geo, config, "x") if j.id == f"x-{DEPARTMENT:02d}")
    with tempfile.TemporaryDirectory(dir=argv[0]) as tmp:
        path, code = Path(tmp) / "d.csv", Path(tmp) / "s.R"
        job.data.to_csv(path, index=False)
        code.write_text(START, encoding="utf-8")
        r = json.loads((Path(argv[0]) / "mixed" / f"SENS-{RUN}-c-fold-{DEPARTMENT}.json").read_text(encoding="utf-8"))
        cmd = ["Rscript", str(code), str(path), job.graph, ",".join(job.terms), ",".join(map(str, r["sd_best"]))]
        got = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()
    sys.stdout.write(f"mgcv from its own start: REML {r['reml']:.4f}, SDs {np.round(r['sd_published'], 4)}\n")
    sys.stdout.write(f"mgcv from the better SDs: REML, SDs, converged: {got}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
