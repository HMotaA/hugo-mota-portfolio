"""Check E of RULE.md: every Part 4 mixed model that development data can rebuild, by an exact second method.

Usage, from the project root: .venv/bin/python docs/checks/fit-audit/part4.py <step> <scratch> [processes]
Steps: load (the development cells into one compact file), run (resumable), rows.
The published `bam(fREML, discrete = TRUE)` works on a linearised model with rounded inputs. Here the restricted
likelihood of the same model is computed from every cell: the cells enter through totals by municipality and trait,
so nothing is rounded. SDs by Nelder-Mead from two or three starts, one of them the published answer.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402, S603, S607

import json
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd
from numba import njit
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize

sys.path[:0] = [".", "docs/checks/fit-audit"]
from families import row, save

from src import part4_folds as pf
from src import part4_score as sc
from src.part4_data import CORE
from src.predict_base import INPUTS

TRAIN = Path.home() / "gtm-work" / "part4-departments" / "train.csv"
LIMIT = 0.1
SLOPES = ("mujer", "Education", "Farm", "Urban__urbana")
METHOD = "part4.py: exact Laplace REML over all cells, Nelder-Mead from 2 or 3 starts"


def load(scratch: Path) -> None:
    """Write the cells as integer codes, with one row of inputs per municipality."""
    d = pd.read_csv(TRAIN, dtype={"size_b": str, "kids_b": str})
    names, codes = [], []
    for k in CORE:
        lv = sorted(d[k].unique())
        at = d[k].map({v: i for i, v in enumerate(lv)}).to_numpy()
        codes.append(np.where(at > 0, len(names) + at - 1, -1))  # the first level is the reference
        names += [f"{k}{v}" for v in lv[1:]]
    m = d.groupby("muni_2002")[["dep", *INPUTS]].first()
    muni = d["muni_2002"].map({v: i for i, v in enumerate(m.index)}).to_numpy()
    np.savez(
        scratch / "cells.npz",
        codes=np.column_stack(codes).astype(np.int16),
        muni=muni.astype(np.int32),
        py=d["py"].to_numpy(float),
        ev=d["ev"].to_numpy(float),
        dep=m["dep"].to_numpy(),
        x=m[INPUTS].to_numpy(float),
        names=np.array(names),
    )


@njit(cache=True)
def totals(codes, muni, dep, py, ev, trait, place, by_sex, keep):  # type: ignore[no-untyped-def]  # noqa: ANN001, ANN201, C901, PLR0913
    """Return the log-likelihood, gradients and weight totals by trait, municipality and (for one slope) department."""
    nt, nm, nd = len(trait), len(place), len(by_sex)
    g_t, g_m, w_m = np.zeros(nt), np.zeros(nm), np.zeros(nm)
    w_tt, w_mt = np.zeros((nd, nt, nt)), np.zeros((nm, nt))
    g_s = np.zeros(nd)
    ll = 0.0
    for i in range(len(muni)):
        m = muni[i]
        if not keep[m]:
            continue
        eta = place[m]
        for c in codes[i]:
            if c >= 0:
                eta += trait[c]
        if codes[i, 0] >= 0:
            eta += by_sex[dep[m]]
        p = 1 / (1 + np.exp(-eta))
        r, w = ev[i] - py[i] * p, py[i] * p * (1 - p)
        ll += ev[i] * eta - py[i] * np.log1p(np.exp(eta))
        g_m[m] += r
        w_m[m] += w
        if codes[i, 0] >= 0:
            g_s[dep[m]] += r
        for a in codes[i]:
            if a >= 0:
                g_t[a] += r
                w_mt[m, a] += w
                for b in codes[i]:
                    if b >= 0:
                        w_tt[dep[m], a, b] += w
    return ll, g_t, g_m, g_s, w_tt, w_mt, w_m


class Part4:
    """The Part 4 model on some departments, with or without one slope that differs by department."""

    def __init__(self, scratch: Path, left_out: tuple[int, ...] = (), slope: str = "none") -> None:
        """Read the cells and build the municipality-level design."""
        z = np.load(scratch / "cells.npz")
        self.codes, self.muni, self.py, self.ev, self.names = z["codes"], z["muni"], z["py"], z["ev"], list(z["names"])
        self.x, code = z["x"], z["dep"]
        self.keep = ~np.isin(code, left_out)
        lv = np.unique(code)
        self.dep = np.searchsorted(lv, code)
        self.used = np.unique(self.dep[self.keep])
        self.rows = np.flatnonzero(self.keep)
        d = (self.dep[:, None] == self.used[None, :]).astype(float)
        self.slope = slope
        # columns of the place part: intercept, inputs, departments, municipalities, and a slope on an input
        cols = [np.ones((len(code), 1)), self.x, d, np.eye(len(code))[:, self.rows]]
        if slope in INPUTS:
            cols.append(d * self.x[:, [INPUTS.index(slope)]])
        self.place = np.hstack(cols)
        self.nt, self.np_ = len(self.names), self.place.shape[1]
        self.extra = len(self.used) if slope == "mujer" else 0
        self.fixed = self.nt + 1 + self.x.shape[1]
        self.theta = np.zeros(self.nt + self.np_ + self.extra)
        inside = self.keep[self.muni]
        self.theta[self.nt] = np.log(self.ev[inside].sum() / self.py[inside].sum())

    def split(self, theta: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return trait effects, place effects and the extra effect of women by department."""
        by_sex = np.zeros(self.dep.max() + 1)
        if self.extra:
            by_sex[self.used] = theta[self.nt + self.np_ :]
        return theta[: self.nt], self.place @ theta[self.nt : self.nt + self.np_], by_sex

    def at(self, log_sd: np.ndarray) -> dict:
        """Return the criterion and the coefficients at fixed log SDs (department, municipality, slope)."""
        nd, nm = len(self.used), len(self.rows)
        pen = np.zeros(len(self.theta))
        pen[self.fixed : self.fixed + nd] = np.exp(-2 * log_sd[0])
        pen[self.fixed + nd : self.fixed + nd + nm] = np.exp(-2 * log_sd[1])
        size = nd * log_sd[0] + nm * log_sd[1]
        if self.slope != "none":
            pen[self.fixed + nd + nm :] = np.exp(-2 * log_sd[2])
            size += nd * log_sd[2]
        theta, change = self.theta.copy(), np.inf
        for _ in range(60):
            ll, g_t, g_m, g_s, w_tt, w_mt, w_m = totals(
                self.codes, self.muni, self.dep, self.py, self.ev, *self.split(theta), self.keep
            )
            t, p = self.nt, self.np_
            h = np.zeros((len(theta), len(theta)))
            h[:t, :t] = w_tt.sum(axis=0)
            h[t : t + p, :t] = self.place.T @ w_mt
            h[t : t + p, t : t + p] = self.place.T @ (self.place * w_m[:, None])
            g = np.r_[g_t, self.place.T @ g_m]
            if self.extra:
                pick = (self.dep[:, None] == self.used[None, :]).astype(float)
                h[t + p :, :t] = w_tt[self.used, 0, :]
                h[t + p :, t : t + p] = pick.T @ (self.place * w_mt[:, [0]])
                h[np.arange(t + p, len(theta)), np.arange(t + p, len(theta))] = w_tt[self.used, 0, 0]
                g = np.r_[g, g_s[self.used]]
            h[np.diag_indices(len(theta))] += pen
            c = cho_factor(h, lower=True, check_finite=False)
            if change < 1e-7:  # noqa: PLR2004 - converged: this pass only refreshed the likelihood and the matrix
                break
            step = cho_solve(c, g - pen * theta, check_finite=False)
            change = float(np.abs(step).max())
            theta = theta + step * min(1.0, 3 / change)
        self.theta = theta
        crit = ll - 0.5 * float(pen @ theta**2) - size - np.log(np.diag(c[0])).sum()
        return {"crit": float(crit), "chol": c}

    def best(self, starts: list[np.ndarray]) -> tuple[float, np.ndarray, list[float]]:
        """Maximise over the log SDs from each start."""
        found = []
        for s in starts:
            s = np.clip(s, -7, 2)  # noqa: PLW2901 - the bounded start
            o = minimize(
                lambda t: -self.at(np.clip(t, -7, 2))["crit"],
                s,
                method="Nelder-Mead",
                options={"xatol": 2e-3, "fatol": 1e-4, "initial_simplex": np.vstack([s, *(s + 0.35 * np.eye(len(s)))])},
            )
            found.append((-float(o.fun), np.clip(o.x, -7, 2)))
        top = max(found, key=lambda f: f[0])
        return top[0], top[1], [f[0] for f in found]

    def table(self, chol: tuple) -> tuple[np.ndarray, np.ndarray]:
        """Return the fixed effects (intercept, traits, inputs) and their standard errors."""
        inv = cho_solve(chol, np.eye(len(self.theta))[:, : self.fixed], check_finite=False)
        order = np.r_[self.nt, np.arange(self.nt), np.arange(self.nt + 1, self.fixed)]
        return self.theta[order], np.sqrt(np.diag(inv[: self.fixed]))[order]


def predict(scratch: Path, beta: np.ndarray, deps: tuple[int, ...]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return p, py and ev of the cells of some departments, every random effect at 0."""
    z = np.load(scratch / "cells.npz")
    muni = z["muni"]
    inside = np.isin(z["dep"][muni], deps)
    codes = z["codes"][inside]
    trait = np.r_[beta[1 : 1 + len(z["names"])], 0.0]  # index -1 is the reference level
    eta = beta[0] + trait[codes].sum(axis=1) + (z["x"] @ beta[1 + len(z["names"]) :])[muni[inside]]
    return 1 / (1 + np.exp(-eta)), z["py"][inside], z["ev"][inside]


def plan(scratch: Path) -> dict[str, tuple[tuple[int, ...], str]]:
    """Return every fit: the full one, its slopes, the 18 folds and the 18 fits behind the recalibration maps."""
    deps = sorted(int(v) for v in np.unique(np.load(scratch / "cells.npz")["dep"]))
    out: dict[str, tuple[tuple[int, ...], str]] = {"P4-full": ((), "none")}
    out |= {f"P4-slope-{s}": ((), s) for s in SLOPES}
    out |= {f"P4-fold-{g:02d}": ((g,), "none") for g in deps}
    for f, g in enumerate(deps):  # src/part4_folds.py, inner_map: 3 departments drawn with child f of stream 1
        rng = np.random.default_rng(pf.seed6(1, f, 19))
        val = rng.choice([d for d in deps if d != g], pf.N_INNER, replace=False).tolist()
        out[f"P4-map-{g:02d}"] = ((g, *(int(v) for v in val)), "none")
    rng = np.random.default_rng(pf.seed6(1, 18, 19))  # src/part4_final.py: the pre-registered final map
    out["P4-map-final"] = (tuple(int(v) for v in rng.choice(deps, pf.N_INNER, replace=False)), "none")
    return out


def one(args: tuple[str, tuple[int, ...], str, str]) -> str:
    """Repeat one published call, then search with the exact criterion; keep both sets of coefficients."""
    name, left, slope, folder = args
    scratch = Path(folder)
    path, shown = scratch / "p4" / f"{name}.json", scratch / "p4" / f"{name}.csv"
    if path.exists():
        return "kept"
    if not shown.exists():
        part = shown.with_suffix(".part")
        subprocess.run(
            [
                "Rscript",
                "docs/checks/fit-audit/part4_published.R",
                str(TRAIN),
                str(part),
                ",".join(map(str, left)) or "0",
                slope,
            ],
            check=True,
            capture_output=True,
        )
        part.rename(shown)
    t = pd.read_csv(shown).set_index("what")
    parts = ["dep", "muni"] + (["slope"] if slope != "none" else [])
    sd = np.array([t.loc[f"sd:{p}", "value"] for p in parts], dtype=float)
    b = t[t.index.str.startswith("b:")].astype(float)
    m = Part4(scratch, left, slope)
    if [n[2:] for n in b.index[1:]] != [*m.names, *INPUTS]:
        raise ValueError("coefficients in another order")
    old = m.at(np.log(np.maximum(sd, 1e-3)))
    old_b, old_se = m.table(old["chol"])
    k = len(sd)
    # the first 9 fits also had a start at 0.1 and 1.2; it never found a better answer, so the others do without it
    top, at, starts = m.best([np.log(np.array([0.6, 0.8, 0.3][:k])), np.log(np.maximum(sd, 1e-3))])
    new = m.at(at)
    new_b, new_se = m.table(new["chol"])
    out = {
        "left_out": left,
        "slope": slope,
        "sd_published": sd.tolist(),
        "sd_best": np.exp(at).tolist(),
        "parts": parts,
        "freml": float(t.loc["freml", "value"]),
        "converged": float(t.loc["converged", "value"]),
        "crit": [old["crit"], top],
        "starts": starts,
        "names": ["(Intercept)", *m.names, *INPUTS],
        "bam": [b["value"].tolist(), b["se"].tolist()],
        "exact_at_published": [old_b.tolist(), old_se.tolist()],
        "best": [new_b.tolist(), new_se.tolist()],
    }
    path.with_suffix(".tmp").write_text(json.dumps(out) + "\n", encoding="utf-8")
    path.with_suffix(".tmp").rename(path)
    return f"{name} gap {top - old['crit']:.2f} published {sd.round(4)} best {np.exp(at).round(4)}"


def run(scratch: Path, processes: int, text: str = "") -> None:
    """Run every fit that has no file."""
    (scratch / "p4").mkdir(exist_ok=True)
    jobs = [(n, left, s, str(scratch)) for n, (left, s) in plan(scratch).items() if text in n]
    with ProcessPoolExecutor(processes) as pool:
        for i, line in enumerate(pool.map(one, jobs), 1):
            sys.stdout.write(f"{i}/{len(jobs)} {line}\n")
            sys.stdout.flush()


def bakeoff(scratch: Path, got: dict[str, dict], which: str) -> dict[str, dict[str, float]]:
    """Return the held-out scores of the logistic model, raw and recalibrated, from the published calls or the best."""
    raw, cal, py, ev = [], [], [], []
    for name in (n for n in got if n.startswith("P4-fold-")):
        g = got[name]["left_out"][0]
        p, a, b = predict(scratch, np.array(got[name][which][0]), (g,))
        inner = got[f"P4-map-{g:02d}"]
        q, n, e = predict(scratch, np.array(inner[which][0]), tuple(inner["left_out"][1:]))
        raw.append(p)
        cal.append(pf.apply_map(p, line(q, n, e)))
        py.append(a)
        ev.append(b)
    n, e = np.concatenate(py), np.concatenate(ev)
    pooled = line(np.concatenate(raw), n, e)
    return {
        "raw": sc.scores(np.concatenate(raw), n, e),
        "recalibrated": sc.scores(np.concatenate(cal), n, e),
        "pooled_map": {"a": pooled[0], "b": pooled[1]},
    }


def line(p: np.ndarray, py: np.ndarray, ev: np.ndarray) -> tuple[float, float]:
    """Return the recalibration line, as src/part4_folds.py's inner_map."""
    import statsmodels.api as sm  # noqa: PLC0415 - slow import, used here only

    lp = np.log(p / (1 - p))
    r = sm.GLM(np.column_stack([ev, py - ev]), sm.add_constant(lp), family=sm.families.Binomial()).fit()
    return float(r.params[0]), float(r.params[1])


def corrected(scratch: Path, got: dict[str, dict]) -> list[dict]:
    """Judge the fits of docs/checks/part4-variance (fit.R, final.R) by the exact criterion of the same model."""
    folder, out, folds = Path.home() / "gtm-work" / "part4-variance", [], []
    keys = {"P4-full": "00_none"} | {f"P4-slope-{s}": f"00_{s}" for s in SLOPES}
    keys |= {n: f"{n[-2:]}_none" for n in got if n.startswith("P4-fold-")}
    for name, key in keys.items():
        if name not in got:
            continue
        r, t = got[name], pd.read_csv(folder / f"r_{key}_coef.csv").iloc[0]
        parts = r["parts"]
        sd = [float(t[{"dep": "sd_dep", "muni": "sd_muni", "slope": "sd_pendiente"}[p]]) for p in parts]
        m = Part4(scratch, tuple(r["left_out"]), r["slope"])
        crit = m.at(np.log(sd))["crit"]
        gap = max(0.0, r["crit"][1] - crit)
        old = pd.read_csv(folder / f"r_{key}_coef.csv").set_index("termino")["estimado"]
        far = max(abs(old[n] - b) for n, b in zip(r["names"], r["best"][0], strict=True) if n in old.index)
        fits = {
            "gap": gap,
            "rows": [
                row(
                    f"P4V-{name[3:]}",
                    "docs/checks/part4-variance/README.md",
                    "docs/checks/part4-variance/fit.R",
                    "mgcv bam fREML discrete=TRUE, SDs searched by hand",
                    METHOD,
                    gap <= LIMIT,
                    f"SDs from a quadratic search; largest change of any coefficient at the exact optimum {far:.4f}"
                    + ("" if gap <= LIMIT else f"; {gap:.3f} short of the exact optimum recorded here"),
                )
                | {
                    "component": p,
                    "sd_published": round(a, 4),
                    "sd_checked": round(b, 4),
                    "criterion_published": round(-crit, 3),
                    "criterion_best": round(-max(crit, r["crit"][1]), 3),
                }
                for p, a, b in zip(parts, sd, r["sd_best"], strict=True)
            ],
        }
        if name.startswith("P4-fold-"):
            folds.append(fits)
            continue
        out += fits["rows"]
        if name == "P4-full":
            out += [
                x
                | {
                    "fit_id": "P4V-final",
                    "script": "docs/checks/part4-variance/final.R",
                    "tool": "mgcv bam fREML discrete=TRUE at fixed SDs",
                }
                for x in fits["rows"]
            ]
    if folds:
        worst, over = max(folds, key=lambda f: f["gap"]), sum(f["gap"] > LIMIT for f in folds)
        out += [
            x
            | {
                "fit_id": "P4V-leave-one-out",
                "verdict": "wrong" if over else "ok",
                "note": f"the worst of {len(folds)} leave-one-out fits; {over} over the limit. " + x["note"],
            }
            for x in worst["rows"]
        ]
    return out


def searched(scratch: Path, got: dict[str, dict]) -> list[dict]:
    """Judge search.R (branch feat/gtm-m9-part4-variance) on the full data; its own refits are still running there."""
    log = scratch / "search_control.log"
    if not log.exists() or "score" not in log.read_text(encoding="utf-8"):
        return []
    words = log.read_text(encoding="utf-8").split()
    sd = [float(words[words.index("sd_dep") + 1]), 0.8]  # search.R holds the municipality SD of fit.R
    r = got["P4-full"]
    crit = Part4(scratch).at(np.log(sd))["crit"]
    gap = max(0.0, r["crit"][1] - crit)
    note = f"control on the full data, rerun here: fREML {words[words.index('score') + 1]}; municipality held at 0.80"
    base = row(
        "P4V-search-control",
        "docs/checks/part4-variance/RULE-refits.md",
        "docs/checks/part4-variance/search.R",
        "mgcv bam fREML discrete=TRUE, department SD searched",
        METHOD,
        gap <= LIMIT,
        note,
    )
    return [
        base
        | {
            "component": c,
            "sd_published": round(a, 4),
            "sd_checked": round(b, 4),
            "criterion_published": round(-crit, 3),
            "criterion_best": round(-r["crit"][1], 3),
        }
        for c, a, b in zip(r["parts"], sd, r["sd_best"], strict=True)
    ]


def rows(scratch: Path, _: int = 0) -> None:
    """Write the rows, and the bake-off's logistic scores before and after."""
    got = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((scratch / "p4").glob("P4-*.json"))}
    out = []
    for name, r in got.items():
        gap = r["crit"][1] - r["crit"][0]
        old, new = np.array(r["bam"][0]), np.array(r["best"][0])
        moved = [
            f"{n} {old[r['names'].index(n)]:.3f} -> {new[r['names'].index(n)]:.3f}"
            for n in ("sex2", "Education", "Urban__urbana")
        ]
        if name.rsplit("-", 1)[-1].isdigit():  # one department left out: its code never stands beside a coefficient
            moved = []
        kind = name.split("-")[1]
        script = {
            "slope": "docs/checks/cluster-intervals/part4_fit.R",
            "full": "src/part4_coef.R",
            "fold": "src/part4_glm.R;docs/checks/cluster-intervals/part4_fit.R",
        }.get(kind, "src/part4_glm.R")
        # `corrected` only where docs/checks/part4-variance already holds the corrected fit; the maps were never redone
        verdict = {"verdict": "corrected"} if gap > LIMIT and kind != "map" else {}
        after = "; published number not corrected yet" if kind == "map" else "; corrected in docs/checks/part4-variance"
        note = ("; ".join(moved) + ("" if gap <= LIMIT else after)).removeprefix("; ")
        for part, a, b in zip(r["parts"], r["sd_published"], r["sd_best"], strict=True):
            out.append(
                row(
                    f"{name}-exact" if name == "P4-full" else name,
                    "docs/results-part4.md",
                    script,
                    "mgcv bam fREML discrete=TRUE, binomial",
                    METHOD,
                    gap <= LIMIT,
                    note,
                )
                | {
                    "component": part,
                    "sd_published": round(a, 4),
                    "sd_checked": round(b, 4),
                    "criterion_published": round(-r["crit"][0], 3),
                    "criterion_best": round(-r["crit"][1], 3),
                }
                | verdict
            )
    out += corrected(scratch, got) + searched(scratch, got)
    if len(got) == len(plan(scratch)):
        s = {w: bakeoff(scratch, got, w) for w in ("bam", "best")}
        text = json.dumps(s, indent=1, default=float) + "\n"
        Path("docs/checks/fit-audit/part4_scores.json").write_text(text, encoding="utf-8")
        sys.stdout.write(text)
    save(scratch, "part4", out)


if __name__ == "__main__":
    step, folder = sys.argv[1], Path(sys.argv[2])
    if step == "run":
        run(folder, int(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else "")  # noqa: PLR2004
    else:
        {"load": load, "rows": rows}[step](folder)
