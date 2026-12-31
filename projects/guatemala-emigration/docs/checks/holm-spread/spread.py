"""How often some condition is reported by chance, at each spread between departments, and what the data say of it.

Rule: RULE.md. Usage, from the project root, one thread per process:
  OPENBLAS_NUM_THREADS=1 .venv/bin/python docs/checks/holm-spread/spread.py STEP WORK
STEP is check (the fits on the real data, and the planted faults), simulate (question A, resumable parts in WORK), real
(question B), tables (the CSV files beside this script, from the parts) or frame (the input of second_fit.R).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import csv  # noqa: E402
import time  # noqa: E402
from datetime import datetime  # noqa: E402
from multiprocessing import Pool  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plain_errors  # noqa: E402 - a missing file or argument is told in one line
from scipy import stats  # noqa: E402

sys.path.insert(0, str(HERE))
from multilevel import Model, Vector  # noqa: E402
from study import (  # noqa: E402
    CONDITIONS,
    EARLIER,
    ROOT,
    SD_MUNICIPALITY,
    T_DF,
    VARYING,
    Simulator,
    Tests,
    holm_any,
    load,
    neighbour_root,
    one_hot,
)

SPREADS = (0.0, 0.05, 0.10, 0.17, 0.25, 0.35)
SETTINGS = ("plain", "hard")
COLUMNS = {"published": "p", "recommended": "p_rec"}
TARGET, CHUNK, ENOUGH = 3000, 50, 2401
PROCESSES = 5
LAST_START = "16:20"
REAL_GRID = tuple(round(0.05 * i, 2) for i in range(13))
REAL_SIMS, REAL_CHUNK = 500, 50
CLOSE, APART = 0.01, 2.5
WORD = {True: "agrees", False: "contradicted"}
KEPT: dict = {}


def write(name: str, rows: list[dict]) -> None:
    """Write one small table beside this script."""
    with (HERE / name).open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def wilson(hits: int, size: int) -> tuple[float, float]:
    """Return the 95% Wilson interval of a share, in percent."""
    got = stats.binomtest(int(hits), int(size)).proportion_ci(method="wilson")
    return round(100 * got.low, 1), round(100 * got.high, 1)


def published() -> pd.DataFrame:
    """Return the study's figures for the 12 conditions, in the order of CONDITIONS."""
    a = pd.read_csv(ROOT / "reports/part2_models.csv").set_index(["modelo", "termino"]).loc[CONDITIONS]
    b = pd.read_csv(ROOT / "docs/checks/cluster-intervals/part2_departments.csv").set_index(["modelo", "termino"])
    b = b.loc[CONDITIONS]
    out = pd.DataFrame({"est": a["estimado"], "se": a["ee"], "est_rec": b["pendiente_aleatoria"], "se_rec": b["ee_pa"]})
    own = [c == EARLIER for _, c in CONDITIONS]
    out.loc[own, "est_rec"], out.loc[own, "se_rec"] = b.loc[own, "estimado"], b.loc[own, "ee_jack"]
    return out


def furthest(got: dict[str, Vector]) -> float:
    """Return the largest distance between these fits of the real data and the study's figures."""
    known = published()
    return max(float(np.abs(got[k] - known[k].to_numpy()).max()) for k in known)


def check() -> None:
    """Check 1 and planted faults (a) and (b)."""
    frame = load()
    y = frame["y"].to_numpy(dtype=float)
    tests = Tests(frame)
    right = tests.run(y)
    rows = [{"program": "as used", "largest_difference": round(furthest(right), 4)}]
    rows.append({"program": "planted fault a: no REML term",
                 "largest_difference": round(furthest(Tests(frame, reml=False).run(y)), 4)})
    place = 1 + tests.terms["Earlier"].index(EARLIER)
    full = tests.plain["Earlier"].fit(y, tests.n, (0.55, 0.8))
    count = len(tests.without)
    wrong = {k: v.copy() for k, v in right.items()}
    wrong["se_rec"][[c for _, c in CONDITIONS].index(EARLIER)] = tests.jackknife(y, full, place, 1 / count)[0]
    rows.append({"program": "planted fault b: jackknife with 1/18", "largest_difference": round(furthest(wrong), 4)})
    for r in rows:
        r["within_0.01"] = "yes" if r["largest_difference"] <= CLOSE else "no"
        sys.stdout.write(f"{r}\n")
    write("real_data_check.csv", rows)


def prepare() -> None:
    """Build once per process what every dataset shares."""
    frame = load()
    tests = Tests(frame)
    urban = tests.plain["Urban"].fit(frame["y"].to_numpy(dtype=float), tests.n, (0.67, 0.82))
    root = neighbour_root(frame, pd.read_csv(ROOT / "data/derived/vecinos_knn5_dev.csv"))
    KEPT["tests"] = tests
    KEPT["plain"] = Simulator(frame, float(urban.beta[0]))
    KEPT["hard"] = Simulator(frame, float(urban.beta[0]), root)
    KEPT["frame"] = frame


def part(job: tuple[str, float, int, Path]) -> bool:
    """Draw and test one chunk of datasets, unless its file is there. Return whether it was too late to start it."""
    setting, spread, chunk, work = job
    path = work / f"{setting}_{round(1000 * spread)}_{chunk}.npz"
    if path.exists():
        return False
    if datetime.now().strftime("%H:%M") > LAST_START:
        return True
    key = [20261230, 30, SETTINGS.index(setting), round(1000 * spread), chunk]
    rng = np.random.default_rng(np.random.SeedSequence(key))
    got = [KEPT["tests"].run(KEPT[setting].draw(spread, rng)) for _ in range(CHUNK)]
    partial = path.with_name("writing_" + path.name)
    np.savez(partial, **{k: np.array([g[k] for g in got]) for k in got[0]})
    partial.rename(path)
    return False


def simulate(work: Path) -> None:
    """Question A: rounds over the 12 cells."""
    work.mkdir(parents=True, exist_ok=True)
    jobs = [(s, v, c, work) for c in range(TARGET // CHUNK) for s in SETTINGS for v in SPREADS]
    began, skipped = time.time(), 0
    with Pool(PROCESSES, prepare) as pool:
        for i, late in enumerate(pool.imap(part, jobs), 1):
            skipped += late
            if i % (len(SETTINGS) * len(SPREADS)) == 0:
                sys.stdout.write(f"{i * CHUNK} datasets, {time.time() - began:.0f} s\n")
                sys.stdout.flush()
    if skipped:
        sys.exit(f"{skipped} of {len(jobs)} parts skipped: no part starts after {LAST_START}")


def shared_spread(frame: pd.DataFrame) -> Model:
    """Return the model in which the slopes of the 11 conditions share one SD."""
    hot = one_hot(frame)
    fixed = [*VARYING, EARLIER, *("m_" + c for c in VARYING)]
    x = np.column_stack([np.ones(len(frame)), frame[fixed].to_numpy(dtype=float)])
    slopes = np.hstack([hot * frame[c].to_numpy(dtype=float)[:, None] for c in VARYING])
    return Model(x, [hot, slopes])


def real_part(job: tuple[float, int, bool]) -> list[float]:
    """Refit with the spread held, draw from that fit, and estimate the spread again."""
    spread, chunk, hard = job
    if "joint" not in KEPT:
        KEPT["joint"] = shared_spread(KEPT["frame"])
    model, frame = KEPT["joint"], KEPT["frame"]
    n = frame["n"].to_numpy(dtype=float)
    held = model.fit(frame["y"].to_numpy(dtype=float), n, (0.5, max(spread, 1e-4), 0.76), held=(1,))
    rng = np.random.default_rng(np.random.SeedSequence([20261230, 32 if hard else 31, round(1000 * spread), chunk]))
    root = KEPT["hard"].root * held.sd[2] / SD_MUNICIPALITY
    out = []
    for _ in range(REAL_CHUNK):
        g = np.zeros(model.a.shape[1])
        g[: model.p] = held.beta
        g[model.parts[0]] = rng.normal(0, held.sd[0], 18)
        slopes = 18 * len(VARYING)
        if hard:
            g[model.parts[1]] = spread * rng.standard_t(T_DF, slopes) / np.sqrt(T_DF / (T_DF - 2))
            eta = model.a @ g + root @ rng.normal(size=root.shape[1])
        else:
            g[model.parts[1]] = rng.normal(0, spread, slopes)
            eta = model.a @ g + rng.normal(0, held.sd[2], len(n))
        y = rng.binomial(n.astype(int), 1 / (1 + np.exp(-eta))).astype(float)
        f = model.fit(y, n, (0.5, 0.2, 0.76))
        out.append(float(f.sd[1]) if f.ok else np.nan)
    return out


def frame_for_r(work: Path) -> None:
    """Write the inputs of the shared-spread model for second_fit.R: v_ columns have department slopes, f_ do not."""
    frame = load()
    names = {c: "v_" + c for c in VARYING} | {c: "f_" + c for c in [EARLIER, *("m_" + v for v in VARYING)]}
    keep = ["muni_2002", "departamento", "y", "n", *names]
    frame[keep].rename(columns=names).to_csv(work / "frame.csv", index=False, float_format="%.17g")


def crossing(grid: Vector, values: Vector, level: float) -> float | None:
    """Return where a rising curve first passes a level, by linear interpolation; None if it never does."""
    over = np.flatnonzero(values >= level)
    if not len(over) or over[0] == 0:
        return float(grid[0]) if len(over) else None
    i = int(over[0])
    return float(np.interp(level, values[i - 1 : i + 1], grid[i - 1 : i + 1]))


def real(work: Path) -> None:
    """Question B: the shared SD on the real data, its interval by simulation and by the profile."""
    prepare()
    frame = KEPT["frame"]
    model = shared_spread(frame)
    y, n = frame["y"].to_numpy(dtype=float), frame["n"].to_numpy(dtype=float)
    best = model.fit(y, n, (0.5, 0.2, 0.76))
    fine = np.arange(1, 121) * 0.005
    fits = [model.fit(y, n, (0.5, s, 0.76), held=(1,)) for s in fine]
    drop = np.array([2 * (f.criterion - best.criterion) for f in fits])
    inside = fine[drop <= stats.chi2.ppf(0.95, 1)]
    zero = model.fit(y, n, (0.5, 1e-4, 0.76), held=(1,))
    estimate = float(best.sd[1])
    grid, table, ends = np.array(REAL_GRID), [], {}
    with Pool(PROCESSES, prepare) as pool:
        for hard in (False, True):
            jobs = [(s, c, hard) for s in REAL_GRID for c in range(REAL_SIMS // REAL_CHUNK)]
            sims = np.array(pool.map(real_part, jobs, chunksize=1)).reshape(len(REAL_GRID), REAL_SIMS)
            np.save(work / f"real_sims_{hard}.npy", sims)
            low_edge, middle, high_edge = np.nanpercentile(sims, (2.5, 50, 97.5), axis=1)
            table += [
                {"setting": SETTINGS[hard], "true_spread": g, "datasets": REAL_SIMS,
                 "failed_fits": int(np.isnan(s).sum()), "estimate_p2_5": round(a, 3), "estimate_median": round(m, 3),
                 "estimate_p97_5": round(b, 3),
                 "percent_at_least_the_real_estimate": round(100 * float(np.nanmean(s >= estimate)), 1)}
                for g, s, a, m, b in zip(REAL_GRID, sims, low_edge, middle, high_edge, strict=True)]
            low, high = crossing(grid, high_edge, estimate), crossing(grid, low_edge, estimate)
            ends[hard] = round(low or 0, 3), "open above 0.60" if high is None else round(high, 3)
    write("real_spread_grid.csv", table)
    profile = round(float(inside.min()), 3), round(float(inside.max()), 3)
    names = {"by simulation (main)": ends[False], "profile": profile,
             "by simulation, neighbours alike (added after)": ends[True]}
    write("real_spread.csv", [{"interval": k, "estimate": round(estimate, 3), "low": a, "high": b}
                              for k, (a, b) in names.items()])
    sys.stdout.write(f"sd {best.sd.round(3)} ok {best.ok}; 2 x criterion lost at no spread "
                     f"{2 * (zero.criterion - best.criterion):.1f}; profile fits not converged "
                     f"{sum(not f.ok for f in fits)}\n")


def gather(work: Path) -> dict[tuple[str, float], dict[str, Vector]]:
    """Return every cell's datasets, cut to the chunks that all cells have."""
    counts = [len(plain_errors.files(work, f"{s}_{round(1000 * v)}_*.npz")) for s in SETTINGS for v in SPREADS]
    out = {}
    for s in SETTINGS:
        for v in SPREADS:
            parts = [np.load(work / f"{s}_{round(1000 * v)}_{c}.npz") for c in range(min(counts))]
            out[s, v] = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    return out


def verdict(share: float, size: int, other: float, other_size: int) -> tuple[float, str]:
    """Return the difference in combined standard errors, and whether it is agreement under the rule."""
    error = np.sqrt(share * (1 - share) / size + other * (1 - other) / other_size)
    z = float((share - other) / error)
    return round(z, 2), WORD[abs(z) <= APART]


def tables(work: Path) -> None:
    """Write the rates, the comparisons, the single tests and the slope SDs."""
    cells = gather(work)
    size = len(next(iter(cells.values()))["p"])
    sys.stdout.write(f"{size} datasets per cell, {'enough' if size >= ENOUGH else 'NOT ENOUGH'}\n")
    rates, single, slopes = [], [], []
    real_sd = pd.read_csv(ROOT / "docs/checks/cluster-intervals/part2_departments.csv")["sd_pendiente"].median()
    for (s, v), d in cells.items():
        for column, key in COLUMNS.items():
            hits = int(holm_any(d[key]).sum())
            low, high = wilson(hits, size)
            rates.append({"setting": s, "spread": v, "intervals": column, "datasets": size,
                          "any_false_percent": round(100 * hits / size, 1), "low": low, "high": high,
                          "datasets_with_failed_fit": int((d["failed"] > 0).sum()),
                          "percent_without_them": round(100 * float(holm_any(d[key])[d["failed"] == 0].mean()), 1)})
            single += [{"setting": s, "spread": v, "intervals": column, "condition": c,
                        "rejected_alone_percent": round(100 * float((d[key][:, i] <= 0.05).mean()), 1)}  # noqa: PLR2004
                       for i, (_, c) in enumerate(CONDITIONS)]
        middle = np.nanmedian(d["sd_slope"], axis=1)
        slopes.append({"setting": s, "spread": v, "median_of_11_slope_sds_real": round(float(real_sd), 3),
                       "simulated_p2_5": round(float(np.percentile(middle, 2.5)), 3),
                       "simulated_median": round(float(np.median(middle)), 3),
                       "simulated_p97_5": round(float(np.percentile(middle, 97.5)), 3),
                       "percent_at_least_the_real": round(100 * float((middle >= real_sd).mean()), 1)})
    write("rates.csv", rates)
    write("single_tests.csv", single)
    write("slope_sds.csv", slopes)
    compare(cells, size)
    flat = [r["rejected_alone_percent"] for r in single
            if (r["setting"], r["spread"], r["intervals"]) == ("plain", 0, "published") and r["condition"] != EARLIER]
    sys.stdout.write(f"check 2: {np.mean(flat):.2f}% on average alone, plain, no spread\n")


def compare(cells: dict, size: int) -> None:
    """Compare with the published figures, with the outside ones, and with planted faults (c) and (d)."""
    old = pd.read_csv(HERE.parent / "interval-coverage/holm.csv")
    old = old[old["rule"] == "Holm"].set_index(["arm", "test"])
    arm = {"plain": "none real", "hard": "none real, hard"}
    rows = []

    def add(what: str, s: str, column: str, hits: Vector, known: tuple[float, int]) -> None:
        other, other_size = known
        share = float(hits.mean())
        z, word = verdict(share, size, other, other_size)
        rows.append({"what": what, "setting": s, "intervals": column, "here_percent": round(100 * share, 1),
                     "compared_with_percent": round(100 * other, 1), "standard_errors_apart": z, "verdict": word})

    for s in SETTINGS:
        for column, key in COLUMNS.items():
            known = old.loc[(arm[s], column)]
            study = float(known["any_false"]) / 100, int(known["sims"])
            add("the study's figure, spread 0.17", s, column, holm_any(cells[s, 0.17][key]), study)
            add("planted fault c: spread 0.10 labelled 0.17", s, column, holm_any(cells[s, 0.10][key]), study)
            add("planted fault d: no Holm", s, column, cells[s, 0.17][key].min(axis=1) <= 0.05, study)  # noqa: PLR2004
    for s, v, share in (("plain", 0.17, 0.24), ("hard", 0.17, 0.51), ("plain", 0.10, 0.10), ("plain", 0.0, 0.05)):
        add(f"outside recalculation, spread {v}", s, "published", holm_any(cells[s, v]["p"]), (share, 400))
    rows.sort(key=lambda r: r["what"], reverse=True)
    write("comparison.csv", rows)
    for r in rows:
        sys.stdout.write(f"{list(r.values())}\n")


if __name__ == "__main__":
    step, folder = sys.argv[1], Path(sys.argv[2])
    if step == "check":
        check()
    else:
        {"simulate": simulate, "real": real, "tables": tables, "frame": frame_for_r}[step](folder)
