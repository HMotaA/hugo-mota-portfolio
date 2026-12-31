"""Simulate Part 4's data, publish its rates again and count how often each interval holds the truth (RULE.md).

Usage, from the project root: .venv/bin/python docs/checks/rates-coverage/cover.py <step> <cells.npz> <scratch> [...]
  arm <cells> <scratch> <arm> <datasets> <processes>  simulate and fit, resumable; also draws the truth over new places
  summary <cells> <scratch>                           write coverage.csv and checks.csv
  real <cells> <scratch>                              the intervals of the real data, real_intervals.csv
Only totals by published group are kept.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402 - engine sets the thread limits before numpy is imported

from concurrent.futures import ProcessPoolExecutor

sys.path[:0] = [str(Path(__file__).parent)]
from engine import HERE, NT, Array, Design, Rates, draws  # noqa: I001 - thread limits first

import numpy as np
import pandas as pd

import read as rd
from simulate import EXTRA, Arm, Simulator

CHUNK, TRUTHS = 20, 4000
PLACES = (("Education", 0.45), ("Identity__maya", 0.60))
LIKE = {"dep": 0.45, "muni": 0.65, "slopes": PLACES, "traits": "alike"}
ARMS = {
    "equal": Arm(1),
    "low": Arm(2, dep=0.39),
    "high": Arm(3, dep=0.95),
    "heavy": Arm(4, heavy=True),
    "alike": Arm(5, **LIKE),  # type: ignore[arg-type]
    "closest": Arm(6, misfit=True, **LIKE),  # type: ignore[arg-type]
    "same_size": Arm(7, same_size=True),
    "size_up": Arm(8, size_dep=0.5, size_muni=0.5),
    "size_down": Arm(9, size_dep=-0.5, size_muni=-0.5),
}
DECIDE = ("equal", "low", "high", "heavy", "alike", "closest")


def keep(r: Rates, name: str) -> dict[str, Array]:
    """Return what the intervals need from one procedure."""
    lo, hi = np.percentile(r.refits, [2.5, 97.5], axis=1)
    return {name: r.point, f"{name}_lo": lo, f"{name}_hi": hi, f"{name}_sd": rd.spread(r.refits),
            f"{name}_jack": rd.jackknife(r.point, r.jack), f"{name}_ab": np.array(r.ab)}  # fmt: skip


def by_dep(design: Design, value: Array) -> Array:
    """Sum one number per cell over each group and department (crossings 1 to 7)."""
    c, w = design.cells, design.window
    at = design.combo[w] * design.nd + c.dep[c.muni[w]]
    out: Array = design.g @ np.bincount(at, weights=value[w], minlength=len(design.combos) * design.nd).reshape(
        -1, design.nd
    )
    return out


def analyse(design: Design, ev: Array, at: tuple[Array, Array], counts: Array) -> dict[str, Array]:
    """Publish one dataset both ways, and its observed rates."""
    old, new, full = design.both(ev, at, counts)
    seen, e, y = design.collect(ev), by_dep(design, ev), by_dep(design, design.cells.py)
    with np.errstate(divide="ignore", invalid="ignore"):
        without = (e.sum(axis=1, keepdims=True) - e) / (y.sum(axis=1, keepdims=True) - y)
        error = rd.jackknife(seen / design.py_g, without)
    error[design.g_dep[:, 0]] = np.nan  # one department: nothing to leave out
    return keep(old, "old") | keep(new, "new") | {
        "seen": seen, "seen_jack": error, "sds": full.sds[:2], "women": np.array([full.beta[1], full.se[1]])
    }  # fmt: skip


def simulator(cells: str, name: str) -> Simulator:
    """Return this process's simulator of an arm (one at a time)."""
    global _KEPT  # noqa: PLW0603 - one copy of the design per process
    if "_KEPT" not in globals() or _KEPT[0] != name:
        _KEPT = (name, Simulator(Design(Path(cells)), ARMS[name]))
    out: Simulator = _KEPT[1]
    return out


def save(path: Path, rows: list[dict[str, Array] | None]) -> None:
    """Write a chunk whole; a dataset that failed is a gap."""
    shape = next(r for r in rows if r is not None)
    full = {
        k: np.stack([r[k] if r is not None else np.full(np.shape(v), np.nan) for r in rows]) for k, v in shape.items()
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".tmp").open("wb") as f:
        np.savez(f, **full)
    path.with_suffix(".tmp").rename(path)


def chunk(job: tuple[str, str, str, str, int]) -> None:
    """Fit one chunk of datasets, or draw one chunk of worlds for the truth over places like these."""
    cells, folder, name, kind, first = job
    path = Path(folder) / name / f"{kind}_{first:05d}.npz"
    if path.exists():
        return
    sim = simulator(cells, name)
    design, rows = sim.design, []
    counts = draws(design.nd)
    for number in range(first, first + CHUNK * (10 if kind == "truth" else 1)):
        if kind == "truth":
            rows.append({"here": sim.here(sim.world(sim.rng(EXTRA + number)))})
            continue
        ev, world = sim.dataset(number)
        start = (sim.beta[1 : 1 + NT], sim.beta[0] + design.cells.x @ sim.beta[1 + NT :])
        try:
            rows.append(analyse(design, ev, start, counts) | {"here": sim.here(world)})
        except (RuntimeError, np.linalg.LinAlgError) as error:
            sys.stdout.write(f"{name} {number}: {error}\n")
            rows.append(None)
    save(path, rows)


def load(folder: Path, name: str, kind: str) -> dict[str, Array]:
    """Return every saved chunk of an arm."""
    files = [np.load(p) for p in plain_errors.files(folder / name, f"{kind}_*.npz")]
    return {k: np.concatenate([f[k] for f in files]) for k in files[0].files}


def effective(design: Design) -> float:
    """Return how many departments of equal size would weigh like these 18."""
    size = np.bincount(design.cells.dep[design.cells.muni], weights=design.cells.py)
    return float(size.sum() ** 2 / (size**2).sum())


def summary(cells: str, folder: Path) -> None:
    """Write the tables from every arm that has datasets."""
    out, checks = [], []
    for name, arm in ARMS.items():
        if not (folder / name).exists():
            continue
        sim = simulator(cells, name)
        d, got, draws_ = sim.design, load(folder, name, "data"), load(folder, name, "truth")["here"]
        truths = {"these 18 departments": got["here"], "departments like them": draws_.mean(axis=0),
                  "a typical place": sim.typical()}  # fmt: skip
        t = rd.table(got, truths, d.py_g, d.rows["crossing"].to_numpy(), (d.nd, effective(d)))
        out.append(t.assign(arm=name))
        women = got["women"]
        hit = np.abs(women[:, 0] - sim.beta[1]) <= 1.959964 * women[:, 1]
        inside = rd.covers((got["new_lo"], got["new_hi"]), got["seen"] / d.py_g)
        checks.append({
            "arm": name, "decides": name in DECIDE, "datasets": len(hit),
            "failed_fits": int(np.isnan(got["new"][:, 0]).sum()),
            "true_sd_dep": arm.dep, "mean_sd_dep": np.nanmean(got["sds"][:, 0]), "true_sd_muni": arm.muni,
            "mean_sd_muni": np.nanmean(got["sds"][:, 1]), "women_model_interval": 100 * hit.mean(),
            "median_map_a": np.nanmedian(got["new_ab"][:, 0]), "median_map_b": np.nanmedian(got["new_ab"][:, 1]),
            "effective_departments": effective(d),
            "like_them_over_typical_median": np.median(truths["departments like them"] / truths["a typical place"]),
            "truth_error_percent_most": 100 * (draws_.std(axis=0) / np.sqrt(len(draws_)) / draws_.mean(axis=0)).max(),
            **{
                    f"published_rate_over_{k.replace(' ', '_')}": np.exp(np.nanmedian(np.log(got["new"] / v)))
                    for k, v in truths.items()
                },
                "observed_outside_published_interval": 100 * (1 - inside.mean()),
        })  # fmt: skip
    coverage = pd.concat(out)
    coverage[["arm", *[c for c in coverage if c != "arm"]]].to_csv(HERE / "coverage.csv", index=False)
    pd.DataFrame(checks).round(3).to_csv(HERE / "checks.csv", index=False)


def real_ends(cells: str) -> tuple[Design, dict[str, Array], dict[str, tuple[Array, Array]]]:
    """Publish the real data once more: the design, the saved numbers and the ends of every interval."""
    d = Design(Path(cells))
    sim = Simulator(d, Arm(0))
    got = analyse(d, d.cells.ev, (sim.beta[1 : 1 + NT], sim.beta[0] + d.cells.x @ sim.beta[1 + NT :]), draws(d.nd))
    got = {k: v[None] for k, v in got.items()}
    return d, got, rd.intervals(got, d.py_g, d.nd, effective(d))


def real(cells: str) -> None:
    """Write the real groups' intervals, without crossing 8 (single departments).

    The observed rate with departments left out is not written, for privacy.
    """
    d, got, ends = real_ends(cells)
    t = d.rows.join(d.labels.drop(columns=["mostrado"]))
    for name, (lo, hi) in ends.items():
        if name != rd.PLANT and not name.startswith("observed rate, departments left out"):
            t[f"{name}: low"], t[f"{name}: high"] = lo[0], hi[0]
    t["model rate, corrected"] = got["new"][0]
    t[t["crossing"] != 8].drop(columns=["dep"]).to_csv(HERE / "real_intervals.csv", index=False, float_format="%.7g")  # noqa: PLR2004


if __name__ == "__main__":
    step, where = sys.argv[1], sys.argv[2]
    if step == "arm":
        folder, arm_name, datasets, processes = sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
        jobs = [(where, folder, arm_name, "truth", i) for i in range(0, TRUTHS, 10 * CHUNK)]
        jobs += [(where, folder, arm_name, "data", i) for i in range(0, datasets, CHUNK)]
        with ProcessPoolExecutor(processes) as pool:
            list(pool.map(chunk, jobs))
    elif step == "summary":
        summary(where, Path(sys.argv[3]))
    else:
        real(where)
