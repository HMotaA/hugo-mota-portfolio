"""Count how often each interval holds the truth, map refitted or not (RULE.md), and read the rule's words.

Usage, from the project root: .venv/bin/python docs/checks/map-refit/count.py <step> <cells.npz> [...]
  arm <cells> <scratch> <earlier> <setting> <datasets> <processes>  simulate and fit, resumable
  summary <cells> <scratch> <earlier>                               coverage.csv, checks.csv, choice.csv
  real <cells>  real_intervals.csv and real_widths.csv, only after the simulation
`<earlier>`: the scratch folder of `../rates-coverage/cover.py`, for its 4,000 draws of the truth over such places.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402 - the engine sets the thread limits before numpy is imported

import warnings
from concurrent.futures import ProcessPoolExecutor

sys.path[:0] = [str(Path(__file__).parent)]
from nested import HERE, NT, Array, Inner, Nested  # noqa: I001 - thread limits first
from engine import Design, Rates, draws, refit

import cover
import numpy as np
import pandas as pd
import read as rd
from scipy import stats
from simulate import Arm, Simulator

FIRST, CHUNK, LOST_MOST = 100_000, 20, 10
R1, R2 = "map refitted, percentile", "map refitted, spread"
FIXED, CAUTIOUS, PLANT = "published procedure (map fixed)", "cautious interval", "planted: map refitted, half as wide"
SHOWN = "published (R)"
SETTINGS = cover.DECIDE
ENOUGH, WIDE = 90.0, 97.5  # percent, RULE.md


def ends_of(rates: Array) -> tuple[Array, Array]:
    """Return the 2.5 and 97.5 percentiles over the resamples that did not fail."""
    lo, hi = np.nanpercentile(rates, [2.5, 97.5], axis=1)
    return lo, hi


def keep(point: Rates, n: Nested) -> dict[str, Array]:
    """Return what the intervals need from one dataset. Too many failed resamples: no refitted interval."""
    lost = int(np.isnan(n.moved[0]).sum())
    lo, hi = ends_of(n.moved)
    sd = np.nanstd(np.log(n.moved), axis=1, ddof=1)
    if lost > LOST_MOST:
        lo, hi, sd = (np.full_like(lo, np.nan) for _ in range(3))
    f_lo, f_hi = ends_of(n.fixed)
    return {
        "point": point.point, "lo": lo, "hi": hi, "sd": sd, "fixed_lo": f_lo, "fixed_hi": f_hi,
        "jack": rd.jackknife(point.point, point.jack), "under": np.nanmean(n.moved < point.point[:, None], axis=1),
        "b": np.nanpercentile(n.b, [0, 2.5, 50, 97.5, 100]), "full_b": np.array(point.ab[1]),
        "lost": np.array(lost), "at_low": np.array(n.at_low), "at_high": np.array(n.at_high),
    }  # fmt: skip


def analyse(inner: Inner, ev: Array, at: tuple[Array, Array]) -> dict[str, Array]:
    """Publish one dataset as corrected, and refit its map in every resample."""
    d = inner.design
    work, full, _ = d.fit(ev, at)
    sd = float(full.sds[1])
    left = refit(work, 1 - np.eye(d.nd), sd, None)[1]
    a, b = d.maps(ev, left)
    r = d.rates(np.vstack([full.beta, left]), a, b)
    point = Rates(r[:, 0], r[:, :0], r[:, 1:], (float(a[0]), float(b[0])))
    return keep(point, inner.run(ev, work, sd, point.ab)) | {"women": np.array([full.beta[1], full.se[1]])}


def chunk(job: tuple[str, str, str, int]) -> None:
    """Fit one chunk of datasets."""
    cells, folder, name, first = job
    path = Path(folder) / name / f"data_{first:06d}.npz"
    if path.exists():
        return
    global _INNER  # noqa: PLW0603 - one copy of the design per process
    if "_INNER" not in globals() or _INNER[0] != name:
        s = cover.simulator(cells, name)
        _INNER = (name, s, Inner(s.design, draws(s.design.nd)))
    _, sim, inner = _INNER
    rows: list[dict[str, Array] | None] = []
    start = (sim.beta[1 : 1 + NT], sim.beta[0] + sim.design.cells.x @ sim.beta[1 + NT :])
    for number in range(first, first + CHUNK):
        ev, world = sim.dataset(number)
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            try:
                got = analyse(inner, ev, start)
            except (RuntimeError, np.linalg.LinAlgError) as error:
                sys.stdout.write(f"{name} {number}: FAILED: {error}\n")
                got = None
        for w in seen:
            sys.stdout.write(f"{name} {number}: {w.category.__name__}: {w.message}\n")
        rows.append(None if got is None else got | {"here": sim.here(world), "warnings": np.array(len(seen))})
    sys.stdout.flush()
    cover.save(path, rows)


def intervals(got: dict[str, Array], n_dep: int, effective: float) -> dict[str, tuple[Array, Array]]:
    """Return the ends of the five intervals of RULE.md (datasets x groups)."""
    lo, hi = got["lo"], got["hi"]
    middle, half = np.sqrt(lo * hi), np.sqrt(hi / lo)
    t, few = stats.t.ppf(0.975, n_dep - 1), stats.t.ppf(0.975, effective - 1)
    return {
        R1: (lo, hi),
        R2: rd.around(got["point"], got["sd"] * np.sqrt(n_dep / (n_dep - 1)), t),
        FIXED: (got["fixed_lo"], got["fixed_hi"]),
        CAUTIOUS: rd.around(got["point"], got["jack"], few),
        PLANT: (middle / np.sqrt(half), middle * np.sqrt(half)),
    }


def coverage(
    got: dict[str, Array], truths: dict[str, Array], crossing: Array, sizes: tuple[int, float]
) -> pd.DataFrame:
    """Return coverage by interval, truth and block of groups."""
    rows = []
    blocks = {"1 to 7": crossing != 8} | {str(n): crossing == n for n in np.unique(crossing)}  # noqa: PLR2004 - 8 is by department
    for name, (lo, hi) in intervals(got, *sizes).items():
        for what, truth in truths.items():
            true = np.broadcast_to(truth, lo.shape)
            hit = rd.covers((lo, hi), true)
            for block, at in blocks.items():
                mean, low, high = rd.share(hit[:, at])
                by = 100 * hit[:, at].mean(axis=0)
                rows.append({
                    "interval": name, "truth": what, "crossing": block, "groups": int(at.sum()), "datasets": len(lo),
                    "coverage": round(mean, 1), "mc_low": round(low, 1), "mc_high": round(high, 1),
                    "lowest_group": round(by.min(), 1), "groups_under_90": round(100 * (by < ENOUGH).mean(), 1),
                    "truth_below": round(100 * (true < lo)[:, at].mean(), 1),
                    "truth_above": round(100 * (true > hi)[:, at].mean(), 1),
                    "median_upper_over_lower": round(float(np.nanmedian(hi[:, at] / lo[:, at])), 3),
                    "verdict": rd.verdict(low, high, mean) + (", wider than needed" if mean > WIDE else ""),
                })  # fmt: skip
    return pd.DataFrame(rows)


def good(t: pd.DataFrame) -> pd.Series:
    """Return whether each row is good enough: its Monte Carlo interval reaches 93%, few groups held under 90%."""
    return (t["mc_high"] >= rd.STANDS) & (t["groups_under_90"] <= 10)  # noqa: PLR2004 - one in ten, RULE.md


def choice(t: pd.DataFrame) -> pd.DataFrame:
    """Apply RULE.md's choice to the coverage of all six settings."""
    t = t[(t["crossing"] == "1 to 7") & t["interval"].isin([R1, R2, CAUTIOUS])].assign(good=good)
    heavy = t[t["setting"] == "heavy"].set_index(["interval", "truth"])["coverage"]
    rows = []
    for name, own in t.groupby("interval"):
        gap = min(heavy[name] - heavy[CAUTIOUS])
        rows.append({
            "interval": name, "settings": own["setting"].nunique(), "good_in_all": bool(own["good"].all()),
            "good_without_heavy": bool(own.loc[own["setting"] != "heavy", "good"].all()),
            "heavy_against_cautious": round(float(gap), 1),
            "width_in_closest": own.loc[own["setting"] == "closest", "median_upper_over_lower"].iloc[0],
        })  # fmt: skip
    c = pd.DataFrame(rows).sort_values("width_in_closest", ignore_index=True)
    ok = c["good_in_all"]
    if not ok.any():
        ok = c["good_without_heavy"] & (c["heavy_against_cautious"] >= -2)  # noqa: PLR2004 - points, RULE.md
    c["chosen"] = False
    if ok.any():
        at = c.index[ok][0]
        width = c.set_index("interval")["width_in_closest"]
        near = c.loc[at, "interval"] == R2 and width[R1] <= 1.02 * width[R2]  # 2%, RULE.md
        first = c.index[(c["interval"] == R1) & ok]
        c.loc[first[0] if near and len(first) else at, "chosen"] = True
    return c


def summary(cells: str, folder: Path, earlier: Path) -> None:
    """Write the tables from every setting that has datasets; the choice only when all six are there."""
    out, checks = [], []
    for name in SETTINGS:
        if not (folder / name).exists():
            continue
        sim = cover.simulator(cells, name)
        d, got = sim.design, cover.load(folder, name, "data")
        like = cover.load(earlier, name, "truth")["here"].mean(axis=0)
        truths = {"these 18 departments": got["here"], "departments like them": like}
        sizes = (d.nd, cover.effective(d))
        out.append(coverage(got, truths, d.rows["crossing"].to_numpy(), sizes).assign(setting=name))
        women, main = got["women"], d.rows["crossing"].to_numpy() != 8  # noqa: PLR2004
        checks.append({
            "setting": name, "datasets": len(women), "failed_datasets": int(np.isnan(got["point"][:, 0]).sum()),
            "resamples_lost": int(np.nansum(got["lost"])),
            "datasets_over_10_lost": int((got["lost"] > LOST_MOST).sum()),
            "warnings": int(np.nansum(got["warnings"])),
            "spread_at_low_end_percent": 100 * np.nansum(got["at_low"]) / (len(women) * 2525),
            "spread_at_high_end_percent": 100 * np.nansum(got["at_high"]) / (len(women) * 2525),
            "women_model_interval": 100 * (np.abs(women[:, 0] - sim.beta[1]) <= 1.959964 * women[:, 1]).mean(),
            "median_full_map_b": np.nanmedian(got["full_b"]), "median_refitted_map_b": np.nanmedian(got["b"][:, 2]),
            "lowest_refitted_map_b": np.nanmin(got["b"]), "highest_refitted_map_b": np.nanmax(got["b"]),
            "refits_under_the_point_percent": 100 * np.nanmean(got["under"][:, main]),
        })  # fmt: skip
    t = pd.concat(out)
    t[["setting", *[c for c in t if c != "setting"]]].to_csv(HERE / "coverage.csv", index=False)
    pd.DataFrame(checks).round(3).to_csv(HERE / "checks.csv", index=False)
    if t["setting"].nunique() == len(SETTINGS):
        choice(t).to_csv(HERE / "choice.csv", index=False)


def real(cells: str) -> None:
    """Write the real groups' intervals (crossings 1 to 7) and their widths beside the published ones."""
    d = Design(Path(cells))
    sim = Simulator(d, Arm(0))
    start = (sim.beta[1 : 1 + NT], sim.beta[0] + d.cells.x @ sim.beta[1 + NT :])
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        got = analyse(Inner(d, draws(d.nd)), d.cells.ev, start)
    for w in seen:
        sys.stdout.write(f"real: {w.category.__name__}: {w.message}\n")
    sys.stdout.write(f"real: {int(got['lost'])} resamples lost, {len(seen)} warnings, ")
    sys.stdout.write(f"{int(got['at_low'])} and {int(got['at_high'])} fits at the low and high end of the grid\n")
    at = (d.rows["crossing"] != 8).to_numpy()  # noqa: PLR2004 - single departments stay out
    both = intervals({k: np.asarray(v)[None] for k, v in got.items()}, d.nd, cover.effective(d))
    ends = {k: (lo[0], hi[0]) for k, (lo, hi) in both.items() if k != PLANT}
    ends[SHOWN] = (d.labels["ic_inf"].astype(float).to_numpy(), d.labels["ic_sup"].astype(float).to_numpy())
    base = {k: np.log(ends[k][1] / ends[k][0]) for k in (SHOWN, CAUTIOUS)}
    seen_rate = d.collect(d.cells.ev) / d.py_g
    t = d.rows.join(d.labels.drop(columns=["mostrado", "dep"], errors="ignore"))
    t["model rate, corrected"] = got["point"]
    rows = []
    for name, (lo, hi) in ends.items():
        t[f"{name}: low"], t[f"{name}: high"] = lo, hi
        wide = np.log(hi / lo)
        rows.append({
            "interval": name, "groups": int(at.sum()), "median_upper_over_lower": np.median((hi / lo)[at]),
            "median_width_over_published": np.median((wide / base[SHOWN])[at]),
            "median_width_over_cautious": np.median((wide / base[CAUTIOUS])[at]),
            "observed_rate_inside_percent": 100 * ((lo <= seen_rate) & (seen_rate <= hi))[at].mean(),
            "corrected_rate_inside_percent": 100 * ((lo <= got["point"]) & (got["point"] <= hi))[at].mean(),
        })  # fmt: skip
    t[at].to_csv(HERE / "real_intervals.csv", index=False, float_format="%.7g")
    pd.DataFrame(rows).round(3).to_csv(HERE / "real_widths.csv", index=False)


if __name__ == "__main__":
    step, where = sys.argv[1], sys.argv[2]
    if step == "arm":
        scratch, setting, datasets, processes = sys.argv[3], sys.argv[5], int(sys.argv[6]), int(sys.argv[7])
        jobs = [(where, scratch, setting, FIRST + i) for i in range(0, datasets, CHUNK)]
        with ProcessPoolExecutor(processes) as pool:
            list(pool.map(chunk, jobs))
    elif step == "summary":
        summary(where, Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        real(where)
