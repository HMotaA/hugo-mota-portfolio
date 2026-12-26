"""Check B of RULE.md: families of refits (subsets, leave-one-department-out, simulations), each from several starts.

Usage, from the project root: .venv/bin/python docs/checks/fit-audit/families.py <step> <scratch> [processes]
Steps: subsets, jackknife, people, nb, simulated, bam. Each writes its rows to <scratch>/rows/<step>.csv.
Binomial refits use the compiled fitter of interval-coverage/fitter.py (same criterion as laplace.py), each started
from five places that include SDs near 0; the best is kept. Poisson and negative binomial refits use laplace.py.
"""

import importlib.util
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import ModuleType

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd
from scipy import stats

sys.path[:0] = [".", "docs/checks/interval-coverage", "docs/checks/fit-audit"]
import fitter
import jobs as jb
import laplace as lp

from src import part2

COLUMNS = ["fit_id", "doc", "script", "tool", "criterion_published", "criterion_best", "component", "sd_published",
           "sd_checked", "second_method", "verdict", "note"]
STARTS = np.log(np.array([[0.8, 0.6], [0.8, 0.02], [0.3, 1.5], [1.5, 0.1], [0.05, 0.05]]))  # municipality, department
LIMIT = 0.1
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


def best(x: np.ndarray, start: np.ndarray, y: np.ndarray, n: np.ndarray,
         slope: bool = False) -> tuple[np.ndarray, np.ndarray, float, int]:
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
    return dict.fromkeys(COLUMNS, "") | {"fit_id": fit_id, "doc": doc, "script": script, "tool": tool,
                                         "second_method": method, "verdict": "ok" if ok else "wrong", "note": note}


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


def subsets(scratch: Path, processes: int) -> None:
    """Sign shares over the 200 subsets of three departments, recomputed from the best fits."""
    rows, specs = [], part2.model_specs()
    for run, (frame, table) in theme_frames().items():
        drops = part2.subsets(sorted(frame["departamento"].unique().tolist()), part2.N_SUB, part2.DROP, part2.SEED)
        with ProcessPoolExecutor(processes) as pool:
            got = pd.DataFrame(list(pool.map(subset_estimates, [(frame, specs, d) for d in drops], chunksize=5)))
        for r in table.itertuples():
            share = float((np.sign(got[(r.modelo, r.termino)]) == np.sign(r.estimado)).mean())
            sd = got[(r.modelo, "_sd_dep")]
            same = abs(share - r.signo_estable) < 1e-9  # noqa: PLR2004 - shares are counts of 200
            side = (share >= part2.MIN_SIGN) == (r.signo_estable >= part2.MIN_SIGN)
            rows.append(row(f"SUBSETS-{run}-{r.modelo}-{r.termino}", "docs/results-part2.md", "src/part2.py",
                            "mgcv bam fREML, 200 subsets of departments", FAST, same,
                            f"sign kept in {200 * r.signo_estable:.0f} of 200 as published, {200 * share:.0f} at the best "
                            f"fits; 80% rule {'same' if side else 'CHANGES'}; department SD at the best fits {sd.min():.2f} "
                            f"to {sd.max():.2f}"))
    save(scratch, "subsets", rows)


def jack(full: float, rest: np.ndarray) -> tuple[float, float, float, float]:
    """Return the leave-one-department-out standard error, interval (t) and p-value."""
    k = len(rest)
    se = float(np.sqrt((k - 1) / k * ((rest - full) ** 2).sum()))
    half = float(stats.t.ppf(0.975, k - 1)) * se
    return se, full - half, full + half, float(2 * stats.t.sf(abs(full / se), k - 1))


def left_out(frame: pd.DataFrame, terms: list[str], slope: int = 0) -> tuple[float, np.ndarray]:
    """Return one coefficient at the best fit on all departments and without each."""
    full = best(*blocks(frame, terms))[0][slope]
    deps = sorted(frame["departamento"].unique())
    return full, np.array([best(*blocks(frame[frame["departamento"] != g], terms))[0][slope] for g in deps])


def compare_jack(ids: tuple[str, str, str, str], got: tuple, shown: tuple, digits: float) -> dict:
    """Compare a recomputed interval with the printed one; return the family row."""
    fit_id, doc, script, tool = ids
    gap = max(abs(a - b) for a, b in zip(got[:3], shown, strict=True))
    crosses = (got[1] * got[2] > 0) != (shown[1] * shown[2] > 0)
    return row(fit_id, doc, script, tool, FAST, gap <= digits,
               f"se {shown[0]:.4f}, interval {shown[1]:.4f} to {shown[2]:.4f} as published; at the best fits "
               f"{got[0]:.4f}, {got[1]:.4f} to {got[2]:.4f}; side of 0 {'CHANGES' if crosses else 'same'}")


def jackknife(scratch: Path, _: int) -> None:
    """Leave-one-department-out intervals of cluster-intervals, municipal-history and urban-shape."""
    data, geo, config = jb.tables()
    frame, rows = part2.model_frame(data, geo, config), []
    specs = jb.theme_specs()
    for r in pd.read_csv("docs/checks/cluster-intervals/part2_departments.csv").itertuples():
        full, rest = left_out(frame, jb.first(r.modelo, r.termino))
        ids = (f"JACK-CI-{r.termino}", "docs/results-part2.md", "docs/checks/cluster-intervals/part2_departments.py",
               "mgcv gam REML, 18 refits")
        rows.append(compare_jack(ids, jack(full, rest), (r.ee_jack, r.ic_inf_jack, r.ic_sup_jack), 1e-3))
    sys.path[:0] = ["docs/checks/municipal-history", "docs/checks/cluster-intervals", "docs/checks/urban-shape"]
    import associate as a  # noqa: PLC0415 - checks' own modules, found only after the line above
    import common as c  # noqa: PLC0415
    import shape_lib as sl  # noqa: PLC0415

    t = pd.read_csv("docs/checks/municipal-history/associations.csv")
    for v in c.VERSIONS:
        f, _sd = a.add_history(frame, c.with_history(c.counts(v)))
        for r in t[t["version"] == v].itertuples():
            terms = dict(a.SPECS)[r.modelo]
            full, rest = left_out(f, [r.termino, *(x for x in terms if x != r.termino)])
            ids = (f"JACK-MH-{v}-{r.modelo}", "docs/checks/municipal-history/README.md",
                   "docs/checks/municipal-history/associate.py", "mgcv bam fREML, 18 refits")
            rows.append(compare_jack(ids, jack(full, rest), (r.se, r.lo, r.hi), 5e-3))
            if v != "any" and r.modelo.endswith("+h"):
                full, rest = left_out(f, jb.first(r.modelo[:-2], r.termino))
                got = jack(full, rest)
                shown = ((r.without_hi - r.without_lo) / 2 / stats.t.ppf(0.975, 17), r.without_lo, r.without_hi)
                rows.append(compare_jack((ids[0] + "-without", *ids[1:]), got, shown, 5e-3))
    shape, tests, _ = sl.new_tests(sl.load_inputs())
    shown = pd.read_csv("docs/checks/urban-shape/results.csv").set_index("test")
    for u in tests:
        sub, terms = sl.test_frame(shape, u)
        full, rest = left_out(sub, terms)
        got = jack(full * u.scale, rest * u.scale)
        r = shown.loc[u.name]
        ids = (f"JACK-US-{u.name}", "docs/checks/urban-shape/README.md", "docs/checks/urban-shape/run.py",
               "mgcv gam REML, 17 or 18 refits")
        rows.append(compare_jack(ids, got, (r["se"], r["low"], r["high"]), 1e-3))
    assert len(specs) == 10  # noqa: S101, PLR2004 - the ten theme models
    save(scratch, "jackknife", rows)


def rate_fit(args: tuple[pd.DataFrame, list[str], str]) -> np.ndarray:
    """Return the best Poisson or negative binomial fit's coefficients for the terms."""
    d, terms, family = args
    dep, muni = d["departamento"].to_numpy(), d["muni_2002"].to_numpy()
    cov = [lp.groups(dep)] + ([lp.groups(muni)] if family == "poisson" else [])
    x = np.column_stack([np.ones(len(d)), d[terms].to_numpy(float)])
    m = lp.Model(d["y"].to_numpy(float), d["n"].to_numpy(float), x, cov, family)
    out: np.ndarray = m.best(None, thorough=False)["beta"][1 : 1 + len(terms)]
    return out


def rates(scratch: Path, processes: int, family: str) -> None:
    """Leave-one-department-out intervals of people-target for one family."""
    data, geo, config = jb.tables()
    f = part2.model_frame(data, geo, config)
    at = data.set_index("muni_2002")
    f["y"], f["n"] = (f["muni_2002"].map(at[c]) for c in ("emigrantes_2008_2018", "a1__poblacion_total"))
    deps = sorted(f["departamento"].unique())
    jobs = {(m, g): (f if g == 0 else f[f["departamento"] != g], terms, family)
            for m, terms in jb.theme_specs().items() for g in [0, *deps]}
    with ProcessPoolExecutor(processes) as pool:
        got = dict(zip(jobs, pool.map(rate_fit, jobs.values()), strict=True))
    name = "addendum_jackknife" if family == "poisson" else "addendum_nb"
    rows = []
    for r in pd.read_csv(f"docs/checks/people-target/{name}.csv").itertuples():
        i = jb.theme_specs()[r.modelo].index(r.termino)
        b = [got[(r.modelo, g)][i] for g in [0, *deps]]
        ids = (f"JACK-PT-{family}-{r.termino}", "docs/checks/people-target/README.md",
               "docs/checks/people-target/addendum.py", f"mgcv gam REML, {family}, 18 refits")
        x = compare_jack(ids, jack(b[0], np.array(b[1:])), (r.ee, r.ic_inf, r.ic_sup), 1e-3)
        rows.append(x | {"second_method": "laplace.py: same Laplace REML, best of 2 starts"})
    save(scratch, family, rows)


def coverage_study() -> ModuleType:
    """Load interval-coverage/run.py by path: another check has a file of the same name."""
    spec = importlib.util.spec_from_file_location("coverage_study", "docs/checks/interval-coverage/run.py")
    if spec is None or spec.loader is None:
        raise ImportError("interval-coverage/run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def simulated_arm(args: tuple[tuple, int]) -> list[float]:
    """Refit part of one arm of interval-coverage as published, and from five starts; return the gaps."""
    ic = coverage_study()
    (name, s, b, centred), count = args
    d = ic.design(name)
    rng = np.random.default_rng(np.random.SeedSequence([ic.SEED, list(ic.MODELS).index(name), s, b, int(centred), 0]))
    gaps = []
    for _ in range(count):
        y, _m = ic.simulate(d, ic.MODELS[name][1][b], ic.SDS[s], rng, centred)
        for slope in (False, True) if name == "Urban" else (False,):
            begin = np.r_[ic.BEGIN, np.log(0.2)] if slope else ic.BEGIN
            t = fitter.fit(d["x"], d["x"][:, 0].copy(), d["start"], y, d["n"], begin)[2]
            gaps.append(best(d["x"], d["start"], y, d["n"], slope)[2] - criterion(d["x"], d["start"], y, d["n"], t))
    return gaps


def simulated(scratch: Path, processes: int) -> None:
    """Refit the first 250 simulated sets of each arm of interval-coverage from more starts."""
    ic = coverage_study()
    with ProcessPoolExecutor(processes) as pool:
        gaps = np.array([g for x in pool.map(simulated_arm, [(a, 250) for a in ic.arms()]) for g in x])
    over = int((gaps > LIMIT).sum())
    save(scratch, "simulated", [row(
        "IC-simulated", "docs/checks/interval-coverage/README.md", "docs/checks/interval-coverage/run.py",
        "own Newton fitter, one start", FAST, over == 0,
        f"{len(gaps)} fits to simulated sets (the first 250 of each arm, drawn again with the published seeds): {over} "
        f"stopped more than {LIMIT} short, largest gap {gaps.max():.4f}")])


def bam_gap(args: tuple[pd.DataFrame, list, tuple, str]) -> list[tuple[str, float, float, float]]:
    """Run the study's bam on one subset; return each model's criterion gap, its department SD and the best one."""
    frame, specs, drop, tmp = args
    os.environ["TMPDIR"] = tmp
    f = frame[~frame["departamento"].isin(drop)]
    t = part2.fit(f, specs, Path("src/glmm.R"), "bam").drop_duplicates("modelo").set_index("modelo")
    out = []
    for name, terms in specs:
        z = blocks(f, terms)
        _, theta, top, _ = best(*z)
        sd = t.loc[name, ["sd_muni", "sd_dep"]].to_numpy(float)
        out.append((name, top - criterion(*z, np.log(np.maximum(sd, 1e-3))), float(sd[1]), float(np.exp(theta[1]))))
    return out


def bam(scratch: Path, processes: int) -> None:
    """Repeat the published bam refits themselves on the first 40 subsets and measure how far each stopped."""
    frame = theme_frames()["base"][0]
    drops = part2.subsets(sorted(frame["departamento"].unique().tolist()), part2.N_SUB, part2.DROP, part2.SEED)
    pick = drops[:: len(drops) // 40]
    tmp = str(scratch / "tmp")
    with ProcessPoolExecutor(processes) as pool:
        got = [g for x in pool.map(bam_gap, [(frame, part2.model_specs(), d, tmp) for d in pick]) for g in x]
    t = pd.DataFrame(got, columns=["model", "gap", "sd_bam", "sd_best"])
    t.to_csv(scratch / "bam_gaps.csv", index=False)
    over = int((t["gap"] > LIMIT).sum())
    save(scratch, "bam", [row(
        "SUBSETS-bam-criterion", "docs/results-part2.md", "src/glmm.R (bam)", "mgcv bam fREML", FAST, over == 0,
        f"{len(t)} bam refits repeated ({len(pick)} of the 200 subsets, 12 models): {over} are more than {LIMIT} short; "
        f"largest gap {t['gap'].max():.4f}; largest difference in the department SD "
        f"{(t['sd_bam'] - t['sd_best']).abs().max():.4f}")])


if __name__ == "__main__":
    step, folder, workers = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 1  # noqa: PLR2004
    if step in {"poisson", "nb"}:
        rates(folder, workers, step)
    else:
        {"subsets": subsets, "jackknife": jackknife, "simulated": simulated, "bam": bam}[step](folder, workers)
