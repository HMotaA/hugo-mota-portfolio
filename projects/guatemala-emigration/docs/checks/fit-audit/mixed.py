"""Check A of RULE.md: repeat each published mixed model, read its SDs, and look for a better optimum.

Usage, from the project root (resumable: one small file per model in <scratch>/mixed, coefficients and SDs only):
  .venv/bin/python docs/checks/fit-audit/mixed.py <scratch> <processes> [text the id must contain]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402, S603

import json
import os
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_name] = "1"

import jobs as jb
import laplace as lp
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
PARTS = {
    "plain": ["dep", "muni"],
    "slope": ["dep", "muni", "slope"],
    "slope_first": ["dep", "muni", "slope"],
    "spatial": ["dep", "muni", "map"],
}


def model(job: jb.Job) -> tuple[lp.Model, list[str]]:
    """Return the job as the audit's own model, with the names of its variance components."""
    d = job.data.reset_index(drop=True)
    x = np.column_stack([np.ones(len(d)), d[job.terms].to_numpy(float)]) if job.terms else np.ones((len(d), 1))
    dep, muni = d["departamento"].to_numpy(), d["muni_2002"].to_numpy()
    cov, names = {"dep": lp.groups(dep), "muni": lp.groups(muni)}, list(PARTS[job.form])
    if "slope" in names:
        cov["slope"] = lp.groups(dep, d[job.terms[0]].to_numpy(float))
    if "map" in names:
        e = pd.read_csv(job.graph)
        e = e[e["km"] <= 100]  # noqa: PLR2004 - the study's cap
        cov["map"], pieces = lp.map_term(muni, e["muni_a"].to_numpy(), e["muni_b"].to_numpy())
        x = np.column_stack([x, pieces.astype(float)])
    if job.family == "nb":
        names.remove("muni")
    y, n = d["y"].to_numpy(float), d["n"].to_numpy(float)
    return lp.Model(y, n, x, [cov[k] for k in names], job.family), names


def repeat(job: jb.Job, engine: str = "gam") -> dict[str, float]:
    """Run the published mgcv call; return its coefficients, standard errors, SDs, criterion and convergence flag."""
    with tempfile.TemporaryDirectory(dir=os.environ.get("AUDIT_TMP")) as tmp:
        src, dst = Path(tmp) / "d.csv", Path(tmp) / "o.csv"
        job.data[["muni_2002", "departamento", "y", "n", *job.terms]].to_csv(src, index=False)
        cmd = [
            "Rscript",
            str(HERE / "published.R"),
            str(src),
            str(dst),
            job.form,
            job.family,
            engine,
            job.graph or "none",
            ",".join(job.terms),
        ]
        p = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if p.returncode:
            raise RuntimeError(f"{job.id}: {p.stderr[-500:]}")
        t = pd.read_csv(dst).set_index("what")
    out = {str(k): float(v) for k, v in t["value"].items()}
    out |= {f"se:{k[2:]}": float(v) for k, v in t["se"].items() if str(k).startswith("b:")}
    return out | {"messages": len(p.stderr.strip().splitlines())}


def errors(job: jb.Job, beta: np.ndarray) -> np.ndarray:
    """Return the held-out predictions from the fixed part."""
    if job.test is None:
        raise ValueError("no held-out rows")
    eta = beta[0] + job.test[job.terms].to_numpy(float) @ beta[1 : 1 + len(job.terms)]
    out: np.ndarray = 1 / (1 + np.exp(-eta))
    return out


def audit(job: jb.Job, r: dict[str, float]) -> dict:
    """Compare the criterion at the published SDs with the best one; return SDs, coefficients and what would change."""
    m, names = model(job)
    at = [max(r[f"sd:{k}"], np.exp(lp.LOW)) for k in names] + ([r["theta"]] if job.family == "nb" else [])
    pub = m.at(np.log(np.array(at)))
    best = m.best(np.log(np.array(at)), thorough=job.main)
    k = 1 + len(job.terms)
    se = np.sqrt(np.diag(best["cov"]))
    old = np.array([r["b:(Intercept)"], *(r["b:" + t] for t in job.terms)])
    old_se = np.array([r["se:(Intercept)"], *(r["se:" + t] for t in job.terms)])
    own = [1 + job.terms.index(t) for t in job.published if t in job.terms]
    out = {
        "id": job.id,
        "doc": job.doc,
        "script": job.script,
        "form": job.form,
        "family": job.family,
        "converged": r["converged"],
        "reml": r["reml"],
        "gap": best["crit"] - pub["crit"],
        "starts": best["starts"],
        "names": names,
        "sd_published": [r[f"sd:{n}"] for n in names],
        "sd_best": np.exp(best["log_sd"][: len(names)]).tolist(),
        "theta": [r["theta"], float(np.exp(best["log_sd"][-1]))] if job.family == "nb" else None,
        "gap_to_printed": max((abs(r["b:" + t] - v) for t, v in job.published.items() if t in job.terms), default=None),
        "same_sds_coef": float(np.abs(pub["beta"][:k] - old).max()),
        "own": {job.terms[i - 1]: [old[i], old_se[i], best["beta"][i], se[i]] for i in own},
        "largest_change": float(np.abs(best["beta"][:k] - old).max()),
    }
    if job.test is not None:
        rate = (job.test["y"] / job.test["n"]).to_numpy(float)
        a, b = errors(job, old), errors(job, best["beta"])
        out["abs_error_sum"] = [float(100 * np.abs(a - rate).sum()), float(100 * np.abs(b - rate).sum()), len(rate)]
        if "pred" in job.test:
            out["gap_to_printed"] = float(np.abs(a - job.test["pred"].to_numpy(float)).max())
    return out


def one(args: tuple[jb.Job, str]) -> str:
    """Do one job unless its file exists."""
    job, folder = args
    path = Path(folder) / f"{job.id.replace('/', '_')}.json"
    if path.exists():
        return "kept"
    try:
        r = repeat(job)
        out = audit(job, r)
    except Exception as e:  # noqa: BLE001 - one failed model must not stop the others; it is reported as not checked
        path.with_suffix(".failed").write_text(f"{type(e).__name__}: {e}"[:600] + "\n", encoding="utf-8")
        return f"FAILED {job.id}"
    path.with_suffix(".part").write_text(json.dumps(out) + "\n", encoding="utf-8")
    path.with_suffix(".part").rename(path)
    sds = zip(out["names"], out["sd_published"], out["sd_best"], strict=True)
    return f"{job.id} gap {out['gap']:.4f} " + " ".join(f"{n} {a:.4f}/{b:.4f}" for n, a, b in sds)


def main() -> None:
    """Run the jobs that are not done."""
    scratch, processes = Path(sys.argv[1]), int(sys.argv[2])
    text = sys.argv[3] if len(sys.argv) > 3 else ""  # noqa: PLR2004 - optional argument
    folder = scratch / "mixed"
    folder.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jb.all_jobs(scratch) if text in j.id and not (folder / f"{j.id}.json").exists()]
    with ProcessPoolExecutor(processes) as pool:
        for i, line in enumerate(pool.map(one, [(j, str(folder)) for j in todo]), 1):
            sys.stdout.write(f"{i}/{len(todo)} {line}\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
