"""Count how often each interval of `trial.py` holds the truth, apply RULE.md's words, and compute bound 1.

Usage, from the project root: .venv/bin/python docs/checks/rates-intervals/read_trial.py <step> <cells.npz> <scratch>
  summary   coverage.csv, checks.csv, choice.csv, bound_margins.csv (a fourth argument: another folder for them)
  real      real_widths.csv and real_intervals.csv, after `trial.py real`
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors

# ruff: noqa: E402 - the scripts beside this one are found after the path is set

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "rates-coverage")]
import numpy as np
import pandas as pd
import read as rd
import tails
from scipy import stats

Array = np.ndarray
SETTINGS = ("equal", "low", "high", "heavy", "alike", "closest", "rare")
SIX = SETTINGS[:6]
CAUTIOUS, T17 = "cautious interval", "departments left out, t17"
T3, TL, B = "T3, assumed tail", "TL, learned tail", "B, studentised bootstrap"
R1, R2 = "R1, map refitted, percentile", "R2, map refitted, spread"
PLANT = "planted: cautious, half as wide"
TRIED = (TL, T3, B)  # the order of the tie rule: simplest first
HERE_18, LIKE = "these 18 departments", "departments like them"
OLD = "departments like them, 4,000 draws"


def intervals(got: dict[str, Array], n_dep: int, effective: float) -> dict[str, tuple[Array, Array]]:
    """Return the ends of every interval that the saved numbers allow (datasets x groups)."""
    t, few = stats.t.ppf(0.975, n_dep - 1), stats.t.ppf(0.975, effective - 1)
    point, jack = got["point"], got["jack"]
    low, high = rd.around(point, jack, t)
    out = {
        CAUTIOUS: rd.around(point, jack, few), T17: (low, high), T3: (low, high * np.exp(got["lift3"])),
        TL: (low, high * np.exp(got["lift"])), PLANT: rd.around(point, jack, few / 2),
    }  # fmt: skip
    if "q_low" in got:
        out[B] = (point * np.exp(-got["q_high"] * jack), point * np.exp(-got["q_low"] * jack))
        out[R1] = (got["lo"], got["hi"])
        out[R2] = rd.around(point, got["sd"] * np.sqrt(n_dep / (n_dep - 1)), t)
    return out


def coverage(got: dict[str, Array], truths: dict[str, Array], main: Array, sizes: tuple[int, float]) -> pd.DataFrame:
    """Return one row per interval and truth, over the groups marked."""
    ends = intervals(got, *sizes)
    base = np.log(ends[CAUTIOUS][1] / ends[CAUTIOUS][0])[:, main]
    rows = []
    for name, (lo, hi) in ends.items():
        wide = np.log(hi / lo)[:, main]
        for what, truth in truths.items():
            true = np.broadcast_to(truth, lo.shape)[:, main]
            hit = rd.covers((lo[:, main], hi[:, main]), true)
            mean, low, high = rd.share(hit)
            by = 100 * hit.mean(axis=0)
            rows.append({
                "interval": name, "truth": what, "groups": int(main.sum()), "datasets": len(lo),
                "coverage": round(mean, 1), "mc_low": round(low, 1), "mc_high": round(high, 1),
                "lowest_group": round(by.min(), 1), "groups_under_90": round(100 * (by < 90).mean(), 1),  # noqa: PLR2004 - RULE.md
                "truth_below": round(100 * (true < lo[:, main]).mean(), 1),
                "truth_above": round(100 * (true > hi[:, main]).mean(), 1),
                "median_upper_over_lower": round(float(np.exp(np.nanmedian(wide))), 3),
                "width_over_cautious": round(float(np.nanmedian(wide / base)), 3),
                "verdict": rd.verdict(low, high, mean),
            })  # fmt: skip
    return pd.DataFrame(rows)


def choice(t: pd.DataFrame) -> pd.DataFrame:
    """Apply RULE.md's pass bar and choice to the coverage of the six deciding settings."""
    t = t[t["truth"].isin([HERE_18, LIKE])]
    rows = []
    for name in TRIED:
        own = t[(t["interval"] == name) & t["setting"].isin(SIX)]
        rare = t[(t["interval"] == name) & (t["setting"] == "rare") & (t["truth"] == LIKE)]
        calm = own[own["setting"] != "heavy"]
        rows.append({
            "interval": name, "settings": own["setting"].nunique(),
            "holds_on_average": bool((own["mc_high"] >= rd.STANDS).all()),
            "few_groups_under_90": bool((own["groups_under_90"] <= 10).all()),  # noqa: PLR2004 - one in ten, RULE.md
            "not_wider": bool((calm["width_over_cautious"] <= 1).all()),
            "lowest_coverage": own["coverage"].min(),
            "width_in_closest": own.loc[own["setting"] == "closest", "median_upper_over_lower"].iloc[0],
            "holds_in_rare": bool((rare["mc_high"] >= rd.STANDS).all()),
        })  # fmt: skip
    c = pd.DataFrame(rows)
    c["passes"] = c["holds_on_average"] & c["few_groups_under_90"] & c["not_wider"] & (c["settings"] == len(SIX))
    can = c["passes"] & ((c["interval"] != T3) | c["holds_in_rare"])
    c["chosen"] = False
    if can.any():
        near = can & (c["width_in_closest"] <= 1.02 * c.loc[can, "width_in_closest"].min())  # 2%, RULE.md
        c.loc[c.index[near][0], "chosen"] = True  # the rows stand in the order of the tie rule
    return c


def margins(gap: Array, wide: Array) -> pd.DataFrame:
    """Return bound 1: each group's shortest fixed margins over the cautious interval's log width.

    gap: log truth minus log point, settings x datasets x groups. wide: the cautious log widths, same shape.
    """
    best = np.array([tails.shortest(gap[:, :, g]) for g in range(gap.shape[2])])
    rows = []
    for s, name in enumerate(SIX):
        ratio = best.sum(axis=1) / wide[s].mean(axis=0)
        rows.append({
            "setting": name, "median_group": np.median(ratio), "lowest": ratio.min(), "highest": ratio.max(),
            "groups_over_1_percent": 100 * (ratio > 1).mean(),
            "margin_below_median": np.exp(np.median(best[:, 0])), "margin_above_median": np.exp(np.median(best[:, 1])),
        })  # fmt: skip
    return pd.DataFrame(rows).round(3)


def merge(folder: Path, name: str, kind: str) -> dict[str, Array]:
    """Return every saved chunk of a setting."""
    parts = [np.load(p) for p in plain_errors.files(folder / name, f"{kind}_*.npz")]
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0].files}


def summary(cells: str, folder: Path, to: Path) -> None:
    """Write every table from the saved datasets."""
    import cover  # noqa: PLC0415 - needs numba, which the tests on GitHub lack
    from trial import simulator  # noqa: PLC0415

    sim = simulator(cells, "equal")
    main = sim.design.rows["crossing"].to_numpy() != 8  # noqa: PLR2004 - single departments
    sizes = (sim.design.nd, cover.effective(sim.design))
    like, out, checks, gaps, wides = np.load(folder / "truth.npz"), [], [], [], []
    for name in SETTINGS:
        got, slow = merge(folder, name, "data"), merge(folder, name, "boot")

        def truths(x: dict[str, Array], name: str = name) -> dict[str, Array]:
            return {HERE_18: x["here"], LIKE: like[name], OLD: like[f"{name}_drawn"]}

        fast = coverage(got, truths(got), main, sizes)
        extra = coverage(slow, truths(slow), main, sizes)
        same = extra[extra["interval"] == CAUTIOUS].assign(interval="cautious interval, datasets of B")
        extra = pd.concat([extra[extra["interval"].isin([B, R1, R2])], same])
        out.append(pd.concat([fast, extra]).assign(setting=name))
        if not np.array_equal(got["point"][: len(slow["point"])], slow["point"], equal_nan=True):
            raise ValueError(f"{name}: the two runs are not on the same datasets")
        women = got["women"]
        checks.append({
            "setting": name, "datasets": len(women), "with_bootstrap": len(slow["lost"]),
            "failed_datasets": int(np.isnan(got["point"][:, 0]).sum()), "resamples_lost": int(np.nansum(slow["lost"])),
            "warnings": int(np.nansum(got["warnings"]) + np.nansum(slow["warnings"])),
            "women_model_interval": 100 * (np.abs(women[:, 0] - sim.beta[1]) <= 1.959964 * women[:, 1]).mean(),
            "mean_sd_dep": np.nanmean(got["sds"][:, 0]), "mean_sd_muni": np.nanmean(got["sds"][:, 1]),
            "learned_tail_3_or_4_percent": 100 * (got["nu"] <= 4).mean(),  # noqa: PLR2004
            "learned_tail_5_or_heavier_percent": 100 * (got["nu"] <= 5).mean(),  # noqa: PLR2004 - added after the reading
            "learned_tail_normal_percent": 100 * np.isinf(got["nu"]).mean(),
            "median_lift_assumed": np.exp(np.nanmedian(got["lift3"][:, main])),
            "median_lift_learned": np.exp(np.nanmedian(got["lift"][:, main])),
        })  # fmt: skip
        if name in SIX:
            lo, hi = intervals(got, *sizes)[CAUTIOUS]
            gaps.append((np.log(like[name]) - np.log(got["point"]))[:, main])
            wides.append(np.log(hi / lo)[:, main])
    t = pd.concat(out)
    t = t[(t["truth"] != OLD) | (t["setting"] == "heavy")]
    t[["setting", *[c for c in t if c != "setting"]]].to_csv(to / "coverage.csv", index=False)
    pd.DataFrame(checks).round(3).to_csv(to / "checks.csv", index=False)
    choice(t).to_csv(to / "choice.csv", index=False)
    margins(np.array(gaps), np.array(wides)).to_csv(to / "bound_margins.csv", index=False)


def real(cells: str, folder: Path) -> None:
    """Write the real groups' intervals (crossings 1 to 7) and their widths beside the published ones."""
    import cover  # noqa: PLC0415 - needs numba
    from engine import Design  # noqa: PLC0415

    d, z = Design(Path(cells)), np.load(folder / "real.npz")
    got = {k: np.asarray(z[k])[None] for k in z.files}
    at = (d.rows["crossing"] != 8).to_numpy()  # noqa: PLR2004 - single departments stay out
    ends = {k: (lo[0], hi[0]) for k, (lo, hi) in intervals(got, d.nd, cover.effective(d)).items() if k != PLANT}
    ends["published (R)"] = tuple(d.labels[k].astype(float).to_numpy() for k in ("ic_inf", "ic_sup"))  # type: ignore[assignment]
    base = np.log(ends[CAUTIOUS][1] / ends[CAUTIOUS][0])
    seen = d.collect(d.cells.ev) / d.py_g
    t = d.rows.join(d.labels.drop(columns=["mostrado", "dep"], errors="ignore"))
    t["model rate, corrected"] = got["point"][0]
    rows = []
    for name, (lo, hi) in ends.items():
        t[f"{name}: low"], t[f"{name}: high"] = lo, hi
        rows.append({
            "interval": name, "groups": int(at.sum()), "median_upper_over_lower": np.median((hi / lo)[at]),
            "median_width_over_cautious": np.median((np.log(hi / lo) / base)[at]),
            "observed_rate_inside_percent": 100 * ((lo <= seen) & (seen <= hi))[at].mean(),
            "learned_degrees_of_freedom": float(got["nu"][0]),
        })  # fmt: skip
    t[at].to_csv(HERE / "real_intervals.csv", index=False, float_format="%.7g")
    pd.DataFrame(rows).round(3).to_csv(HERE / "real_widths.csv", index=False)


if __name__ == "__main__":
    if sys.argv[1] == "summary":
        summary(sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]) if len(sys.argv) > 4 else HERE)  # noqa: PLR2004
    else:
        real(sys.argv[2], Path(sys.argv[3]))
