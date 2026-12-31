"""The committee check (RULE.md): what of a hostile review holds. Exploratory, computed after.

Run from the project root: .venv/bin/python docs/checks/committee/run.py PART
PART is check, second, undercount, chance, moran, history or conditions. The simulation is in simulate.py. `check`
needs R, `second` needs numba, and `history` needs the municipal table that stays outside the repository.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import subprocess
import time
from itertools import combinations, permutations, product

import common as c
import numpy as np
import pandas as pd

GAPS = (0.0, 0.02, 0.03, 0.08)
BAR, SEEN = 0.5, 0.79
SIZES = (29, 20, 8, 8)  # municipalities of the 4 test departments
SHUFFLES = 999
ALL = ["Identity__maya", "Identity__idioma_maya", "Age", "Education", "Farm", "Labour", "Housing", "Services"]
SETS: dict[str, list[str]] = {
    "as published": [],
    "farm work": ["Farm"],
    "age index": ["Age"],
    "both Maya variables": ALL[:2],
    "all other conditions": ALL,
}


def with_extra(extra: list[str]) -> list[str]:
    """Return the urban model's terms, then the extra conditions and their department means."""
    return [*c.theme_terms("Urban", []), *extra, *("m_" + e for e in extra)]


def undercount() -> None:
    """Part a: the urban share when more urban places record fewer of their emigrant households."""
    f, terms = c.frame(), c.theme_terms("Urban", [])
    others = pd.read_csv("docs/checks/interval-coverage/recommended_intervals.csv")
    others = others.loc[others["termino"] != c.URBAN, "p"].to_numpy()
    published = pd.read_csv("reports/part2_models.csv")
    published = published[~published["modelo"].str.endswith("_directo")]
    stable = published[published["termino"] != c.URBAN]
    normal = 2 * c.stats.norm.sf((stable["estimado"] / stable["ee"]).abs())
    jack = pd.read_csv("docs/checks/cluster-intervals/part2_departments.csv")
    jack = jack.loc[jack["termino"] != c.URBAN, "p_jack"].to_numpy()
    rest = {"published kind": normal, "departments left out": jack, "slope may differ": others}
    rows = []
    for gap, base in [(g, b) for g in GAPS for b in ("grows", "fixed") if g or b == "grows"]:
        found, size = corrected(f, gap, base)
        fits = c.settled(c.plain(f, terms, found, size)), c.settled(c.slope(f, terms, found, size))
        views = {
            "published kind": c.interval(fits[0].b[1], fits[0].se[1], c.Z),
            "departments left out": c.jackknife(f, terms, found, size),
            "slope may differ": c.interval(fits[1].b[1], fits[1].se[1], c.T17),
        }
        for view, r in views.items():
            rows.append(
                {"gap": gap, "base": base, "interval": view, **r, "holm": c.holm(np.array([r["p"], *rest[view]]))[0]}
            )
    t = pd.DataFrame(rows)
    sd = f["urban_points"].std(ddof=0)
    first = t[(t["gap"] == 0)].set_index("interval")
    t["hi_by_hand"] = [
        first.loc[v, "ic_sup"] - np.log(1 - g) * sd / 20 for v, g in zip(t["interval"], t["gap"], strict=True)
    ]
    for col in ("estimado", "ic_inf", "ic_sup"):
        t[f"odds_20_{col}"] = np.exp(t[col] * 20 / sd)
    c.save("undercount.csv", t)
    c.note(
        "smallest_gap_that_reaches_0",
        {v: round(1 - float(np.exp(r["ic_sup"] * 20 / sd)), 4) for v, r in first.iterrows()},
    )


def gains() -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray]:
    """Return each richer model's gain over (b) and its error, per municipality in points, and the departments."""
    p = pd.read_csv("reports/prediccion/predicciones.csv")
    t = (
        pd.read_csv("data/derived/dataset_dev.csv").set_index("muni_2002").loc[p["muni_2002"]]
    )
    p["miss"] = 100 * (p["pred"] - (t["hogares_emig_2008_2018"] / t["hogares"]).to_numpy()).abs()
    miss = p.pivot(index=["departamento", "muni_2002"], columns="modelo", values="miss")
    return miss.rsub(miss["b"], axis=0).drop(columns="b"), miss, miss.index.get_level_values(0).to_numpy()


def without_gain(gain: pd.DataFrame, miss: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Return the gains as published and with no model better than (b), three ways."""
    mean = gain.mean()
    scaled = miss.mul(miss["b"].mean() / miss.mean()).drop(columns="b")
    return {
        "as published": gain,
        "mean gain subtracted": gain - mean,
        "errors scaled": scaled.rsub(miss["b"], axis=0),
        "only gains above 0 subtracted": gain - mean.clip(lower=0),
    }


def chance() -> None:
    """Part b: how often any model reaches the bar on 4 of the 18 departments."""
    gain, miss, g = gains()
    published = pd.read_csv("reports/prediccion/comparacion.csv").set_index("modelo")["mejora_vs_b"]
    if not (gain.mean().round(2) == published[gain.columns]).all():
        raise ValueError("the published gains do not come back")
    choice = np.array(list(combinations(range(18), 4)))
    orders = np.array(sorted(set(permutations(SIZES))))
    signs = np.array(list(product((1, -1), repeat=4)))
    rows = []
    versions = {**without_gain(gain, miss), "sign flipped by department": gain}
    for way, t in versions.items():
        total, size = t.groupby(g).sum().to_numpy(), pd.Series(g).groupby(g).size().to_numpy()
        flip = signs if way.startswith("sign") else signs[:1]
        for sizes in ("their own", "of the real 4"):
            if sizes == "their own":
                share = size[choice] / size[choice].sum(axis=1, keepdims=True)
                w = share[:, None, None, :] * flip[None, :, None, :]
            else:
                w = np.broadcast_to(
                    (orders / orders.sum(axis=1, keepdims=True))[None, None] * flip[None, :, None, :],
                    (len(choice), len(flip), len(orders), 4),
                )
            means = (total / size[:, None])[choice]
            got = np.einsum("csok,ckm->csom", w, means).reshape(-1, t.shape[1])
            for models in ("all 5", "without (a)"):
                keep = [i for i, m in enumerate(t.columns) if models == "all 5" or m != "a"]
                best = got[:, keep].max(axis=1)
                boost = got[:, list(t.columns).index("d")]
                rows.append(
                    {
                        "way": way,
                        "sizes": sizes,
                        "models": models,
                        "cases": len(best),
                        "questioned": round((best >= BAR).mean(), 2),
                        "best_at_0.79": round((best >= SEEN).mean(), 2),
                        "boosting_at_0.5": round((boost >= BAR).mean(), 2),
                        "boosting_at_0.79": round((boost >= SEEN).mean(), 2),
                    }
                )
    c.save("chance.csv", pd.DataFrame(rows))


def moran() -> None:
    """Part c, first half: how patchy each condition is inside departments."""
    f = c.frame()
    g = f["departamento"].to_numpy()
    rng = np.random.default_rng([20261228, 3])
    rows = []
    for name in c.GRAPHS:
        a = c.graph(f, name)
        for links, m in (("all", a), ("inside departments", a * c.fitter.same(g))):
            for v in (c.URBAN, c.SCHOOL, c.BORDER):
                x = c.within(f[v].to_numpy(), g)
                mixed = np.column_stack([pd.Series(x).groupby(g).transform(rng.permutation) for _ in range(SHUFFLES)])
                null = c.moran(mixed, m)
                got = float(c.moran(x[:, None], m)[0])
                rows.append(
                    {
                        "graph": name,
                        "links": links,
                        "condition": v,
                        "moran": got,
                        "shuffled_mean": null.mean(),
                        "p": (1 + (null >= got).sum()) / (SHUFFLES + 1),
                    }
                )
    c.save("moran.csv", pd.DataFrame(rows))


def history() -> None:
    """Part d: three associations with the municipality's own 2002-2007 record held fixed."""
    f = c.frame()
    t = pd.read_csv(Path.home() / "gtm-work" / "municipal-history" / "municipal_history.csv").set_index("muni_2002")
    t = t.loc[f["muni_2002"]]
    if not ((t["n"].to_numpy() == f["n"].to_numpy()).all() and (t["late"].to_numpy() == f["y"].to_numpy()).all()):
        raise ValueError("the table does not hold the study's counts")
    h = np.log((t["early"].to_numpy() + 0.5) / (t["n"].to_numpy() - t["early"].to_numpy() + 0.5))
    f["h"] = (h - h.mean()) / h.std()
    f["m_h"] = f.groupby("departamento")["h"].transform("mean")
    old = pd.read_csv("docs/checks/municipal-history/associations.csv").query("version == 'any'").set_index("termino")
    rows = []
    for theme, v in (("Urban", c.URBAN), ("Education", c.SCHOOL), ("Geography", c.BORDER)):
        terms = [v, *(u for u in c.theme_terms(theme, []) if u != v)]
        rows.append({"condition": v, "version": "as published", **c.jackknife(f, terms)})
        rows.append({"condition": v, "version": "with history", **c.jackknife(f, [*terms, "h", "m_h"])})
        if c.EARLIER in terms:
            less = c.settled(c.plain(f, [u for u in terms if u != c.EARLIER]))
            rows.append({"condition": v, "version": "without earlier emigration", "estimado": less.b[1]})
    out = pd.DataFrame(rows)
    mine = out["version"] == "with history"
    three = old.drop(index=out.loc[mine, "condition"]).loc[lambda d: ~d["modelo"].duplicated(), "p"]
    out.loc[mine, "holm"] = c.holm(np.concatenate([out.loc[mine, "p"], three]))[:3]
    c.save("history.csv", out)


def conditions() -> None:
    """Part e: the urban share with other conditions held fixed too."""
    f = c.frame()
    rows = []
    for name, extra in SETS.items():
        terms = with_extra(extra)
        for view, fitted in (
            ("published kind", c.settled(c.plain(f, terms))),
            ("slope may differ", c.settled(c.slope(f, terms))),
        ):
            rows.append(
                {
                    "added": name,
                    "interval": view,
                    **c.interval(fitted.b[1], fitted.se[1], c.Z if view == "published kind" else c.T17),
                }
            )
        rows.append({"added": name, "interval": "departments left out", **c.jackknife(f, terms)})
    c.save("conditions.csv", pd.DataFrame(rows))


def in_r(f: pd.DataFrame, terms: list[str], graph: str) -> tuple[float, float, float]:
    """Return mgcv's estimate, standard error and seconds for the first term of a spatial fit (src/spatial.R)."""
    tmp = c.PARTS / "check"
    tmp.mkdir(parents=True, exist_ok=True)
    f.to_csv(tmp / "d.csv", index=False)
    start = time.time()
    done = subprocess.run(
        [
            "Rscript",
            "src/spatial.R",
            "sens",
            str(tmp / "d.csv"),
            c.GRAPHS[graph],
            str(tmp / "o.csv"),
            ",".join(terms),
            "x",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    if done.stderr.strip():
        print("R said:", done.stderr.strip())
    r = pd.read_csv(tmp / "o.csv").iloc[0]
    return float(r["estimado"]), float(r["ee"]), time.time() - start


def corrected(f: pd.DataFrame, gap: float, base: str = "grows") -> tuple[np.ndarray, np.ndarray]:
    """Return emigrant households and base if each 20 points of urban share cost a share `gap` of the records."""
    y, n = f["y"].to_numpy(float), f["n"].to_numpy(float)
    found = y / (1 - gap) ** (f["urban_points"].to_numpy() / 20)
    return found, n + found - y if base == "grows" else n


def second() -> None:
    """Fit the new models of parts a and e again with the study's own fast fitter, from another start."""
    sys.path.insert(0, "docs/checks/interval-coverage")
    sys.modules.pop("fitter")
    from fitter import fit as other

    f = c.frame().sort_values("departamento", kind="stable").reset_index(drop=True)
    g = f["departamento"].to_numpy()
    start = np.append(np.flatnonzero(np.diff(g, prepend=-1)), len(g))
    urban = c.theme_terms("Urban", [])
    models = {f"gap {x:.0%}": (urban, *corrected(f, x)) for x in GAPS[1:]}
    models |= {f"with {k}": (with_extra(v), *corrected(f, 0.0)) for k, v in SETS.items() if v}
    rows = []
    for name, (terms, y, n) in models.items():
        x = c.design(f, terms)
        for view, mine in (
            ("plain", c.settled(c.plain(f, terms, y, n))),
            ("slope", c.settled(c.slope(f, terms, y, n))),
        ):
            t0 = np.log([0.5, 0.5, 0.4][: len(mine.sd)])
            b, _, logs, _, ok = other(x, f[terms[0]].to_numpy(float), start, y, n, t0)
            order = [1, 0, 2][: len(mine.sd)]  # that fitter puts the municipality first
            for part, a, z in zip(("dep", "muni", "slope"), mine.sd, np.exp(logs)[order], strict=False):
                rows.append(
                    {
                        "model": name,
                        "form": view,
                        "component": part,
                        "sd": a,
                        "sd_second": z,
                        "estimado": mine.b[1],
                        "estimate_second": b[1],
                        "settled": ok,
                    }
                )
    c.save("second_fitter.csv", pd.DataFrame(rows))


def check() -> None:
    """Compare the fitter with the published fits, and with mgcv on 3 simulated datasets."""
    from simulate import draw, world

    f, terms = c.frame(), c.theme_terms("Urban", [])
    smooth = {g: c.fitter.neighbour(c.graph(f, g)) for g in c.GRAPHS}
    slopes = pd.read_csv("docs/checks/cluster-intervals/part2_departments.csv").set_index("termino").loc[c.URBAN]
    rows = []

    def add(what: str, r: c.fitter.Fit, b: float, se: float, seconds: float = np.nan) -> None:
        rows.append(
            {
                "fit": what,
                "estimate": r.b[1],
                "se": r.se[1],
                "mgcv_estimate": b,
                "mgcv_se": se,
                "largest_difference": max(abs(r.b[1] - b), abs(r.se[1] - se)),
                "mgcv_seconds": seconds,
            }
        )

    p = pd.read_csv("reports/part2_models.csv").set_index("modelo").loc["Urban"]
    add("plain, published", c.settled(c.plain(f, terms)), p["estimado"], p["ee"])
    add("random slope, published", c.settled(c.slope(f, terms)), slopes["pendiente_aleatoria"], slopes["ee_pa"])
    for g, folder in (("delaunay", "espacial"), ("knn5", "espacial_knn5")):
        s = pd.read_csv(f"reports/{folder}/sensibilidad_espacial.csv").query("modelo == 'Urban'").set_index("termino")
        add(f"spatial {g}, published", c.settled(c.spatial(f, terms, smooth[g])), *s.loc[c.URBAN, ["estimado", "ee"]])
    for w in (1, 2, 5):
        d = f.assign(y=draw(world(f, w), np.random.default_rng([20261228, 99, w])))
        b, se, seconds = in_r(d, terms, "delaunay")
        add(f"spatial delaunay, simulated in world {w}", c.spatial(d, terms, smooth["delaunay"]), b, se, seconds)
    c.save("fitter_check.csv", pd.DataFrame(rows), 6)
    if max(r["largest_difference"] for r in rows) > 0.01:
        raise ValueError("the fitter is not mgcv's within 0.01: do not use it")


if __name__ == "__main__":
    {
        "check": check,
        "undercount": undercount,
        "chance": chance,
        "moran": moran,
        "history": history,
        "conditions": conditions,
        "second": second,
    }[sys.argv[1]]()
