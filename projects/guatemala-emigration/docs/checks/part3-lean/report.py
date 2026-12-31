"""Verdicts and tables of the part3-lean check, from the refits that homes.py and munis.py saved (RULE.md).

Run from the project root: .venv/bin/python docs/checks/part3-lean/report.py SCRATCH
Writes proof.csv, verdicts.csv, numbers.csv and types.json here. No table lists a deletion or a department.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score

sys.path[:0] = [".", str(Path(__file__).parent)]
import homes
import munis
from lean import Jack, jackknife, leans, verdict

from scripts import type_ratio
from src import gmm_types as gt
from src import household_types as ht
from src import lca

HERE = Path(__file__).parent
N = 18
YEARS = (5, 6)  # 2008-2012 and 2013-2018
HIGHLANDS = (7, 9, 14)  # the three departments that the page itself lists for the "more" flags
Numbers = dict[str, float]
Condition = Callable[[Numbers], bool]
# The only household and emigrant numbers whose range over the deletions is written (RULE.md, amendment 1)
RANGES = ("log_size_part", "log_men_18_29_1", "log_men_18_29_2", "log_minors")


def flows(e: pd.DataFrame) -> Numbers:
    """Return what the sentences on listed emigrants use."""
    cells = e.pivot_table(index=["sex", "band"], columns="period", values="n", aggfunc="sum")
    area, period = e.groupby("area")["n"].sum(), e.groupby("period")["n"].sum()
    out = {"log_rural": np.log(area[2] / area[1]), "log_per_year": np.log(period[2] / period[1] * YEARS[0] / YEARS[1])}
    for p in (1, 2):
        others = cells[p].drop((1, "18-29"))
        out[f"log_men_18_29_{p}"] = np.log(cells.loc[(1, "18-29"), p] / others.max())
    young = cells.index.get_level_values("band").isin(["<15", "15-17"])
    a, b = cells[young].sum(), cells[~young].sum()
    out["log_minors"] = np.log((a[2] / a[1]) / (b[2] / b[1]))
    top = (cells[2] / cells[1]).nlargest(2).index
    out["two_youngest_first"] = float(set(top) == {(1, "<15"), (2, "<15")})
    return {k: float(v) for k, v in out.items()}


def flags(out: int | None) -> Numbers:
    """Return the share of the "more" flags of the gap map that sits in the three departments the page lists."""
    g = pd.read_csv("reports/gap_map.csv")
    g = g[(g["marca"] == "mas") & (g["departamento"] != out)]
    return {"more": float(len(g)), "west": float(g["departamento"].isin(HIGHLANDS).mean())}


class Sets:
    """The full numbers and the 18 left-out ones of one version."""

    def __init__(self, full: Numbers, left: list[Numbers]) -> None:
        """Keep them; there must be 18."""
        if len(left) != N:
            raise ValueError(f"{len(left)} deletions, not {N}")
        self.full, self.left = full, left

    def jack(self, key: str) -> Jack:
        """Return the jackknife of one number."""
        return jackknife(self.full[key], np.array([d[key] for d in self.left]))

    def holds(self, test: Condition) -> list[bool]:
        """Return whether the condition is true in each deletion."""
        return [bool(test(d)) for d in self.left]


def above(*keys: str) -> Condition:
    """Condition: every number over 0."""
    return lambda d: all(d[k] > 0 for k in keys)


def below(*keys: str) -> Condition:
    """Condition: every number under 0."""
    return lambda d: all(d[k] < 0 for k in keys)


def line(name: str, key: str, s: Sets, kind: str, show: Callable[[float], float]) -> dict[str, Any]:
    """Return one row of numbers.csv: full value, range over the deletions, interval."""
    j, left = s.jack(key), [show(d[key]) for d in s.left]
    ends = (
        (np.nan, np.nan) if key in ("ari_two", "agreement") else (show(j.low), show(j.high))
    )  # no interval of an index
    low, high = (min(left), max(left)) if kind in munis.SEARCHES or key in RANGES else (np.nan, np.nan)
    return {
        "sentence": name,
        "number": key,
        "count": kind,
        "full": show(j.full),
        "left_out_min": low,
        "left_out_max": high,
        "ic_inf": ends[0],
        "ic_sup": ends[1],
    }


def judge(  # noqa: PLR0913 - the parts of one verdict
    name: str, s: Sets, test: Condition, keys: tuple[str, ...], back: tuple[Sets, ...] = (), null: float = 0.0
) -> dict[str, Any]:
    """Judge a sentence whose B asks that every interval of `keys` leaves `null` out; `back`: without the add-back."""
    a = s.holds(test)
    b = all(s.jack(k).excludes(null) for k in keys) if keys else None
    c = all(test(v.full) and all(v.jack(k).excludes(null) for k in keys) for v in back) if back else None
    top = max((s.jack(k).top_share for k in keys), default=0.0)
    return row(name, test(s.full), a, b, c, top)


def row(  # noqa: PLR0913 - the parts of one verdict
    name: str, shown: bool, a: list[bool], b: bool | None, c: bool | None, top: float
) -> dict[str, Any]:
    """Return one row of verdicts.csv."""
    return {
        "sentence": name,
        "shown_in_full": shown,
        "deletions_that_keep_it": sum(a),
        "A": all(a),
        "B": b,
        "C": c,
        "leans_on_one_department": leans(a, top),
        "verdict": verdict(shown, all(a), b, c),
    }


def load(scratch: Path) -> dict[str, Any]:
    """Read every saved refit."""

    def refit(kind: str, version: str, i: int) -> dict[str, Any]:
        out: dict[str, Any] = json.loads((scratch / "homes" / f"{kind}-{version}-{i:03d}.json").read_text())
        return out

    out: dict[str, Any] = {}
    for v in ("reb", "stay"):
        got = [refit("refit", v, i) for i in range(N + 1)]
        out[f"{v}_ari"] = [g["ari"] for g in got]
        for how in ("refitted", "kept"):
            out[f"{v}_{how}"] = Sets(got[0][how], [g[how] for g in got[1:]])
        out[f"{v}_draws"] = pd.read_parquet(scratch / "homes" / f"draws-{v}.parquet")
    out["rules"] = [refit("rule", "reb", i) for i in range(N + 1)]
    out["rule_stay"] = refit("rule", "stay", 0)
    out["boot_ari"] = [refit("bootstrap", "reb", b + 1)["ari"] for b in range(homes.RESAMPLES)]
    out["published_lookalikes"] = published_lookalikes(scratch)
    out["five_or_more"] = five_or_more(scratch)
    e = pd.read_parquet(scratch / "emigrants.parquet")
    codes = sorted(e["dep"].unique())
    out["flows"] = Sets(flows(e), [flows(e[e["dep"] != d]) for d in codes])
    out["flags"] = Sets(flags(None), [flags(d) for d in codes])
    out["cells"] = e
    for s in munis.SEARCHES:
        out[s] = [munis.collect(scratch, s, i) for i in range(-1, N)]
    out["other_split"] = other_split(out)
    return out


def other_split(r: dict[str, Any]) -> dict[str, int]:
    """Count the deletions of each search whose types agree (ARI at least 0.8) with the full data's other split."""
    out = {}
    for search, other in (("published", "longer"), ("longer", "published")):
        where = dict(zip(r[other][0]["munis"], r[other][0]["labels"], strict=True))
        out[search] = sum(
            adjusted_rand_score([where[m] for m in g["munis"]], g["labels"]) >= gt.ARI_MIN for g in r[search][1:]
        )
    return out


def published_lookalikes(scratch: Path) -> float:
    """Return the look-alikes counted with the published fit: its seed, its 20 starts and its stop rule."""
    h = homes.Homes(pd.read_parquet(scratch / "homes.parquet"), "reb")
    c = h.counts(np.ones(len(h.codes)))
    best = lca.fit(ht.X, c, ht.LEVELS, homes.K, np.random.default_rng(gt.child_seed(3, 2, len(gt.KS))), gt.N_INIT)
    post = lca.posterior(ht.X, best["pi"], best["theta"])
    raw = post.argmax(axis=1)
    big = next(i for i in range(homes.K) if matched_to_big(raw == i, c))
    return float((h.sums["n"] - h.sums["u"]).sum(axis=0) @ post[:, big])


def five_or_more(scratch: Path) -> float:
    """Return the share of type 3's households with 5 or more people in 2008, emigrants put back, published types."""
    counts = homes.Homes(pd.read_parquet(scratch / "homes.parquet"), "reb").counts(np.ones(N))
    big = np.where(homes.published_types() == homes.BIG - 1, counts, 0.0)
    size = ht.X[:, ht.INDICATORS.index("size_b")]
    return float(big[size >= ht.CODES["size_b"].index("5-6")].sum() / big.sum())


def published_interval(two: dict[str, Any]) -> list[float]:
    """Return the interval of the ratio of two types as published: scripts/type_ratio.py's draws of departments."""
    f = pd.read_csv("data/derived/target_2018_dev.csv").merge(
        pd.DataFrame({"muni_2002": two["munis"], "type": two["labels"]}), on="muni_2002", validate="one_to_one"
    )
    f["dep"] = f["muni_2002"] // 100
    wide = f.pivot_table(
        index="dep", columns="type", values=["hogares_emig_2008_2018", "hogares"], aggfunc="sum", fill_value=0
    )
    rng = np.random.default_rng(np.random.SeedSequence(type_ratio.SEED, spawn_key=(type_ratio.STREAM,)))
    draws = type_ratio.ratio(
        wide["hogares_emig_2008_2018"].to_numpy(float),
        wide["hogares"].to_numpy(float),
        rng.integers(0, N, (type_ratio.DRAWS, N)),
    )
    return [float(v) for v in np.quantile(draws, [0.025, 0.975])]


def matched_to_big(mine: np.ndarray, counts: np.ndarray) -> bool:
    """Tell whether a class of patterns shares most of its households with the published type 3."""
    return bool(counts[mine & (homes.published_types() == homes.BIG - 1)].sum() > counts[mine].sum() / 2)


def proof(r: dict[str, Any]) -> pd.DataFrame:
    """Compare the published numbers with this check's, at the printed decimals."""
    k, st, f = r["reb_kept"].full, r["stay_kept"].full, r["flows"].full
    p, q = r["published"][0], r["longer"][0]
    e = r["cells"]
    sec = pd.read_csv("reports/tipos_hogares/escolaridad.csv").set_index("tipo")["escolaridad_3"]
    schooling = 100 * (sec[3] - sec[2])
    first, better, three = published_interval(p), published_interval(q), r["rules"][0]
    last = three["trail"][-1]
    under_15 = e[e["band"] == "<15"].pivot_table(index="sex", columns="period", values="n", aggfunc="sum")
    pairs = [
        ("S2", "ratio, published types", 2.11, p["ratio"], 2),
        ("S4", "ratio, longer search", 2.28, q["ratio"], 2),
        ("S2", "share, type 1 (%)", 2.87, 100 * p["shares"][0], 2),
        ("S2", "share, type 2 (%)", 6.03, 100 * p["shares"][1], 2),
        ("S1", "median agreement, two published types", 0.84, p["ari_two"], 2),
        ("S4", "median agreement, better split", 0.28, q["ari_two"], 2),
        ("S3", "95% interval of the ratio, published types, low", 0.91, first[0], 2),
        ("S3", "95% interval of the ratio, published types, high", 3.61, first[1], 2),
        ("S3", "95% interval of the ratio, longer search, low", 0.98, better[0], 2),
        ("S3", "95% interval of the ratio, longer search, high", 3.74, better[1], 2),
        ("S5", "earlier emigration, type 1 (%)", 6.21, p["earlier"][0], 2),
        ("S5", "earlier emigration, type 2 (%)", 6.26, p["earlier"][1], 2),
        ("S6", "agreement of the two best splits", 0.59, q["full_covariance_ari"], 2),
        ("S7", "flags more", 15, r["flags"].full["more"], 0),
        ("S8", "number of types the rule picks", 3, three["k"], 0),
        ("S8", "median agreement of 200 refits, three types", 0.996, last["ari"], 3),
        ("S8", "smallest type, households", 464_597, last["smallest"], 0),
        ("S9", "type 3's share (%)", 7.25, 100 * k["share_3"], 2),
        ("S9", "ratio to all", 1.89, np.exp(k["log_big_all"]), 2),
        ("S10", "type 1's share, next to type 3 (%)", 2.7, 100 * k["share_1"], 1),
        ("S10", "type 2's share, next to type 3 (%)", 3.8, 100 * k["share_2"], 1),
        ("S11", "type 3's share without the add-back (%)", 3.95, 100 * st["share_3"], 2),
        ("S12", "type 2's share without the add-back (%)", 4.71, 100 * st["share_2"], 2),
        ("S13", "type 3's households with 5 or more people (%)", 99, 100 * r["five_or_more"], 0),
        ("S14", "departments where type 3 is above", 18, k["departments_above"], 0),
        ("S15", "rural share, type 3 less all (points)", 19.8, 100 * k["rural_gap"], 1),
        ("S15", "Education index, type 3 less all", -1.05, k["education_gap"], 2),
        ("S16", "earth floor, less the next type (points)", 18.8, 100 * k["piso_tierra_gap"], 1),
        ("S16", "remittances, less the next type (points)", 2.1, 100 * k["remesas_gap"], 1),
        ("S17", "secondary schooling, less the next type (points)", schooling, 100 * k["secondary_gap"], 1),
        ("S18", "look-alikes, the published fit", 449_116, r["published_lookalikes"], 0),
        ("S19", "without an emigrant (%)", 90, 100 * k["without_emigrant"], 0),
        ("S20", "men 18-29, 2013-2018", 42_091, e[(e.sex == 1) & (e.band == "18-29") & (e.period == 2)].n.sum(), 0),  # noqa: PLR2004
        ("S21", "per-year ratio", 2.29, np.exp(f["log_per_year"]), 2),
        ("S22", "rise among boys under 15 (times)", 6.3, under_15.loc[1, 2] / under_15.loc[1, 1], 1),
        ("S22", "rise among girls under 15 (times)", 8.3, under_15.loc[2, 2] / under_15.loc[2, 1], 1),
        ("S23", "rural over urban", 91_797 / 58_481, np.exp(f["log_rural"]), 2),
    ]
    rows = [
        {"sentence": s, "number": n, "published": round(a, d), "here": round(float(b), d)} for s, n, a, b, d in pairs
    ]
    return pd.DataFrame(rows).assign(comes_back=lambda t: np.isclose(t["published"], t["here"], atol=1e-9))


def municipal(r: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Judge S1 to S7."""
    out, numbers, sets = [], [], {}
    for s in munis.SEARCHES:
        g = r[s]
        every = [
            {
                "log_ratio": float(np.log(d["ratio"])),
                "earlier_gap": d["earlier"][1] - d["earlier"][0],
                "ari_two": d["ari_two"],
                "agreement": d["agreement"],
                "covers_1": float(d["bootstrap"][0] <= 1 <= d["bootstrap"][1]),
                "unstable": float(not d["stable"]),
            }
            for d in g
        ]
        sets[s] = Sets(every[0], every[1:])
        numbers += [
            line("S2" if s == "published" else "S4", "log_ratio", sets[s], s, lambda v: float(np.exp(v))),
            line("S2" if s == "published" else "S4", "agreement", sets[s], s, float),
            line("S5", "earlier_gap", sets[s], s, float),
            line("S1" if s == "published" else "S4", "ari_two", sets[s], s, float),
        ]
    a, b = sets["published"], sets["longer"]
    both = [x and y for x, y in zip(a.holds(above("unstable")), b.holds(above("unstable")), strict=True)]
    out.append(row("S1", bool(a.full["unstable"] and b.full["unstable"]), both, None, None, 0.0))
    out.append(judge("S2", a, above("log_ratio"), ("log_ratio",)))
    cover = [x and y for x, y in zip(a.holds(above("covers_1")), b.holds(above("covers_1")), strict=True)]
    shown = all(v.full["covers_1"] and not v.jack("log_ratio").excludes(0) for v in (a, b))
    out.append(row("S3", shown, cover, shown, None, 0.0))
    out.append(judge("S4", b, lambda d: d["ari_two"] < 0.8 and d["log_ratio"] > 0, ("log_ratio",)))  # noqa: PLR2004
    j = a.jack("earlier_gap")
    near: Condition = lambda d: abs(d["earlier_gap"]) < 1  # noqa: E731
    out.append(row("S5", near(a.full), a.holds(near), j.low > -1 and j.high < 1, None, j.top_share))
    apart = [g["full_covariance_ari"] < 0.8 for g in r["longer"]]  # noqa: PLR2004
    out.append(row("S6", apart[0], apart[1:], None, None, 0.0))
    out.append(judge("S7", r["flags"], lambda d: d["west"] > 0.5, ()))  # noqa: PLR2004
    return out, numbers


def household(r: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Judge S8 to S19."""
    s, kept, back = r["reb_refitted"], r["stay_kept"], r["stay_refitted"]
    c = (kept, back)
    three = [
        g["k"] == homes.K and g["stable"] and ari >= 0.8  # noqa: PLR2004
        for g, ari in zip(r["rules"], r["reb_ari"], strict=True)
    ]
    alone = r["rule_stay"]
    same = alone["k"] == homes.K and alone["stable"] and r["stay_ari"][0] >= 0.8  # noqa: PLR2004
    out = [row("S8", three[0], three[1:], float(np.median(r["boot_ari"])) >= 0.8, same, 0.0)]  # noqa: PLR2004
    twice: Condition = lambda d: min(d["log_big_all"], d["log_big_others"]) >= np.log(1.5)  # noqa: E731
    out.append(judge("S9", s, twice, ("log_big_all", "log_big_others"), c))
    out.append(judge("S10", s, above("log_big_next"), ("log_big_next",), c))
    # S11: type 3 without the add-back beside the share of all households, which the add-back does not change
    gone: Condition = lambda d: np.log(0.8) < d["log_big_all"] < np.log(1.25)  # noqa: E731
    j = kept.jack("log_big_all")
    again = gone(back.full) and not back.jack("log_big_all").excludes(0)
    out.append(row("S11", gone(kept.full), kept.holds(gone), not j.excludes(0), again, j.top_share))
    j = kept.jack("log_second_next")
    again = back.full["log_second_next"] > 0 and back.jack("log_second_next").excludes(0)
    first = above("log_second_next")
    out.append(row("S12", first(kept.full), kept.holds(first), j.excludes(0), again, j.top_share))
    out.append(judge("S13", s, below("log_size_part"), ("log_size_part",), c))
    inside = [d["departments_above"] == N - 1 for d in s.left]
    out.append(
        row("S14", s.full["departments_above"] == N, inside, None, all(v.full["departments_above"] == N for v in c), 0)
    )
    label: Condition = lambda d: d["rural_gap"] > 0 > d["education_gap"]  # noqa: E731
    out.append(judge("S15", s, label, ("rural_gap", "education_gap"), c))
    more, less = ("piso_tierra_gap", "cocina_lena_gap", "remesas_gap"), ("refrigeradora_gap", "internet_gap")
    goods: Condition = lambda d: above(*more)(d) and below(*less)(d)  # noqa: E731
    out.append(judge("S16", s, goods, (*more, *less), c))
    out.append(judge("S17", s, below("secondary_gap"), ("secondary_gap",), c))
    alike: Condition = lambda d: abs(d["lookalikes_per_100"] / s.full["lookalikes_per_100"] - 1) < 0.1  # noqa: E731, PLR2004
    j = s.jack("lookalikes_per_100")
    out.append(row("S18", True, s.holds(alike), None, all(alike(v.full) for v in c), j.top_share))
    none: Condition = lambda d: abs(d["without_emigrant"] - s.full["without_emigrant"]) < 0.03  # noqa: E731, PLR2004
    j = s.jack("without_emigrant")
    tight = max(j.high - j.full, j.full - j.low) < 0.05  # noqa: PLR2004
    out.append(row("S19", True, s.holds(none), tight, all(none(v.full) for v in c), j.top_share))
    numbers = []
    names = {
        "S9": ["log_big_all", "log_big_others", "share_3"],
        "S10": ["log_big_next"],
        "S12": ["log_second_next"],
        "S13": ["log_person", "log_size_part"],
        "S15": ["rural_gap", "education_gap"],
        "S16": [*more, *less],
        "S17": ["secondary_gap"],
        "S18": ["lookalikes_per_100"],
        "S19": ["without_emigrant"],
    }
    for name, keys in names.items():
        for key in keys:
            show = (lambda v: float(np.exp(v))) if key.startswith("log") else float
            for kind, v, d in (
                ("main", s, r["reb_draws"]),
                ("no add-back, types kept", kept, r["stay_draws"]),
                ("no add-back, types refitted", back, None),
            ):
                low, high = (np.nan, np.nan) if d is None else np.quantile(d[key], [0.025, 0.975])
                numbers.append(line(name, key, v, kind, show) | {"boot_inf": show(low), "boot_sup": show(high)})
    return out, numbers


def leaving(r: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Judge S20 to S23."""
    s = r["flows"]
    men = ("log_men_18_29_1", "log_men_18_29_2")
    fast: Condition = lambda d: d["log_per_year"] > np.log(1.5)  # noqa: E731
    steep: Condition = lambda d: d["log_minors"] > 0 and d["two_youngest_first"] == 1  # noqa: E731
    out = [
        judge("S20", s, above(*men), men),
        judge("S21", s, fast, ("log_per_year",)),
        judge("S22", s, steep, ("log_minors",)),
        judge("S23", s, above("log_rural"), ("log_rural",)),
    ]
    names = {"S20": men, "S21": ("log_per_year",), "S22": ("log_minors",), "S23": ("log_rural",)}
    return out, [line(n, k, s, "listed emigrants", lambda v: float(np.exp(v))) for n, ks in names.items() for k in ks]


def main() -> None:
    """Write the tables."""
    r = load(Path(sys.argv[1]).expanduser())
    back = proof(r)
    back.to_csv(HERE / "proof.csv", index=False)
    parts = [f(r) for f in (municipal, household, leaving)]
    verdicts = pd.DataFrame([v for p in parts for v in p[0]])
    lost = set(back.loc[~back["comes_back"], "sentence"])
    verdicts.loc[verdicts["sentence"].isin(lost), "verdict"] = "does not hold"
    verdicts = verdicts[["sentence", "shown_in_full", "verdict"]]  # the verdict only (RULE.md, amendment 2)
    verdicts.to_csv(HERE / "verdicts.csv", index=False)
    pd.DataFrame([n for p in parts for n in p[1]]).round(3).to_csv(HERE / "numbers.csv", index=False)
    aris = {"reb": r["reb_ari"], "stay": r["stay_ari"]}
    rule = {
        "household_types_chosen": sorted({g["k"] for g in r["rules"]}),
        "deletions_with_three_stable": sum(g["k"] == homes.K and g["stable"] for g in r["rules"][1:]),
        "without_add_back": {
            "k": r["rule_stay"]["k"],
            "stable": r["rule_stay"]["stable"],
            "ari": round(aris["stay"][0], 3),
        },
        "ari_left_out_min": round(min(aris["reb"][1:]), 3),
        "ari_departments_resampled": [round(float(q), 3) for q in np.quantile(r["boot_ari"], [0.025, 0.5, 0.975])],
        "departments_above_without_add_back": [
            int(r[f"stay_{h}"].full["departments_above"]) for h in ("kept", "refitted")
        ],
        "municipal": {
            s: {
                "deletions_not_stable": sum(not g["stable"] for g in r[s][1:]),
                "agreement_with_full_types": [round(f(g["agreement"] for g in r[s][1:]), 2) for f in (min, max)],
                "deletions_agreement_0.8": sum(g["agreement"] >= 0.8 for g in r[s][1:]),  # noqa: PLR2004
                "deletions_bootstrap_covers_1": sum(g["bootstrap"][0] <= 1 <= g["bootstrap"][1] for g in r[s][1:]),
                **({"deletions_on_the_other_split": r["other_split"][s]} if s == "longer" else {}),
                "deletions_two_types_0.8": sum(g["ari_two"] >= 0.8 for g in r[s][1:]),  # noqa: PLR2004
                "names_differ": sum(not g["same_names"] for g in r[s][1:]),
            }
            for s in munis.SEARCHES
        },
        "deletions_both_searches_cover_1": sum(
            all(g["bootstrap"][0] <= 1 <= g["bootstrap"][1] for g in pair)
            for pair in zip(r["published"][1:], r["longer"][1:], strict=True)
        ),
    }
    (HERE / "types.json").write_text(json.dumps(rule, indent=1) + "\n", encoding="utf-8")
    sys.stdout.write(back.to_string() + "\n" + verdicts.to_string() + "\n" + json.dumps(rule, indent=1) + "\n")


if __name__ == "__main__":
    main()
