"""Check B of RULE.md: families of refits (subsets, leave-one-department-out, simulations), each from several starts.

Usage, from the project root: .venv/bin/python docs/checks/fit-audit/families.py <step> <scratch> [processes]
Steps: jackknife, poisson, nb, simulated, bias, linear, bam, subsets (after bam), spatial,
spatial_rows. Rows go to <scratch>/rows/<step>.csv.
Binomial refits use the compiled fitter of interval-coverage/fitter.py (same criterion as laplace.py), each started
from five places that include SDs near 0; the best is kept. Poisson and negative binomial refits use laplace.py.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402

import importlib.util
import json
import os
from concurrent.futures import ProcessPoolExecutor
from types import ModuleType

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

sys.path[:0] = [".", "docs/checks/interval-coverage", "docs/checks/fit-audit"]
import fitter
import jobs as jb
import mixed

from src import part2

COLUMNS = [
    "fit_id",
    "doc",
    "script",
    "tool",
    "criterion_published",
    "criterion_best",
    "component",
    "sd_published",
    "sd_checked",
    "second_method",
    "verdict",
    "note",
]
STARTS = np.log(np.array([[0.8, 0.6], [0.8, 0.02], [0.3, 1.5], [1.5, 0.1], [0.05, 0.05]]))  # municipality, department
LIMIT = 0.1
SIMULATED = 60  # sets per arm; set from the running time, before any was read
FAST = "interval-coverage/fitter.py: same Laplace REML, best of 5 starts"


def blocks(d: pd.DataFrame, terms: list[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return the design (terms, then the intercept), department starts, y and n, sorted by department."""
    d = d.sort_values("departamento", kind="stable")
    code = d["departamento"].to_numpy()
    start = np.r_[0, np.flatnonzero(np.diff(code)) + 1, len(code)]
    x = np.column_stack([d[terms].to_numpy(float), np.ones(len(d))])
    return x, start, d["y"].to_numpy(float), d["n"].to_numpy(float)


def criterion(x: np.ndarray, start: np.ndarray, y: np.ndarray, n: np.ndarray, theta: np.ndarray) -> float:
    """Return the criterion at given log SDs (municipality, department, slope)."""
    p = y.sum() / n.sum()
    eta = np.log((y + 10 * p) / (n - y + 10 * (1 - p)))
    return float(fitter.mode(x, x[:, 0].copy(), start, y, n, theta, eta)[0])


def best(
    x: np.ndarray, start: np.ndarray, y: np.ndarray, n: np.ndarray, slope: bool = False
) -> tuple[np.ndarray, np.ndarray, float, int]:
    """Return coefficients, log SDs and criterion of the best of the five starts, and how many starts reach it."""
    found = []
    for s in STARTS:
        t0 = np.r_[s, np.log(0.3)] if slope else s.copy()
        b, _, t, _, _ = fitter.fit(x, x[:, 0].copy(), start, y, n, t0)
        found.append((criterion(x, start, y, n, t), b, t))
    top = max(found, key=lambda f: f[0])
    return top[1], top[2], top[0], sum(f[0] > top[0] - LIMIT for f in found)


def row(fit_id: str, doc: str, script: str, tool: str, method: str, ok: bool, note: str) -> dict:  # noqa: PLR0913
    """Return one family row of fits.csv."""
    return dict.fromkeys(COLUMNS, "") | {
        "fit_id": fit_id,
        "doc": doc,
        "script": script,
        "tool": tool,
        "second_method": method,
        "verdict": "ok" if ok else "wrong",
        "note": note,
    }


def save(scratch: Path, step: str, rows: list[dict]) -> None:
    """Write a step's rows."""
    (scratch / "rows").mkdir(exist_ok=True)
    t = pd.DataFrame(rows, columns=COLUMNS)
    t.to_csv(scratch / "rows" / f"{step}.csv", index=False)
    sys.stdout.write(t[["fit_id", "verdict", "note"]].to_string() + "\n")


def subset_estimates(args: tuple[pd.DataFrame, list, tuple]) -> dict:
    """Return the best fit of every theme model without three departments."""
    frame, specs, drop = args
    out = {}
    for name, terms in specs:
        b, t, _, reached = best(*blocks(frame[~frame["departamento"].isin(drop)], terms))
        out |= {(name, x): b[i] for i, x in enumerate(terms)}
        out[(name, "_sd_dep")], out[(name, "_reached")] = np.exp(t[1]), reached
    return out


def theme_frames() -> dict[str, tuple[pd.DataFrame, pd.DataFrame]]:
    """Return the published frame and the three sensitivity frames, each with its published table."""
    from src.sensitivity import variants  # noqa: PLC0415 - only this step needs it

    data, geo, config = jb.tables()
    parents = set(pd.read_csv("data/crosswalk/crosswalk_2018_to_2002.csv")["cod_padre_2018"])
    sens = pd.read_csv("reports/sensibilidad/modelos_tema.csv")
    out = {}
    for run, d in variants(data, parents).items():
        table = pd.read_csv("reports/part2_models.csv") if run == "base" else sens[sens["corrida"] == run]
        out[run] = (part2.model_frame(d, geo, config), table)
    return out


def evidence(z: tuple, sds: np.ndarray, names: tuple[str, ...] = ("muni", "dep")) -> tuple[np.ndarray, dict]:
    """Compare one published refit with the best one; return the best coefficients and what the columns need."""
    b, theta, top, _ = best(*z)
    old = criterion(*z, np.log(np.maximum(np.asarray(sds, dtype=float), 1e-3)))
    return b, {
        "names": names,
        "old": old,
        "best": max(top, old),
        "sds": list(map(float, sds)),
        "sds_best": np.exp(theta).tolist(),
    }


def with_worst(base: dict, refits: list[dict], extra: str = "") -> list[dict]:
    """Return a family's rows: criteria and SDs are those of its worst refit, one row per variance component."""
    gaps = [r["best"] - r["old"] for r in refits]
    w = refits[int(np.argmax(gaps))]
    over = int(sum(g > LIMIT for g in gaps))
    many = f"columns: the worst of {len(refits)} refits; {over} over the limit. " if len(refits) > 1 else ""
    note = many + extra + base["note"]
    return [
        base
        | {
            "component": c,
            "criterion_published": round(-w["old"], 4),
            "criterion_best": round(-w["best"], 4),
            "sd_published": round(x, 4),
            "sd_checked": round(v, 4),
            "verdict": "wrong" if over else "ok",
            "note": note,
        }
        for c, x, v in zip(w["names"], w["sds"], w["sds_best"], strict=True)
    ]


def study_sds(frame: pd.DataFrame, specs: list, engine: str) -> dict[str, np.ndarray]:
    """Run the study's own call; return each model's (municipality, department) SDs."""
    t = part2.fit(frame, specs, Path("src/glmm.R"), engine).drop_duplicates("modelo").set_index("modelo")
    return {m: t.loc[m, ["sd_muni", "sd_dep"]].to_numpy(float) for m, _ in specs}


def subsets(scratch: Path, processes: int) -> None:
    """Sign shares over the 200 subsets of three departments, recomputed from the best fits (after step bam)."""
    rows, specs = [], part2.model_specs()
    for run, (frame, table) in theme_frames().items():
        done = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((scratch / "bam").glob(f"{run}-???.json"))]
        drops = part2.subsets(sorted(frame["departamento"].unique().tolist()), part2.N_SUB, part2.DROP, part2.SEED)
        with ProcessPoolExecutor(processes) as pool:
            got = pd.DataFrame(list(pool.map(subset_estimates, [(frame, specs, d) for d in drops], chunksize=5)))
        for r in table.itertuples():
            share = float((np.sign(got[(r.modelo, r.termino)]) == np.sign(r.estimado)).mean())
            sd = got[(r.modelo, "_sd_dep")]
            side = (share >= part2.MIN_SIGN) == (r.signo_estable >= part2.MIN_SIGN)
            base = row(
                f"SUBSETS-{run}-{r.modelo}-{r.termino}",
                "docs/results-part2.md",
                "src/part2.py;src/glmm.R",
                "mgcv bam fREML, 200 subsets of departments",
                FAST,
                True,
                f"sign kept in {200 * r.signo_estable:.0f} of 200 as published, {200 * share:.0f} at the best "
                f"fits of all 200; 80% rule {'same' if side else 'CHANGES'}; department SD at the best fits "
                f"{sd.min():.2f} to {sd.max():.2f}",
            )
            rows += with_worst(base, [d[r.modelo] for d in done], f"bam repeated on {len(done)} of the 200. ")
    save(scratch, "subsets", rows)


def jack(full: float, rest: np.ndarray) -> tuple[float, float, float, float]:
    """Return the leave-one-department-out standard error, interval (t) and p-value."""
    k = len(rest)
    se = float(np.sqrt((k - 1) / k * ((rest - full) ** 2).sum()))
    half = float(stats.t.ppf(0.975, k - 1)) * se
    return se, full - half, full + half, float(2 * stats.t.sf(abs(full / se), k - 1))


def left_out(frame: pd.DataFrame, terms: list[str], sds: dict, model: str) -> tuple[float, np.ndarray, list[dict]]:
    """Return the first coefficient at the best fit on all departments and without each, and the refits' evidence."""
    b, e = [], []
    for g in [0, *sorted(int(d) for d in frame["departamento"].unique())]:  # 0 is the fit on every department
        z = blocks(frame if g == 0 else frame[frame["departamento"] != g], terms)
        if g in sds and model in sds[g]:
            x, v = evidence(z, sds[g][model])
            e.append(v)
        else:
            x = best(*z)[0]
        b.append(x[0])
    return b[0], np.array(b[1:]), e


def compare_jack(ids: tuple[str, str, str, str], got: tuple, shown: tuple) -> dict:
    """Compare a recomputed interval with the printed one; return the family row."""
    fit_id, doc, script, tool = ids
    crosses = (got[1] * got[2] > 0) != (shown[1] * shown[2] > 0)
    return row(
        fit_id,
        doc,
        script,
        tool,
        FAST,
        True,
        f"se {shown[0]:.4f}, interval {shown[1]:.4f} to {shown[2]:.4f} as published; at the best fits "
        f"{got[0]:.4f}, {got[1]:.4f} to {got[2]:.4f}; side of 0 {'CHANGES' if crosses else 'same'}",
    )


def every_sds(scratch: Path, frame: pd.DataFrame, specs: list, engine: str, prefix: str) -> dict[int, dict]:
    """Return the SDs of the study's own calls: the full fits from check A, then refits without a department.

    A `gam` call takes minutes, so it is repeated for every sixth department only; `bam` is repeated for all 18.
    """
    full = {}
    for m, _ in specs:
        path = scratch / "mixed" / f"{prefix}{m}.json"
        if path.exists():
            r = json.loads(path.read_text(encoding="utf-8"))
            at = dict(zip(r["names"], r["sd_published"], strict=True))
            full[m] = np.array([at["muni"], at["dep"]])
    deps = sorted(int(g) for g in frame["departamento"].unique())
    pick = deps if engine == "bam" else deps[::6]
    out = {0: full}
    for g in pick:
        out[g] = study_sds(frame[frame["departamento"] != g], specs, engine)
    return out


def jackknife(scratch: Path, _: int) -> None:
    """Leave-one-department-out intervals of cluster-intervals, municipal-history and urban-shape."""
    data, geo, config = jb.tables()
    frame, rows = part2.model_frame(data, geo, config), []
    os.environ["TMPDIR"] = str(scratch / "tmp")
    sds = every_sds(scratch, frame, part2.model_specs()[:10], "gam", "P2-theme-")
    for r in pd.read_csv("docs/checks/cluster-intervals/part2_departments.csv").itertuples():
        full, rest, seen = left_out(frame, jb.first(r.modelo, r.termino), sds, r.modelo)
        ids = (
            f"JACK-CI-{r.termino}",
            "docs/results-part2.md",
            "docs/checks/cluster-intervals/part2_departments.py;src/glmm.R",
            "mgcv gam REML, 18 refits",
        )
        rows += with_worst(compare_jack(ids, jack(full, rest), (r.ee_jack, r.ic_inf_jack, r.ic_sup_jack)), seen)
    sys.path[:0] = ["docs/checks/municipal-history", "docs/checks/cluster-intervals", "docs/checks/urban-shape"]
    import associate as a  # noqa: PLC0415 - checks' own modules, found only after the line above
    import common as c  # noqa: PLC0415
    import shape_lib as sl  # noqa: PLC0415

    t = pd.read_csv("docs/checks/municipal-history/associations.csv")
    for v in c.VERSIONS if jb.has_history() else ():
        f, _sd = a.add_history(frame, c.with_history(c.counts(v)))
        plain = [s for s in part2.model_specs()[:10] if s[0] + "+h" in dict(a.SPECS)]
        sds = every_sds(scratch, f, [*a.SPECS, *plain], "bam", f"MH-{v}-")
        for r in t[t["version"] == v].itertuples():
            terms = dict(a.SPECS)[r.modelo]
            full, rest, seen = left_out(f, [r.termino, *(x for x in terms if x != r.termino)], sds, r.modelo)
            ids = (
                f"JACK-MH-{v}-{r.modelo}",
                "docs/checks/municipal-history/README.md",
                "docs/checks/municipal-history/associate.py;src/glmm.R",
                "mgcv gam REML, then bam fREML in 18 refits",
            )
            rows += with_worst(compare_jack(ids, jack(full, rest), (r.se, r.lo, r.hi)), seen)
            if v != "any" and r.modelo.endswith("+h"):
                full, rest, seen = left_out(f, jb.first(r.modelo[:-2], r.termino), sds, r.modelo[:-2])
                shown = ((r.without_hi - r.without_lo) / 2 / stats.t.ppf(0.975, 17), r.without_lo, r.without_hi)
                rows += with_worst(compare_jack((ids[0] + "-without", *ids[1:]), jack(full, rest), shown), seen)
    shape, tests, _ = sl.new_tests(sl.load_inputs())
    shown = pd.read_csv("docs/checks/urban-shape/results.csv").set_index("test")
    pql = []
    for u in tests:
        sub, terms = sl.test_frame(shape, u)
        sds = every_sds(scratch, sub, [(u.name, terms)], "gam", "US-")
        full, rest, seen = left_out(sub, terms, sds, u.name)
        got = jack(full * u.scale, rest * u.scale)
        r = shown.loc[u.name]
        ids = (
            f"JACK-US-{u.name}",
            "docs/checks/urban-shape/README.md",
            "docs/checks/urban-shape/run.py;src/glmm.R",
            "mgcv gam REML, 17 or 18 refits",
        )
        rows += with_worst(compare_jack(ids, got, (r["se"], r["low"], r["high"])), seen)
        x, start, y, n = blocks(sub, terms)
        q = sl.pql(y, n, np.column_stack([x[:, -1], x[:, :-1]]), np.sort(sub["departamento"].to_numpy(), kind="stable"))
        b, e = evidence((x, start, y, n), np.array([q.sd_muni, q.sd_dep]))
        ids = (
            f"US-pql-{u.name}",
            "docs/checks/urban-shape/README.md",
            "docs/checks/urban-shape/shape_lib.py",
            "own PQL with REML variances (simulations only)",
        )
        note = f"on the real data, beside the Laplace fit: {q.beta[1] * u.scale:.4f} against {b[0] * u.scale:.4f}"
        pql += with_worst(row(*ids, FAST, True, note), [e])
    save(scratch, "jackknife", rows)
    save(scratch, "pql", pql)


def rate_fit(args: tuple[jb.Job, Path]) -> tuple[list[float], dict]:
    """Repeat one published Poisson or negative binomial call, then search; keep coefficients and evidence in a file."""
    job, folder = args
    path = folder / f"{job.id}.json"
    if path.exists():
        kept = json.loads(path.read_text(encoding="utf-8"))
        return kept["beta"], kept["evidence"]
    r = mixed.repeat(job)
    m, names = mixed.model(job)
    at = [max(r[f"sd:{k}"], 1e-3) for k in names] + ([r["theta"]] if job.family == "nb" else [])
    old, top = m.at(np.log(np.array(at)))["crit"], m.best(np.log(np.array(at)), thorough=False)
    found = np.exp(top["log_sd"]).tolist()
    kinds = (*names, "theta (dispersion)") if job.family == "nb" else tuple(names)
    beta = top["beta"][1 : 1 + len(job.terms)].tolist()
    seen = {
        "names": kinds,
        "old": old,
        "best": max(old, top["crit"]),
        "sds": [float(v) for v in at],
        "sds_best": found,
    }
    path.with_suffix(".part").write_text(json.dumps({"beta": beta, "evidence": seen}) + "\n", encoding="utf-8")
    path.with_suffix(".part").rename(path)
    sys.stdout.write(f"{job.id} gap {top['crit'] - old:.4f}\n")
    sys.stdout.flush()
    return beta, seen


def rates(scratch: Path, processes: int, family: str) -> None:
    """Leave-one-department-out intervals of people-target for one family."""
    data, geo, config = jb.tables()
    f = part2.model_frame(data, geo, config)
    at = data.set_index("muni_2002")
    f["y"], f["n"] = (f["muni_2002"].map(at[c]) for c in ("emigrantes_2008_2018", "a1__poblacion_total"))
    deps = sorted(f["departamento"].unique())
    script = "docs/checks/people-target/addendum.R;docs/checks/people-target/addendum.py"
    doc = "docs/checks/people-target/README.md"
    (scratch / "rates").mkdir(exist_ok=True)
    jobs = {
        (m, g): (
            jb.Job(f"{family}-{m}-{g}", doc, script, f if g == 0 else f[f["departamento"] != g], terms, family=family),
            scratch / "rates",
        )
        for m, terms in jb.theme_specs().items()
        for g in [0, *deps]
    }
    with ProcessPoolExecutor(processes) as pool:
        got = dict(zip(jobs, pool.map(rate_fit, jobs.values()), strict=True))
    name = "addendum_jackknife" if family == "poisson" else "addendum_nb"
    rows = []
    for r in pd.read_csv(f"docs/checks/people-target/{name}.csv").itertuples():
        i = jb.theme_specs()[r.modelo].index(r.termino)
        b = [got[(r.modelo, g)][0][i] for g in [0, *deps]]
        ids = (f"JACK-PT-{family}-{r.termino}", doc, script, f"mgcv gam REML, {family}, 18 refits")
        x = compare_jack(ids, jack(b[0], np.array(b[1:])), (r.ee, r.ic_inf, r.ic_sup))
        x["second_method"] = "laplace.py: same Laplace REML, Nelder-Mead from 3 starts"
        rows += with_worst(x, [got[(r.modelo, g)][1] for g in [0, *deps]])
    save(scratch, family, [r for r in rows if not r["component"].startswith("theta")])


def coverage_study() -> ModuleType:
    """Load interval-coverage/run.py by path: another check has a file of the same name."""
    spec = importlib.util.spec_from_file_location("coverage_study", "docs/checks/interval-coverage/run.py")
    if spec is None or spec.loader is None:
        raise ImportError("interval-coverage/run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def simulated_arm(args: tuple[tuple, int]) -> list[dict]:
    """Refit part of one arm of interval-coverage as published, and from five starts; return the evidence."""
    ic = coverage_study()
    (name, s, b, centred), count = args
    d = ic.design(name)
    rng = np.random.default_rng(np.random.SeedSequence([ic.SEED, list(ic.MODELS).index(name), s, b, int(centred), 0]))
    out = []
    for _ in range(count):
        y, _m = ic.simulate(d, ic.MODELS[name][1][b], ic.SDS[s], rng, centred)
        z = (d["x"], d["start"], y, d["n"])
        for slope in (False, True) if name == "Urban" else (False,):
            begin = np.r_[ic.BEGIN, np.log(0.2)] if slope else ic.BEGIN
            t = fitter.fit(d["x"], d["x"][:, 0].copy(), d["start"], y, d["n"], begin)[2]
            _, top, crit, _ = best(*z, slope)
            old = criterion(*z, t)
            out.append(
                {
                    "names": ("muni", "dep", "slope")[: len(t)],
                    "old": old,
                    "best": max(crit, old),
                    "sds": np.exp(t).tolist(),
                    "sds_best": np.exp(top).tolist(),
                }
            )
    return out


def simulated(scratch: Path, processes: int) -> None:
    """Refit the first simulated sets of each arm of interval-coverage from more starts."""
    ic = coverage_study()
    with ProcessPoolExecutor(processes) as pool:
        got = [g for x in pool.map(simulated_arm, [(a, SIMULATED) for a in ic.arms()]) for g in x]
    over = sum(g["best"] - g["old"] > LIMIT for g in got)
    base = row(
        "IC-simulated",
        "docs/checks/interval-coverage/README.md",
        "docs/checks/interval-coverage/run.py;docs/checks/interval-coverage/fitter.py",
        "own Newton fitter, one start",
        FAST,
        True,
        f"the first {SIMULATED} sets of each arm, drawn again with the published seeds: {over / len(got):.2%}",
    )
    save(scratch, "simulated", with_worst(base, got))


def bias(scratch: Path, _: int) -> None:
    """Repeat the refits behind bias-analysis' corrected draws and errors, each beside its best of five starts."""
    folder = "docs/checks/bias-analysis"
    spec = importlib.util.spec_from_file_location("bias_study", f"{folder}/bias.py")
    if spec is None or spec.loader is None:
        raise ImportError("bias-analysis/bias.py")
    study = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(study)
    seen: list[dict] = []
    fit_as_published = study.fitter.fit

    def watched(
        x: np.ndarray, _z: np.ndarray, start: np.ndarray, y: np.ndarray, n: np.ndarray, t0: np.ndarray
    ) -> tuple:
        got = fit_as_published(x, _z, start, y, n, t0)
        z = (x, start, y, n)
        study.fitter.fit = fit_as_published  # the audit's own search uses the same module
        seen.append(evidence(z, np.exp(got[2]))[1])
        study.fitter.fit = watched
        return got  # type: ignore[no-any-return]

    study.fitter.fit = watched
    try:
        rng = np.random.default_rng(study.SEED + 2)
        for name, size in study.SETS.items():
            g, avg, w = study.gradients(rng, name, size)
            for i in range(0, size, size // 20):  # 20 of the 1,000 draws of each set, all their refits
                y, n, _, _ = study.corrected(g[i], avg[i], w[i])
                for t in study.OWN:
                    study.leave_out(t, y, n, study.quick(t, y, n)[0])
            rng.standard_normal(size), rng.standard_t(17, size)  # the study draws its noise here: keep the sequence
    finally:
        study.fitter.fit = fit_as_published
    base = row(
        "BIAS-refits",
        f"{folder}/README.md",
        f"{folder}/bias.py;{folder}/fitter.py",
        "own Newton fitter, one start",
        FAST,
        True,
        "20 of the 1,000 draws of each of the 4 prior sets, 4 findings, with all departments and without each",
    )
    save(scratch, "bias", with_worst(base, seen))


def bam_gap(args: tuple[pd.DataFrame, list, tuple, str, Path]) -> str:
    """Run the study's bam on one subset unless its file exists; keep each model's evidence."""
    frame, specs, drop, tmp, path = args
    if path.exists():
        return "kept"
    os.environ["TMPDIR"] = tmp
    f = frame[~frame["departamento"].isin(drop)]
    sds = study_sds(f, specs, "bam")
    got = {name: evidence(blocks(f, terms), sds[name])[1] for name, terms in specs}
    path.with_suffix(".part").write_text(json.dumps(got) + "\n", encoding="utf-8")
    path.with_suffix(".part").rename(path)
    worst = max(got, key=lambda k: got[k]["best"] - got[k]["old"])
    return f"{path.stem} worst gap {got[worst]['best'] - got[worst]['old']:.4f} ({worst})"


def bam(scratch: Path, processes: int, only: str = "") -> None:
    """Repeat the published bam refits: 20 of the main run and 4 of each other first, then the rest, main run first."""
    folder, tmp = scratch / "bam", str(scratch / "tmp")
    folder.mkdir(exist_ok=True)
    first, later = [], []
    for run, (frame, _table) in theme_frames().items():
        drops = part2.subsets(sorted(frame["departamento"].unique().tolist()), part2.N_SUB, part2.DROP, part2.SEED)
        for i, d in enumerate(drops):
            job = (frame, part2.model_specs(), d, tmp, folder / f"{run}-{i:03d}.json")
            (first if i % (10 if run == "base" else 50) == 0 else later).append(job)
    with ProcessPoolExecutor(processes) as pool:
        for line in pool.map(bam_gap, [j for j in first + later if only in j[-1].stem]):
            if line != "kept":
                sys.stdout.write(line + "\n")
                sys.stdout.flush()


def spatial_fit(args: tuple[jb.Job, Path]) -> str:
    """Repeat one published refit with a map term unless its file exists, then search from five or more starts."""
    job, path = args
    if not path.exists():
        out = mixed.audit(job, mixed.repeat(job))
        path.with_suffix(".part").write_text(json.dumps(out) + "\n", encoding="utf-8")
        path.with_suffix(".part").rename(path)
    r = json.loads(path.read_text(encoding="utf-8"))
    return f"{path.stem} gap {r['gap']:.4f}, repeat differs from the kept refit by {r['gap_to_printed']:.2g}"


def spatial(scratch: Path, processes: int) -> None:
    """Judge the 200 subset refits with a map term: those replication-2 traced to an early stop, then every fiftieth."""
    data, geo, config = jb.tables()
    frame = part2.model_frame(data, geo, config)
    folder, kept = scratch / "spatial", Path.home() / "gtm-work" / "espacial_estabilidad"
    folder.mkdir(exist_ok=True)
    drops = part2.subsets(sorted(frame["departamento"].unique().tolist()), part2.N_SUB, part2.DROP, part2.SEED)
    t = pd.read_csv("docs/checks/replication-2/trace_mgcv.csv")
    model = {"previa": "Earlier", "Services": "Services", "maya": "Identity"}
    picks = [(r.graph, model[r.term], int(r.subset)) for r in t[t["mgcv_worse_by"] > LIMIT].itertuples()]
    picks += [(g, m, k) for k in range(0, part2.N_SUB, 50) for g in jb.GRAPHS for m in jb.theme_specs()]
    jobs = []
    for g, m, k in dict.fromkeys(picks):
        f = frame[~frame["departamento"].isin(drops[k])]
        own = jb.own(jb.published(kept / g / m / f"{k:03d}.csv"), m)
        script = "src/spatial_refits.py;src/spatial.R"
        name = f"{g}-{m}-{k:03d}"
        terms = jb.theme_specs()[m]
        job = jb.Job(name, "docs/results-part2.md", script, f, terms, "spatial", graph=jb.GRAPHS[g], published=own)
        jobs.append((job, folder / f"{name}.json"))
    with ProcessPoolExecutor(processes) as pool:
        for line in pool.map(spatial_fit, jobs):
            sys.stdout.write(line + "\n")
            sys.stdout.flush()


def spatial_rows(scratch: Path, _: int) -> None:
    """Write the family row of the refits with a map term."""
    got = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((scratch / "spatial").glob("*.json"))]
    refits = [
        {
            "names": r["names"],
            "old": -r["reml"],
            "best": -r["reml"] + max(r["gap"], 0),
            "sds": r["sd_published"],
            "sds_best": r["sd_best"],
        }
        for r in got
    ]
    over = [r for r in got if r["gap"] > LIMIT]
    base = row(
        "SPATIAL-sign-shares",
        "docs/results-part2.md",
        "src/spatial_refits.py;src/spatial.R",
        "mgcv gam REML with a map term, 200 subsets of departments, 2 graphs",
        "laplace.py: same Laplace REML, Nelder-Mead from several starts and a grid",
        True,
        f"over it: {', '.join(r['id'] for r in over) or 'none'}. docs/checks/replication-2 redid all 200 subsets",
    )
    rows = with_worst(base, refits, f"{len(got)} of 4,000 refits repeated. ")
    if over:
        page = "; page corrected 2026-12-26: docs/results-part2.md, spatial section (97.5%, not 96%)"
        rows = [r | {"verdict": "corrected", "note": r["note"] + page} for r in rows]
    save(scratch, "spatial", rows)


def linear(scratch: Path, _: int) -> None:
    """Second path of people-target: linear mixed models by statsmodels, beside an exact REML profile."""
    data, geo, config = jb.tables()
    f = part2.model_frame(data, geo, config)
    at = data.set_index("muni_2002")
    count, people = (f["muni_2002"].map(at[c]).to_numpy(float) for c in ("emigrantes_2008_2018", "a1__poblacion_total"))
    f["z"], rows = np.log((count + 0.5) / people), []
    group = (f["departamento"].to_numpy()[:, None] == np.unique(f["departamento"])[None, :]).astype(float)
    for name, terms in jb.theme_specs().items():
        fit = smf.mixedlm("z ~ " + " + ".join(terms), f, groups=f["departamento"]).fit(reml=True)
        x, z = np.column_stack([np.ones(len(f)), f[terms].to_numpy(float)]), f["z"].to_numpy()

        def reml(ratio: float, x: np.ndarray = x, z: np.ndarray = z) -> tuple[float, float]:
            v = np.eye(len(z)) + ratio**2 * group @ group.T
            low = np.linalg.cholesky(v)
            a, b = np.linalg.solve(low, x), np.linalg.solve(low, z)
            rss, dof = float(np.linalg.lstsq(a, b, rcond=None)[1][0]), len(z) - x.shape[1]
            crit = -0.5 * (dof * np.log(rss / dof) + 2 * np.log(np.diag(low)).sum() + np.linalg.slogdet(a.T @ a)[1])
            return crit, float(np.sqrt(rss / dof))

        sd = np.sqrt([fit.scale, float(fit.cov_re.iloc[0, 0])])
        grid = np.exp(np.linspace(-7, 3, 2001))
        top = max((reml(r)[0], r) for r in grid)[1]
        old, new = reml(sd[1] / sd[0])[0], reml(top)
        seen = {
            "names": ("muni", "dep"),
            "old": old,
            "best": max(old, new[0]),
            "sds": sd.tolist(),
            "sds_best": [new[1], top * new[1]],
        }
        ids = (
            f"PT-linear-{name}",
            "docs/checks/people-target/README.md",
            "docs/checks/people-target/people_target.py",
            "statsmodels MixedLM REML",
        )
        rows += with_worst(row(*ids, "own REML profile, 2,001 ratios of the two SDs", True, "second path"), [seen])
    save(scratch, "linear", rows)


if __name__ == "__main__":
    step, folder, workers = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 1  # noqa: PLR2004
    if step in {"poisson", "nb"}:
        rates(folder, workers, step)
    elif step == "bam":
        bam(folder, workers, "".join(sys.argv[4:]))  # an optional run name, such as base
    else:
        {
            "subsets": subsets,
            "jackknife": jackknife,
            "simulated": simulated,
            "bias": bias,
            "linear": linear,
            "spatial": spatial,
            "spatial_rows": spatial_rows,
        }[step](folder, workers)
