"""Part 2's four conditions without each department: does one of them carry the urban share? (RULE-part2.md).

Run from the project root: python docs/checks/part4-jackknife/part2.py SCRATCH GRAPH_1 GRAPH_2
SCRATCH holds run.py's fits, only to tell whether the first department is Part 4's. GRAPH_1, GRAPH_2: the neighbour
files of the two spatial checks (Delaunay, 5 nearest). The models without a map are fitted by the compiled fitter of
docs/checks/interval-coverage (same criterion as mgcv), best of 5 starts; the spatial ones by src/spatial.R.
Writes part2.csv, part2_views.csv and part2.json. No department is named.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402

import json
import os
from concurrent.futures import ThreadPoolExecutor

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd
from scipy import stats

sys.path[:0] = [".", "docs/checks/cluster-intervals", "docs/checks/part4-jackknife"]
sys.path[:0] = ["docs/checks/interval-coverage", "docs/checks/fit-audit"]

import families as fam
import fitter
import part2_departments as p2
import report as jack

from src.part2 import model_frame
from src.spatial import run_r
from src.themes import load_config

HERE = Path("docs/checks/part4-jackknife")
AT_ONCE = 4
MATCH = 1e-3  # another program: the published estimates to 3 decimals
Z = float(stats.norm.ppf(0.975))
URBAN = ("Urban", "Urban__urbana")
FOUR = [URBAN, ("Earlier", p2.EARLIER), ("Education", "Education"), ("Geography", "dist_frontera_mx_km")]


def summary(t: pd.DataFrame, half: float = Z) -> pd.DataFrame:
    """Add the interval and, over the coefficients given, Holm (normal)."""
    out = t[["estimado", "ee"]].copy()
    out["ic_inf"], out["ic_sup"] = out["estimado"] - half * out["ee"], out["estimado"] + half * out["ee"]
    out["holm"] = p2.holm(pd.Series(2 * stats.norm.sf((out["estimado"] / out["ee"]).abs()), index=out.index))
    return out


def exact(d: pd.DataFrame, terms: list[str], slope: bool = False) -> tuple[float, float]:
    """Return the first term's estimate and error: the best of five starts by the Laplace REML criterion."""
    x, start, y, n = fam.blocks(d, terms)
    found = []
    for s in fam.STARTS:
        b, cov, t, _, _ = fitter.fit(x, x[:, 0].copy(), start, y, n, np.r_[s, np.log(0.3)] if slope else s.copy())
        found.append((fam.criterion(x, start, y, n, t), float(b[0]), float(np.sqrt(cov[0, 0]))))
    return max(found)[1:]


def write(rows: list[pd.DataFrame], said: dict) -> None:
    """Write the table by rank and the summary."""
    out = pd.concat(rows)[["termino", "puesto", "estimado", "ee", "ic_inf", "ic_sup", "holm", "cambio", "parte"]]
    out.astype({"puesto": int}).round(6).to_csv(HERE / "part2.csv", index=False)
    views = {k: v for k, v in said.items() if k.startswith("urbana_")}
    cells = [[k, w, *v[w].values()] for k, v in views.items() for w in ("completo", "sin_el_primero")]
    names = ["vista", "ajuste", "estimado", "ic_inf", "ic_sup"]
    pd.DataFrame(cells, columns=names).to_csv(HERE / "part2_views.csv", index=False)
    text = json.dumps(said, indent=1, ensure_ascii=False) + "\n"
    (HERE / "part2.json").write_text(text, encoding="utf-8")
    sys.stdout.write(text)


def main(argv: list[str]) -> None:
    """Fit, then write the shifts by rank and what holds without one department."""
    plain_errors.need(argv[1], argv[2])
    data = pd.read_csv("data/derived/dataset_dev.csv")
    geo = pd.read_csv("data/derived/geo_2002.csv")
    frame = model_frame(data, geo, load_config(Path("config/themes.json")))
    keys = [(m, t) for m, t, _ in p2.own_terms()]
    own = p2.own_terms()
    urban_terms = next(terms for m, _, terms in own if m == "Urban")
    names = [None, *sorted(frame["departamento"].unique())]
    parts = {g: frame if g is None else frame[frame["departamento"] != g] for g in names}

    def theme(g: object) -> pd.DataFrame:
        t = pd.DataFrame([exact(parts[g], terms) for _, _, terms in own], columns=["estimado", "ee"])
        return summary(t.set_index(pd.MultiIndex.from_tuples(keys)))

    def slope(g: object) -> pd.DataFrame:
        t = pd.DataFrame([exact(parts[g], urban_terms, True)], columns=["estimado", "ee"])
        return summary(t, float(stats.t.ppf(0.975, parts[g]["departamento"].nunique() - 1)))

    def spatial(job: tuple[object, str]) -> pd.DataFrame:
        r = run_r(Path("src/spatial.R"), "sens", parts[job[0]], Path(job[1]), urban_terms, "Urban")
        return summary(r[r["termino"] == URBAN[1]])

    fits = {g: theme(g) for g in names}
    slopes = {g: slope(g) for g in names}
    published = p2.estimates(pd.read_csv("reports/part2_models.csv"))[keys]
    if not (fits[None]["estimado"] - published).abs().max(skipna=False) <= MATCH:
        raise ValueError("the full fit is not the published one")
    sys.stdout.write(f"{fits[None].round(4).to_string()}\n")
    sys.stdout.flush()
    urban = pd.Series({g: fits[g].loc[URBAN, "estimado"] for g in names[1:]})
    first = (urban - fits[None].loc[URBAN, "estimado"]).abs().idxmax()
    with ThreadPoolExecutor(AT_ONCE) as pool:
        jobs = [(g, graph) for graph in argv[1:] for g in (None, first)]
        maps = dict(zip(jobs, pool.map(spatial, jobs), strict=True))
    got = jack.load(Path(argv[0]))
    full4, rest4 = jack.series(got["main__00"]), jack.folds(got, "main")
    first4 = int((rest4.loc[URBAN[1]] - full4[URBAN[1]]).abs().idxmax())
    code = data.groupby("departamento")["muni_2002"].first() // 100
    same = next(g for g in names[1:] if code[g] == first4)
    rows, said = [], {}
    for key in FOUR:
        t = pd.DataFrame({g: fits[g].loc[key] for g in names[1:]}).T
        move = (t["estimado"] - fits[None].loc[key, "estimado"]).sort_values(key=np.abs, ascending=False)
        share = move**2 / (move**2).sum()
        t = t.loc[move.index].assign(cambio=move, parte=share, puesto=range(1, len(move) + 1), termino=key[1])
        rows.append(t)
        clear = (t["ic_inf"] > 0) | (t["ic_sup"] < 0)
        said[key[1]] = {
            "completo": fits[None].loc[key].round(4).to_dict(),
            "sin_el_primero": t.iloc[0][["estimado", "ic_inf", "ic_sup", "holm"]].astype(float).round(4).to_dict(),
            "parte_del_primero": round(float(share.iloc[0]), 3),
            "excluyen_0": int(clear.sum()),
            "pasan_holm": int((t["holm"] < jack.TAIL).sum()),
            "puesto_del_departamento_de_la_parte_4": int(t.loc[same, "puesto"]),
        }
    views: dict[str, dict] = {"pendiente": slopes}
    views |= {Path(a).stem: {g: maps[g, a] for g in (None, first)} for a in argv[1:]}
    for view, table in views.items():
        cells = pd.concat([table[g].iloc[[0]].assign(g=str(g)) for g in table]).set_index("g")
        clear = (cells["ic_inf"] > 0) | (cells["ic_sup"] < 0)
        cols = ["estimado", "ic_inf", "ic_sup"]
        said[f"urbana_{view}"] = {
            "completo": cells.loc["None", cols].astype(float).round(4).to_dict(),
            "sin_el_primero": cells.loc[str(first), cols].astype(float).round(4).to_dict(),
            "excluyen_0": int(clear.drop("None").sum()),
            "ajustes_sin_un_departamento": len(cells) - 1,
            "rango_de_estimados": cells.drop("None")["estimado"].agg(["min", "max"]).round(4).tolist(),
        }
    write(rows, said)


if __name__ == "__main__":
    main(sys.argv[1:])
