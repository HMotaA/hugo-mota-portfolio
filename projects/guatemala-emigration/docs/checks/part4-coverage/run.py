"""Simulate departures on the real Part 4 design and count how often each interval holds the truth (RULE.md).

Usage, from the project root: .venv/bin/python docs/checks/part4-coverage/run.py <step> <scratch> [...]
  arm <scratch> <arm> <datasets> <processes> <HH:MM>  simulate and fit, resumable; no new chunk after that time
  summary <scratch>                                   write coverage.csv, holm.csv, holm_by_condition.csv, checks.csv
  rebuild <scratch> <arm> <dataset>                   make one dataset again and print its fit
The cells come from `docs/checks/fit-audit/part4.py load <scratch>`. Only totals and fitted numbers are kept.
"""

# ruff: noqa: E402 - fitter sets the thread limits before numpy is imported

import sys
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent)]
from fitter import Array, Cells, Fit  # noqa: I001 - fitter sets the thread limits before numpy is imported

import numpy as np
import pandas as pd
from numba import njit
from scipy import stats

HERE = Path(__file__).parent
TRUTH = Path("docs/checks/part4-replication/coefficients.csv")
SEED = (20261226, 4)
CHUNK = 25
FOUR = ("Education", "Farm", "Urban__urbana", "emig_previa_1992_2002_pct")
NT = 29  # trait columns; column 0 is the intercept, 1 is women, 30 to 41 are the 12 conditions
CONDITIONS = np.arange(1 + NT, 42)
SHOWN = np.r_[1, CONDITIONS]
SLOPES = {"sex2": 0.56, "Education": 0.56, "Farm": 0.24, "Urban__urbana": 0.25}
FAULTY_SD = 0.02


@dataclass(frozen=True)
class Arm:
    """What one arm changes: SDs, slopes that differ, tails, and which conditions have an association."""

    code: int
    dep: float = 0.59
    muni: float = 0.82
    slopes: tuple[tuple[str, float], ...] = ()
    heavy: tuple[str, ...] = ()
    real: str = "all"
    tied: float = 0.0  # correlation of each department's own slopes with its level


ALL = tuple(SLOPES.items())
ARMS = {
    "a": Arm(1),
    "b_low": Arm(2, dep=0.39),
    "b_high": Arm(3, dep=0.95),
    "c": Arm(4, slopes=ALL),
    "c_two": Arm(5, dep=0.41, muni=0.75, slopes=(("sex2", 0.56), ("Education", 0.56))),
    "d": Arm(6, heavy=("dep",)),
    "e": Arm(7, real="none"),
    "e_slopes": Arm(8, slopes=ALL, real="none"),
    "f_four": Arm(9, real="four"),
    "c_match": Arm(11, dep=0.45, muni=0.65, slopes=(("sex2", 0.56), ("Education", 0.45), ("Identity__maya", 0.60))),
    "g_tied": Arm(
        12, dep=0.45, muni=0.65, slopes=(("sex2", 0.56), ("Education", 0.45), ("Identity__maya", 0.60)), tied=-0.7
    ),
    "h_hard": Arm(10, slopes=ALL, heavy=("dep", "muni", "slope")),
}


@njit(cache=True)
def chances(codes, muni, dep, trait, place, by_sex):  # type: ignore[no-untyped-def]  # noqa: ANN001, ANN201, PLR0913
    """Return each cell's yearly probability of leaving."""
    out = np.empty(len(muni))
    for i in range(len(muni)):
        eta = place[muni[i]]
        for c in codes[i]:
            if c >= 0:
                eta += trait[c]
        if codes[i, 0] >= 0:
            eta += by_sex[dep[muni[i]]]
        out[i] = 1 / (1 + np.exp(-eta))
    return out


def truth(names: list[str], arm: Arm) -> Array:
    """Return the 42 true coefficients of an arm, intercept first."""
    beta = pd.read_csv(TRUTH, index_col=0).loc[names, "estimate"].to_numpy(float).copy()
    keep = {"all": names, "none": names[: 1 + NT], "four": [*names[: 1 + NT], *FOUR]}[arm.real]
    beta[[n not in keep for n in names]] = 0.0
    return beta


def simulate(cells: Cells, names: list[str], arm: Arm, number: int) -> tuple[Array, tuple[Array, Array, Array]]:
    """Draw one dataset; also return the true linear predictor, used only as the place where the search starts."""
    rng = np.random.default_rng(np.random.SeedSequence([*SEED, arm.code, number]))

    def draw(what: str, sd: float, size: int) -> Array:
        raw = rng.standard_t(3, size) / np.sqrt(3) if what in arm.heavy else rng.standard_normal(size)
        return sd * raw

    beta, nd = truth(names, arm), len(cells.labels)
    level = draw("dep", arm.dep, nd)
    place = beta[0] + cells.x @ beta[1 + NT :] + level[cells.dep]
    place += draw("muni", arm.muni, len(cells.dep))
    by_sex = np.zeros(nd)
    for name, sd in arm.slopes:
        dev, at = draw("slope", sd, nd), names.index(name)
        if arm.tied:
            dev = arm.tied * sd * level / arm.dep + np.sqrt(1 - arm.tied**2) * dev
        if at == 1:
            by_sex = dev
        else:
            place += cells.x[:, at - 1 - NT] * dev[cells.dep]
    trait = beta[1 : 1 + NT]
    p = chances(cells.codes, cells.muni, cells.dep, trait, place, by_sex)
    return rng.binomial(cells.py.astype(np.int64), p).astype(float), (trait, place, by_sex)


def analyse(cells: Cells, ev: Array, at: tuple[Array, Array, Array]) -> dict[str, Array]:
    """Fit the model, the 18 fits without a department, the 13 slope models and the faulty fit."""
    nd = len(cells.labels)
    work, full, rounds = cells.fit_pql(ev, at[0], at[1] + 0.0, np.zeros(nd), np.array([0.6, 0.8, 0.0]))
    rest = np.empty((nd, len(full.beta)))
    for d in range(nd):
        keep = np.ones(nd, dtype=np.bool_)
        keep[d] = False
        rest[d] = work.search(full.sds, keep=keep).beta
    slope = np.full((len(SHOWN), 3), np.nan)
    extra, _ = work.effects(full)
    place = full.beta[0] + cells.x @ full.beta[1 + NT :] + extra
    start = np.r_[full.sds[:2], 0.3]
    # women: linearised again until it settles. The conditions: the municipality effects already absorb their slopes
    _, women, again = cells.fit_pql(ev, full.beta[1 : 1 + NT], place, np.zeros(nd), start, slope=1)
    fits: list[Fit] = [women, *(work.search(start, slope=int(j)) for j in CONDITIONS)]
    for i, (j, f) in enumerate(zip(SHOWN, fits, strict=True)):
        slope[i] = f.beta[j], f.se[j], f.sds[2]
    bad = work.search(full.sds, fixed_dep=FAULTY_SD)
    return {
        "beta": full.beta,
        "se": full.se,
        "jack": np.sqrt((nd - 1) / nd * ((rest - full.beta) ** 2).sum(axis=0)),
        "sds": full.sds[:2],
        "slope": slope,
        "faulty": np.column_stack([bad.beta, bad.se])[SHOWN],
        "faulty_muni": bad.sds[[1]],
        "rounds": np.array([rounds, again]),
    }


def chunk(job: tuple[str, str, int, float]) -> str:
    """Fit one chunk of datasets and save it whole; a dataset that fails is kept as a gap and counted."""
    folder, name, first, stop = job
    path = Path(folder) / "arms" / name / f"{first:05d}.npz"
    if path.exists():
        return "kept"
    if datetime.now().timestamp() > stop:
        return "late"
    global _CELLS  # noqa: PLW0603 - one copy of the design per process
    if "_CELLS" not in globals():
        _CELLS = Cells(Path(folder) / "cells.npz")
    names = ["(Intercept)", *_CELLS.names, *COLUMNS]
    out: list[dict[str, Array] | None] = []
    for number in range(first, first + CHUNK):
        ev, at = simulate(_CELLS, names, ARMS[name], number)
        try:
            out.append(analyse(_CELLS, ev, at))
        except (RuntimeError, np.linalg.LinAlgError) as error:
            sys.stdout.write(f"{name} {number}: {error}\n")
            out.append(None)
    shape = next(o for o in out if o is not None)
    full = {k: np.stack([o[k] if o is not None else np.full(v.shape, np.nan) for o in out]) for k, v in shape.items()}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".tmp").open("wb") as f:
        np.savez(f, **full)
    path.with_suffix(".tmp").rename(path)
    return "done"


COLUMNS = (
    "Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
    "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km",
)  # fmt: skip


def run_arm(folder: str, name: str, datasets: int, processes: int, until: str) -> None:
    """Run the chunks of one arm that have no file."""
    hour, minute = map(int, until.split(":"))
    now = datetime.now()
    stop = now.replace(hour=hour, minute=minute, second=0).timestamp()
    jobs = [(folder, name, i, stop) for i in range(0, datasets, CHUNK)]
    with ProcessPoolExecutor(processes) as pool:
        got = list(pool.map(chunk, jobs))
    took = (datetime.now() - now).total_seconds()
    sys.stdout.write(f"{name}: {got.count('done')} chunks done, {got.count('late')} left out, {took:.0f} s\n")


def load(folder: Path, name: str) -> dict[str, Array]:
    """Return every saved dataset of an arm."""
    files = [np.load(p) for p in sorted((folder / "arms" / name).glob("*.npz"))]
    return {k: np.concatenate([f[k] for f in files]) for k in files[0].files}


def intervals(got: dict[str, Array]) -> dict[str, tuple[Array, Array, Callable[[Array], Array], float]]:
    """Return, for each interval: estimates, errors, the two-sided p-value of a ratio, and the 95% multiplier."""

    def p_t(df: int) -> Callable[[Array], Array]:
        return lambda r: 2 * stats.t.sf(np.abs(r), df)

    b, se, jack = got["beta"][:, SHOWN], got["se"][:, SHOWN], got["jack"][:, SHOWN]
    t17, t5, z = stats.t.ppf(0.975, 17), stats.t.ppf(0.975, 5), stats.norm.ppf(0.975)

    def p_z(r: Array) -> Array:
        return 2 * stats.norm.sf(np.abs(r))

    return {
        "model, normal": (b, se, p_z, z),
        "model, t17": (b, se, p_t(17), t17),
        "departments left out, t17": (b, jack, p_t(17), t17),
        "slope may differ, t17": (got["slope"][:, :, 0], got["slope"][:, :, 1], p_t(17), t17),
        "reserve: model, t5": (b, se, p_t(5), t5),
        "faulty fit, normal": (got["faulty"][:, :, 0], got["faulty"][:, :, 1], p_z, z),
    }


def wilson(hits: int, n: int) -> tuple[float, float]:
    """Return the 95% Wilson interval of a share, in percent."""
    ci = stats.binomtest(int(hits), int(n)).proportion_ci(method="wilson")
    return round(100 * ci.low, 1), round(100 * ci.high, 1)


def holm(p: Array) -> Array:
    """Return Holm-adjusted p-values, one family per row."""
    order = np.argsort(p, axis=1)
    k = p.shape[1]
    up = np.maximum.accumulate(np.take_along_axis(p, order, axis=1) * np.arange(k, 0, -1), axis=1)
    out = np.empty_like(p)
    np.put_along_axis(out, order, np.minimum(up, 1.0), axis=1)
    return out


def summary(folder: Path) -> None:
    """Write the tables from every arm that has datasets. A dataset whose fit failed counts as a miss."""
    names = ["(Intercept)", *Cells(folder / "cells.npz").names, *COLUMNS]
    terms = [names[j] for j in SHOWN]
    cover, families, single, checks = [], [], [], []
    for arm_name, arm in ARMS.items():
        if not (folder / "arms" / arm_name).exists():
            continue
        got, real = load(folder, arm_name), truth(names, arm)[SHOWN]
        n = len(got["beta"])
        checks.append(
            {
                "arm": arm_name,
                "datasets": n,
                "failed_fits": int(np.isnan(got["beta"][:, 0]).sum()),
                "true_sd_dep": arm.dep,
                "mean_sd_dep": round(float(np.nanmean(got["sds"][:, 0])), 3),
                "true_sd_muni": arm.muni,
                "mean_sd_muni": round(float(np.nanmean(got["sds"][:, 1])), 3),
                "mean_sd_muni_faulty": round(float(np.nanmean(got["faulty_muni"])), 3),
                "most_rounds": int(np.nanmax(got["rounds"])),
            }
        )
        for kind, (b, se, p_of, times) in intervals(got).items():
            hit = np.abs(b - real) <= times * se
            mean = np.nanmean(b, axis=0)  # added after arms a and c were read: is a miss the width, or another target?
            for i, term in enumerate(terms):
                low, high = wilson(hit[:, i].sum(), n)
                cover.append(
                    {
                        "arm": arm_name,
                        "interval": kind,
                        "term": term,
                        "datasets": n,
                        "truth": round(real[i], 4),
                        "coverage": round(100 * hit[:, i].mean(), 1),
                        "mc_low": low,
                        "mc_high": high,
                        "coverage_of_own_mean": round(100 * (np.abs(b - mean) <= times * se)[:, i].mean(), 1),
                        "bias": round(float(np.nanmean(b[:, i]) - real[i]), 4),
                        "sd_of_estimates": round(float(np.nanstd(b[:, i], ddof=1)), 4),
                        "root_mean_square_se": round(float(np.sqrt(np.nanmean(se[:, i] ** 2))), 4),
                        "median_half_width": round(float(np.nanmedian(times * se[:, i])), 4),
                    }
                )
            found = holm(np.nan_to_num(p_of(b[:, 1:] / se[:, 1:]), nan=1.0)) < 0.05  # noqa: PLR2004 - Holm at 5%
            null = holm(np.nan_to_num(p_of((b - real)[:, 1:] / se[:, 1:]), nan=1.0)) < 0.05  # noqa: PLR2004
            is_real = real[1:] != 0
            for what, share in (
                ("anything found", found.any(axis=1)),
                ("a false finding", (found & ~is_real).any(axis=1)),
                ("a false finding if nothing were real (estimates minus truth)", null.any(axis=1)),
                ("at least one of the published four", found[:, [terms[1:].index(f) for f in FOUR]].any(axis=1)),
                ("all of the published four", found[:, [terms[1:].index(f) for f in FOUR]].all(axis=1)),
            ):
                low, high = wilson(share.sum(), n)
                families.append(
                    {
                        "arm": arm_name,
                        "interval": kind,
                        "what": what,
                        "datasets": n,
                        "percent": round(100 * share.mean(), 1),
                        "mc_low": low,
                        "mc_high": high,
                    }
                )
            for i, term in enumerate(terms[1:]):
                low, high = wilson(found[:, i].sum(), n)
                single.append(
                    {
                        "arm": arm_name,
                        "interval": kind,
                        "term": term,
                        "truth": round(real[1 + i], 4),
                        "percent_passing_holm": round(100 * found[:, i].mean(), 1),
                        "mc_low": low,
                        "mc_high": high,
                    }
                )
    for name, table in (
        ("coverage", cover), ("holm", families), ("holm_by_condition", single), ("checks", checks),
    ):  # fmt: skip
        pd.DataFrame(table).to_csv(HERE / f"{name}.csv", index=False)


if __name__ == "__main__":
    step, scratch = sys.argv[1], sys.argv[2]
    if step == "arm":
        run_arm(scratch, sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6])
    elif step == "summary":
        summary(Path(scratch))
    elif step == "rebuild":
        c = Cells(Path(scratch) / "cells.npz")
        cols = ["(Intercept)", *c.names, *COLUMNS]
        events, where = simulate(c, cols, ARMS[sys.argv[3]], int(sys.argv[4]))
        r = analyse(c, events, where)
        sys.stdout.write(f"departures {events.sum():.0f}; SDs {r['sds'].round(4)}\n")
        sys.stdout.write(pd.DataFrame({"estimate": r["beta"], "se": r["se"], "jackknife": r["jack"]}, cols).to_string())
