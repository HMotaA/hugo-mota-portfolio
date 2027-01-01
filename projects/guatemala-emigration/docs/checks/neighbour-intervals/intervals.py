"""Does any of four intervals keep the 5% of false findings when neighbours are alike? Rule: RULE.md.

Usage, from the project root, one thread per process:
  OPENBLAS_NUM_THREADS=1 .venv/bin/python docs/checks/neighbour-intervals/intervals.py STEP WORK
STEP is check (the real data against known fits), reproduce (the datasets of ../holm-spread again), simulate (the judged
run; both save resumable parts in WORK), tables (the CSV files beside this script), frame (the input of second_fit.R) or
real (only if a method passed: the 12 conditions).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import csv  # noqa: E402
import time  # noqa: E402
from datetime import datetime  # noqa: E402
from multiprocessing import Pool  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plain_errors  # noqa: E402 - a missing file or argument is told in one line
from methods import CONDITIONS, EARLIER, METHODS, Candidates, Vector, distance_root, neighbour_root  # noqa: E402
from scipy import stats  # noqa: E402
from study import ROOT, Simulator, holm_any, load  # noqa: E402

SPREADS = (0.0, 0.05, 0.10, 0.17, 0.25, 0.35)
SETTINGS = ("plain", "hard", "other")
CELLS = [(s, v) for s in ("plain", "hard") for v in SPREADS] + [("other", 0.0), ("other", 0.17)]
REAL = {"Urban__urbana": -0.293, "dist_frontera_mx_km": -0.517, EARLIER: 0.717}
POWER_SPREAD = 0.17
CHUNK, TARGET, ENOUGH, REPRODUCED = 50, 2000, 1000, 3000
PROCESSES, LAST_START = 4, "20:00"
LEVEL = 0.05
FIRST_STEP = LEVEL / len(CONDITIONS)
FLOOR_MEAN, FLOOR_ONE = 94, 93
POWER_LOSS = 10
SAME, APART = 0.11, 3  # points with the same seeds; standard errors with fresh ones
CANDIDATES = METHODS[2:6]
PLANTED = ("planted_1_18", "published")
NAMES = [c for _, c in CONDITIONS]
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


def limit(share: float, size: int, side: int) -> float:
    """Return a share in percent, moved to one side by 1.96 Monte Carlo standard errors."""
    return 100 * (share + side * 1.96 * np.sqrt(share * (1 - share) / size))


def prepare() -> None:
    """Build once per process what every dataset shares."""
    frame, d = load(), ROOT / "data/derived"
    edges = pd.read_csv(d / "vecinos_knn5_dev.csv")
    KEPT["frame"], KEPT["fits"] = frame, Candidates(frame, edges)
    tests = KEPT["fits"].tests
    start = float(tests.plain["Urban"].fit(frame["y"].to_numpy(dtype=float), tests.n, (0.67, 0.82)).beta[0])
    far = distance_root(frame, pd.read_csv(d / "geo_2002.csv"))
    KEPT["start"] = start
    for name, root in zip(SETTINGS, (None, neighbour_root(frame, edges), far), strict=True):
        KEPT[name] = Simulator(frame, start, root)


def part(job: tuple[str, str, float, int, Path]) -> bool:
    """Draw and test one chunk of datasets, unless its file is there. Return whether it was too late to start it.

    kind: old (the seeds of ../holm-spread, its two columns only), null (all methods) or power (one real condition at a
    time, only that one tested; its seeds have 10 added to the setting).
    """
    kind, setting, spread, chunk, work = job
    path = work / f"{kind}_{setting}_{round(1000 * spread)}_{chunk}.npz"
    if path.exists():
        return False
    if datetime.now().strftime("%H:%M") > LAST_START:
        return True
    where = SETTINGS.index(setting)
    key = {"old": [30, where], "null": [50, where], "power": [50, 10 + where]}[kind]
    rng = np.random.default_rng(np.random.SeedSequence([20261230, *key, round(1000 * spread), chunk]))
    sim, fits, got = KEPT[setting], KEPT["fits"], []
    for _ in range(CHUNK):
        if kind != "power":
            got.append(fits.run(sim.draw(spread, rng), base=kind == "old"))
            continue
        merged: dict = {}
        for c, size in REAL.items():
            sim.intercept = KEPT["start"] + size * KEPT["frame"][c].to_numpy(dtype=float)
            one = fits.run(sim.draw(spread, rng), (c,))
            i = NAMES.index(c)
            for k, v in one.items():
                merged.setdefault(k, []).append(v[i] if k == "sd" else v[:, i])
        sim.intercept = KEPT["start"]
        got.append({k: np.stack(v, axis=0 if k == "sd" else 1) for k, v in merged.items()})
    partial = path.with_name("writing_" + path.name)
    np.savez(partial, **{k: np.array([g[k] for g in got]) for k in got[0]})
    partial.rename(path)
    return False


def work_through(jobs: list[tuple]) -> None:
    """Run the jobs in order on a few processes; fail when a part was skipped."""
    began, skipped = time.time(), 0
    with Pool(PROCESSES, prepare) as pool:
        for i, late in enumerate(pool.imap(part, jobs), 1):
            skipped += late
            if i % len(CELLS) == 0:
                sys.stdout.write(f"{i} of {len(jobs)} parts, {time.time() - began:.0f} s\n")
                sys.stdout.flush()
    if skipped:
        sys.exit(f"{skipped} of {len(jobs)} parts skipped: no part starts after {LAST_START}")


def reproduce(work: Path) -> None:
    """Run the hard datasets of ../holm-spread again, all six spreads."""
    work.mkdir(parents=True, exist_ok=True)
    work_through([("old", "hard", v, c, work) for c in range(REPRODUCED // CHUNK) for v in SPREADS])


def simulate(work: Path) -> None:
    """Do the judged run: rounds over all cells."""
    work.mkdir(parents=True, exist_ok=True)
    cells = [("null", *cell) for cell in CELLS] + [("power", s, POWER_SPREAD) for s in ("plain", "hard")]
    work_through([(*cell, c, work) for c in range(TARGET // CHUNK) for cell in cells])


def gather(work: Path, kind: str, cells: list[tuple[str, float]]) -> dict[tuple[str, float], dict[str, Vector]]:
    """Return every cell's datasets, cut to the chunks that all cells have, with p-values."""
    stem = {cell: f"{kind}_{cell[0]}_{round(1000 * cell[1])}" for cell in cells}
    here = [{int(p.stem.rsplit("_", 1)[1]) for p in plain_errors.files(work, f"{s}_*.npz")} for s in stem.values()]
    shared = sorted(set.intersection(*here))
    out = {}
    for cell, s in stem.items():
        parts = [np.load(work / f"{s}_{c}.npz") for c in shared]
        got = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
        got["p"] = 2 * stats.t.sf(np.abs(got["est"] / got["se"]), got["df"])
        out[cell] = got
    return out


def covered(d: dict[str, Vector], j: int, truth: Vector | float) -> Vector:
    """Say for each dataset and condition whether method j's 95% interval holds the truth."""
    half = stats.t.ppf(0.975, d["df"][:, j]) * d["se"][:, j]
    return np.abs(d["est"][:, j] - truth) <= half


def tables(work: Path) -> None:
    """Write the reproduction, the rates, the single tests, the power and the verdicts."""
    null = gather(work, "null", CELLS)
    power = gather(work, "power", [("plain", POWER_SPREAD), ("hard", POWER_SPREAD)])
    size, power_size = len(null[CELLS[0]]["p"]), len(power["plain", POWER_SPREAD]["p"])
    sys.stdout.write(f"{size} datasets per cell, {power_size} per power cell; enough: {size >= ENOUGH}\n")
    compare(gather(work, "old", [("hard", v) for v in SPREADS]), null, size)
    rates, single = [], []
    for (s, v), d in null.items():
        for j, name in enumerate(METHODS):
            hits = int(holm_any(d["p"][:, j]).sum())
            cover = 100 * covered(d, j, 0.0).mean(axis=0)
            low, high = wilson(hits, size)
            rates.append(
                {
                    "setting": s,
                    "spread": v,
                    "method": name,
                    "datasets": size,
                    "any_false_percent": round(100 * hits / size, 2),
                    "low": low,
                    "high": high,
                    "coverage_mean": round(float(cover.mean()), 2),
                    "coverage_lowest": round(float(cover.min()), 2),
                    "lowest_condition": NAMES[int(cover.argmin())],
                    "datasets_with_failed_fit": int(d["failed"][:, j].any(axis=1).sum()),
                }
            )
            single += [
                {
                    "setting": s,
                    "spread": v,
                    "method": name,
                    "condition": c,
                    "rejected_alone_percent": round(100 - float(cover[i]), 2),
                }
                for i, c in enumerate(NAMES)
            ]
    found = []
    for (s, _), d in power.items():
        for j, name in enumerate(METHODS):
            for i, (c, truth) in enumerate(REAL.items()):
                found.append(
                    {
                        "setting": s,
                        "method": name,
                        "condition": c,
                        "true_size": truth,
                        "datasets": power_size,
                        "found_at_holms_first_step_percent": round(
                            100 * float((d["p"][:, j, i] <= FIRST_STEP).mean()), 2
                        ),
                        "found_alone_percent": round(100 * float((d["p"][:, j, i] <= LEVEL).mean()), 2),
                        "coverage": round(100 * float(covered(d, j, np.array(list(REAL.values())))[:, i].mean()), 2),
                        "median_width": round(
                            float(np.median(2 * stats.t.ppf(0.975, d["df"][:, j, i]) * d["se"][:, j, i])), 3
                        ),
                        "mean_estimate": round(float(d["est"][:, j, i].mean()), 3),
                    }
                )
    write("rates.csv", rates)
    write("single_tests.csv", single)
    write("power.csv", found)
    write("verdicts.csv", judge(rates, found))


def judge(rates: list[dict], found: list[dict]) -> list[dict]:
    """Apply the four lines of the rule, and the other neighbours, to every method."""
    r, f = pd.DataFrame(rates), pd.DataFrame(found)
    size, power_size = int(r["datasets"].iloc[0]), int(f["datasets"].iloc[0])
    top, floor = limit(LEVEL, size, 1), limit(FLOOR_ONE / 100, size, -1)
    step = f.groupby(["method", "setting"])["found_at_holms_first_step_percent"].mean()
    out = []
    for name in METHODS:
        mine = r[(r["method"] == name) & (r["setting"] != "other")]
        other = r[(r["method"] == name) & (r["setting"] == "other")]["any_false_percent"].max()
        both = mine.groupby("setting")["any_false_percent"].mean()
        real = f[f["method"] == name]["coverage"].min()
        loss = max(step["recommended", s] - step[name, s] for s in ("plain", "hard"))
        lines = {
            "line_1_each_cell": mine["any_false_percent"].max() <= top,
            "line_2_together": both.max() <= limit(LEVEL, 6 * size, 1),
            "line_3_coverage": bool(
                mine["coverage_mean"].min() >= FLOOR_MEAN
                and mine["coverage_lowest"].min() >= floor
                and real >= limit(FLOOR_ONE / 100, power_size, -1)
            ),
            "line_4_power": loss <= POWER_LOSS,
        }
        out.append(
            {
                "method": name,
                "kind": "candidate" if name in CANDIDATES else "planted" if name in PLANTED else "reference",
                **{k: "yes" if v else "no" for k, v in lines.items()},
                "passes": "yes" if all(lines.values()) else "no",
                "other_neighbours": "yes" if other <= top else "no",
                "worst_plain": mine[mine["setting"] == "plain"]["any_false_percent"].max(),
                "worst_hard": mine[mine["setting"] == "hard"]["any_false_percent"].max(),
                "mean_plain": round(both["plain"], 2),
                "mean_hard": round(both["hard"], 2),
                "worst_other": other,
                "lowest_mean_coverage": mine["coverage_mean"].min(),
                "lowest_single_coverage": mine["coverage_lowest"].min(),
                "lowest_coverage_of_a_real_one": real,
                "power_plain": round(step[name, "plain"], 1),
                "power_hard": round(step[name, "hard"], 1),
                "limit_each_cell": round(top, 2),
                "limit_together": round(limit(LEVEL, 6 * size, 1), 2),
                "floor_single": round(floor, 2),
            }
        )
    return out


def compare(old: dict, null: dict, size: int) -> None:
    """Compare this program's rates with ../holm-spread: on its own seeds, and on fresh ones."""
    known = pd.read_csv(HERE.parent / "holm-spread/rates.csv").set_index(["setting", "spread", "intervals"])
    rows = []
    for name in METHODS[:2]:
        for source, cells in (("the same seeds", old), ("fresh seeds", null)):
            for (s, v), d in cells.items():
                if s == "other":
                    continue
                here = 100 * float(holm_any(d["p"][:, METHODS.index(name)]).mean())
                there = float(known.loc[(s, v, name), "any_false_percent"])
                error = np.sqrt(
                    here * (100 - here) / size + there * (100 - there) / int(known.loc[(s, v, name), "datasets"])
                )
                near = (
                    abs(round(here, 1) - there) < SAME
                    if source == "the same seeds"
                    else abs(here - there) <= APART * error
                )
                rows.append(
                    {
                        "source": source,
                        "setting": s,
                        "spread": v,
                        "intervals": name,
                        "datasets": len(d["p"]),
                        "here_percent": round(here, 1),
                        "holm_spread_percent": there,
                        "agrees": "yes" if near else "no",
                    }
                )
    write("reproduction.csv", rows)


def check(_: Path) -> None:
    """Compare the fits of the real data with the study's, and the linearised model with the full one."""
    prepare()
    frame, fits = KEPT["frame"], KEPT["fits"]
    y = frame["y"].to_numpy(dtype=float)
    got = fits.run(y)
    a = pd.read_csv(ROOT / "reports/part2_models.csv").set_index("termino")
    b = pd.read_csv(ROOT / "docs/checks/cluster-intervals/part2_departments.csv").set_index("termino")
    rows = []

    def add(what: str, off: float, allowed: float) -> None:
        rows.append(
            {
                "what": what,
                "largest_difference": round(off, 4),
                "allowed": allowed,
                "holds": "yes" if off <= allowed else "no",
            }
        )

    themes = [t for t, _ in CONDITIONS]
    a = a.reset_index().set_index(["modelo", "termino"]).loc[CONDITIONS]
    b = b.reset_index().set_index(["modelo", "termino"]).loc[CONDITIONS]
    own = np.array([c == EARLIER for c in NAMES])
    add("published", max(np.abs(got["est"][0] - a["estimado"]).max(), np.abs(got["se"][0] - a["ee"]).max()), 0.01)
    known = np.where(own, b["estimado"], b["pendiente_aleatoria"]), np.where(own, b["ee_jack"], b["ee_pa"])
    add("recommended", max(np.abs(got["est"][1] - known[0]).max(), np.abs(got["se"][1] - known[1]).max()), 0.01)
    border = pd.read_csv(HERE.parent / "interval-coverage/border_cr2.csv").iloc[0]
    j, i = METHODS.index("cr2"), NAMES.index("dist_frontera_mx_km")
    half = float(stats.t.ppf(0.975, got["df"][j, i]) * got["se"][j, i])
    add(
        "CR2 for the border distance, estimate and ends of the interval",
        max(
            abs(got["est"][j, i] - border["estimado"]),
            abs(got["est"][j, i] - half - border["ic_inf"]),
            abs(got["est"][j, i] + half - border["ic_sup"]),
        ),
        0.01,
    )
    off = []
    for i, (t, c) in enumerate(CONDITIONS):
        if c == EARLIER:
            continue
        model, place = fits.tests.plain[t], 1 + fits.tests.terms[t].index(c)
        z, var, _ = fits.working(model, model.fit(y, fits.tests.n, (0.55, 0.8)), y)
        g = fits.bare(c, t, frame).fit(z, var, (0.8, 0.5, 0.2))
        off += [abs(g.beta[place] - got["est"][1, i]), abs(np.sqrt(g.cov[place, place]) - got["se"][1, i])]
    add("linearised random slope without a spatial term, against the full fit", max(off), 0.03)
    write("real_data_check.csv", rows)
    for r in rows:
        sys.stdout.write(f"{list(r.values())}\n")
    sys.stdout.write(f"{len(themes)} conditions; fits that did not converge: {int(got['failed'].sum())}\n")


def frame_for_r(work: Path) -> None:
    """Write the inputs of second_fit.R, the neighbours as a precision matrix, and this program's answers."""
    prepare()
    frame, fits = KEPT["frame"], KEPT["fits"]
    y = frame["y"].to_numpy(dtype=float)
    got = fits.run(y, ("Urban__urbana", "dist_frontera_mx_km"))
    columns = fits.tests.terms
    keep = sorted(set(columns["Urban"]) | set(columns["Geography"]))
    frame[["muni_2002", "departamento", "y", "n", *keep]].to_csv(work / "frame.csv", index=False, float_format="%.17g")
    near = neighbour_root(frame, pd.read_csv(ROOT / "data/derived/vecinos_knn5_dev.csv")) / 0.76
    np.savetxt(work / "root.csv", near, delimiter=",", fmt="%.17g")
    j, rows = METHODS.index("spatial_slope"), []
    for t, c in CONDITIONS:
        if c in ("Urban__urbana", "dist_frontera_mx_km"):
            i = NAMES.index(c)
            row = {
                "condition": c,
                "program": "this check, linearised REML",
                "estimate": got["est"][j, i],
                "se": got["se"][j, i],
            }
            row |= dict(
                zip(("sd_municipality", "sd_department", "sd_neighbours", "sd_slope"), got["sd"][i], strict=True)
            )
            rows.append({k: round(float(v), 4) if k not in ("condition", "program") else v for k, v in row.items()})
            (work / f"terms_{c}.txt").write_text("\n".join(columns[t]) + "\n", encoding="utf-8")
    write("second_fit.csv", rows)


def real(_: Path) -> None:
    """Write the 12 conditions by every method that passed, beside the recommended interval."""
    passed = [
        r["method"]
        for r in csv.DictReader((HERE / "verdicts.csv").open(encoding="utf-8"))
        if r["passes"] == "yes" and r["kind"] == "candidate"
    ]
    if not passed:
        sys.exit("No method passed, so by the rule the real conditions are not analysed.")
    from src.inference import holm  # noqa: PLC0415 - on the path once study is loaded

    prepare()
    got = KEPT["fits"].run(KEPT["frame"]["y"].to_numpy(dtype=float))
    rows = []
    for name in ("recommended", *passed):
        j = METHODS.index(name)
        p = 2 * stats.t.sf(np.abs(got["est"][j] / got["se"][j]), got["df"][j])
        half = stats.t.ppf(0.975, got["df"][j]) * got["se"][j]
        rows += [
            {
                "method": name,
                "condition": c,
                "estimate": round(float(got["est"][j, i]), 3),
                "low": round(float(got["est"][j, i] - half[i]), 3),
                "high": round(float(got["est"][j, i] + half[i]), 3),
                "df": round(float(got["df"][j, i]), 1),
                "p": round(float(p[i]), 4),
                "holm": round(float(h), 3),
            }
            for i, (c, h) in enumerate(zip(NAMES, holm(p), strict=True))
        ]
    write("real_conditions.csv", rows)


if __name__ == "__main__":
    step, folder = sys.argv[1], Path(sys.argv[2])
    {
        "check": check,
        "reproduce": reproduce,
        "simulate": simulate,
        "tables": tables,
        "frame": frame_for_r,
        "real": real,
    }[step](folder)
