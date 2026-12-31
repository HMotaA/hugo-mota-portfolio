"""Follow-up to people_target.py (RULE.md, addendum 2): spatial term, random slope, gam jackknife, base, dispersion.

Descriptive, computed after the results. Run from the project root, one step at a time, "control" first:
    .venv/bin/python docs/checks/people-target/addendum.py control|slope|jackknife|spatial|base|nb [processes]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

sys.path[:0] = [".", "docs/checks/people-target"]
from people_target import COUNT, DATA, HERE, HOUSEHOLDS, HOUSEHOLDS_WITH, KEYS, PEOPLE, holm, reading  # noqa: E402

from src.inference import jackknife as delete_one  # noqa: E402
from src.part2 import EARLIER, model_frame, model_specs  # noqa: E402
from src.rlog import LOG_VAR, run_rscript  # noqa: E402
from src.themes import load_config  # noqa: E402

HOUSEHOLDS_2002 = "b1__total_hogares"
GRAPHS = {"delaunay": "data/derived/vecinos_2002.csv", "knn5": "data/derived/vecinos_knn5_dev.csv"}
PUBLISHED_SPATIAL = {"delaunay": "reports/espacial/sensibilidad_espacial.csv",
                     "knn5": "reports/espacial_knn5/sensibilidad_espacial.csv"}
SPECS = dict(s for s in model_specs() if "_directo" not in s[0])
T17 = float(stats.t.ppf(0.975, 17))
Z = float(stats.norm.ppf(0.975))
INDEX = ["modelo", "termino"]
PLANTS = 20
SAME = 1e-4


def first(model: str, term: str) -> list[str]:
    """Return the model's terms with this one first."""
    return [term, *(t for t in SPECS[model] if t != term)]


def job(form: str, inputs: pd.DataFrame, specs: list[tuple[str, list[str]]], family: str = "poisson",  # noqa: PLR0913
        count: str = COUNT, base: str = PEOPLE, edges: str = "none") -> pd.DataFrame:
    """Run addendum.R once; no outcome goes to the temporary folder."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        inputs.to_csv(t / "inputs.csv", index=False)
        (t / "s.tsv").write_text("".join(f"{n}\t{','.join(v)}\n" for n, v in specs), encoding="utf-8")
        run_rscript(["Rscript", str(HERE / "addendum.R"), form, str(t / "inputs.csv"), str(DATA), str(t / "s.tsv"),
                     str(t / "o.csv"), family, count, base, edges])
        return pd.read_csv(t / "o.csv")


def parallel(calls: list[tuple]) -> list[pd.DataFrame]:
    """Run job(*call) for each call, in order, with the number of processes given on the command line."""
    with ThreadPoolExecutor(max_workers=int(sys.argv[2]) if len(sys.argv) > 2 else 3) as pool:  # noqa: PLR2004
        return list(pool.map(lambda c: job(*c), calls))


def own(tables: list[pd.DataFrame]) -> pd.DataFrame:
    """Return the 12 coefficients, each from its own theme's model."""
    return pd.concat(tables).set_index(INDEX).loc[KEYS]


def with_t17(estimate: pd.Series, ee: pd.Series) -> pd.DataFrame:
    """Return estimate, error, t(17) interval, p and Holm over the 12."""
    out = pd.DataFrame({"estimado": estimate, "ee": ee, "ic_inf": estimate - T17 * ee, "ic_sup": estimate + T17 * ee})
    out["p"] = 2 * stats.t.sf((estimate / ee).abs(), 17)
    out["holm"] = holm(out["p"])
    return out


def compare(out: pd.DataFrame, before: pd.DataFrame) -> pd.DataFrame:
    """Add the household target's estimate and interval, and the reading of RULE.md."""
    b = before.set_index(INDEX).loc[KEYS]
    out["publicado"], out["pub_ic_inf"], out["pub_ic_sup"] = b["estimado"], b["ic_inf"], b["ic_sup"]
    out["lectura"] = out.apply(reading, axis=1)
    return out


def save(out: pd.DataFrame, name: str) -> None:
    """Write and print a table of coefficients."""
    out.round(6).to_csv(HERE / name)
    print(out.round(3).to_string())  # noqa: T201


def refits(inputs: pd.DataFrame, family: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the full fit's 12 rows and the 12 estimates without each of the 18 departments."""
    parts = [inputs, *(inputs[inputs["departamento"] != g] for g in sorted(inputs["departamento"].unique()))]
    tables = parallel([("plain", p, [s], family) for p in parts for s in SPECS.items()])
    n = len(SPECS)
    fits = [own(tables[i * n:(i + 1) * n]) for i in range(len(parts))]
    return fits[0], pd.concat([f["estimado"] for f in fits[1:]], axis=1)


def jack(full: pd.DataFrame, rest: pd.DataFrame) -> pd.DataFrame:
    """Return the delete-one-department intervals, t with 17 degrees of freedom."""
    b = full["estimado"]
    out = with_t17(b, pd.Series(delete_one(b.to_numpy(), rest.loc[b.index].to_numpy().T).se, index=b.index))
    out["min_sin_un_dep"], out["max_sin_un_dep"] = rest.min(axis=1), rest.max(axis=1)
    return out


def slopes(inputs: pd.DataFrame, family: str, earlier: pd.DataFrame) -> pd.DataFrame:
    """Return random-slope t(17) intervals for 11 conditions and earlier emigration's jackknife as the 12th."""
    keys = [k for k in KEYS if k[1] != EARLIER]
    tables = parallel([("slope", inputs, [(m, first(m, t))], family) for m, t in keys])
    t = pd.concat([x.iloc[[0]] for x in tables]).set_index(INDEX)
    both = pd.concat([t[["estimado", "ee"]], earlier.loc[[("Earlier", EARLIER)], ["estimado", "ee"]]]).loc[KEYS]
    return with_t17(both["estimado"], both["ee"]).assign(sd_pendiente=t["sd_pendiente"])


def control_gaps(tables: list[pd.DataFrame], urban: tuple[str, str]) -> dict[str, float]:
    """Return the largest difference of the household fits from the published spatial and random-slope results."""
    gaps = {}
    for g, t in zip(GRAPHS, tables, strict=False):
        pub = pd.read_csv(PUBLISHED_SPATIAL[g]).set_index(INDEX).loc[urban]
        gaps[g] = max(abs(t.loc[0, c] - pub[c]) for c in ("estimado", "ee"))
    pub = pd.read_csv("docs/checks/cluster-intervals/part2_departments.csv").set_index(INDEX).loc[urban]
    gaps["slope"] = max(abs(tables[2].loc[0, "estimado"] - pub["pendiente_aleatoria"]),
                        abs(tables[2].loc[0, "ee"] - pub["ee_pa"]))
    return gaps


def control(inputs: pd.DataFrame) -> None:
    """Give back the published household results with this code, and planted effects from negative binomial counts."""
    urban = ("Urban", "Urban__urbana")
    spec = [("Urban", first(*urban))]
    house = ("binomial", HOUSEHOLDS_WITH, HOUSEHOLDS)
    numbers = [str(i) for i in range(1, PLANTS + 1)]
    chunks = [[(f"p#{i}", spec[0][1]) for i in c] for c in np.array_split(numbers, 4)]
    calls = [("spatial", inputs, spec, *house, g) for g in GRAPHS.values()] + [("slope", inputs, spec, *house)]
    calls += [(form, inputs, c, "nb", "planted") for form in ("plain", "slope") for c in chunks]
    tables = parallel(calls)
    gaps = control_gaps(tables, urban)
    verdict = {k: float(f"{v:.1e}") for k, v in gaps.items()}
    for name, group in (("nb", tables[3:7]), ("nb_slope", tables[7:])):
        t = pd.concat(group)
        t = t[t["termino"] == urban[1]]
        verdict[name + "_mean"] = round(float(t["estimado"].mean()), 3)
        verdict[name + "_error_in_ee"] = round(float((t["estimado"].mean() + 0.3) / t["estimado"].sem()), 2)
    planted = max(abs(verdict["nb_error_in_ee"]), abs(verdict["nb_slope_error_in_ee"]))
    verdict["pass"] = bool(max(gaps.values()) < SAME and planted < 3.5)  # noqa: PLR2004 - RULE.md
    (HERE / "addendum_control.json").write_text(json.dumps(verdict, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(verdict))  # noqa: T201


def spatial(inputs: pd.DataFrame) -> None:
    """Part 1: the theme models with the study's neighbour term, on both graphs; Wald intervals, as published."""
    tables = parallel([("spatial", inputs, [s], "poisson", COUNT, PEOPLE, g) for g in GRAPHS.values()
                       for s in SPECS.items()])
    parts = []
    for i, g in enumerate(GRAPHS):
        t = own(tables[i * len(SPECS):(i + 1) * len(SPECS)])
        out = t[["estimado", "ee"]].assign(ic_inf=t["estimado"] - Z * t["ee"], ic_sup=t["estimado"] + Z * t["ee"],
                                           edf_espacial=t["edf_espacial"])
        pub = pd.read_csv(PUBLISHED_SPATIAL[g])
        pub["ic_inf"], pub["ic_sup"] = pub["estimado"] - Z * pub["ee"], pub["estimado"] + Z * pub["ee"]
        parts.append(compare(out, pub).assign(grafo=g))
    save(pd.concat(parts), "addendum_spatial.csv")


def jackknife(inputs: pd.DataFrame) -> None:
    """Part 3: every leave-one-department-out refit with gam."""
    pub = pd.read_csv("docs/checks/cluster-intervals/part2_departments.csv").rename(
        columns={"ic_inf_jack": "ic_inf", "ic_sup_jack": "ic_sup"})
    save(compare(jack(*refits(inputs, "poisson")), pub), "addendum_jackknife.csv")


def slope(inputs: pd.DataFrame) -> None:
    """Part 2: the interval recommended by docs/checks/interval-coverage, for both targets."""
    earlier = pd.read_csv(HERE / "people_target.csv").set_index(INDEX)
    pub = pd.read_csv("docs/checks/interval-coverage/recommended_intervals.csv")
    save(compare(slopes(inputs, "poisson", earlier), pub), "addendum_slope.csv")


def base(inputs: pd.DataFrame) -> None:
    """Part 4: other bases and population growth as a term, then the base itself as the outcome."""
    x = inputs.copy()
    growth = pd.read_csv("data/crosswalk/growth_check.csv", usecols=["code", "g"]).set_index("code")["g"]
    x["crecimiento"] = np.log(x["muni_2002"].map(growth))
    if x["crecimiento"].isna().any():
        raise ValueError("a municipality has no population growth")
    save(other_bases(x), "addendum_base.csv")
    save(base_pieces(x), "addendum_base_pieces.csv")


def other_bases(x: pd.DataFrame) -> pd.DataFrame:
    """Return the coefficients on four bases, with both kinds of interval."""
    runs = {"personas 2002": (PEOPLE, []), "hogares 2002": (HOUSEHOLDS_2002, []), "hogares 2018": (HOUSEHOLDS, []),
            "personas 2002 + crecimiento": (PEOPLE, ["crecimiento"])}
    calls = [("plain", x, [(m, t + extra)], "poisson", COUNT, b) for b, extra in runs.values()
             for m, t in SPECS.items()]
    urban = ("Urban", "Urban__urbana")
    calls += [("slope", x, [("Urban", first(*urban) + extra)], "poisson", COUNT, b) for b, extra in runs.values()]
    tables = parallel(calls)
    n, parts = len(SPECS), []
    for i, r in enumerate(runs):
        t = own(tables[i * n:(i + 1) * n])[["estimado", "ee"]].assign(corrida=r, forma="misma pendiente", valor_t=Z)
        s = tables[4 * n + i].set_index(INDEX).loc[[urban], ["estimado", "ee"]]
        parts += [t, s.assign(corrida=r, forma="pendiente por departamento", valor_t=T17)]
        if "crecimiento" in r:
            g = tables[i * n + list(SPECS).index("Urban")].set_index(INDEX).loc[[("Urban", "crecimiento")]]
            parts.append(g[["estimado", "ee"]].assign(corrida=r, forma="misma pendiente", valor_t=Z))
    out = pd.concat(parts)
    half = out["valor_t"] * out["ee"]
    out["ic_inf"], out["ic_sup"] = out["estimado"] - half, out["estimado"] + half
    return out.drop(columns="valor_t")


def base_pieces(x: pd.DataFrame) -> pd.DataFrame:
    """Return the conditions' coefficients on each piece of the base; earlier emigration has no within variation."""
    data = pd.read_csv(DATA)
    people, before, after = (np.log(data[c].to_numpy(float)) for c in (PEOPLE, HOUSEHOLDS_2002, HOUSEHOLDS))
    pieces = {"hogares 2018 / personas 2002": after - people, "crecimiento de hogares": after - before,
              "personas por hogar 2002": people - before, "crecimiento de la población": x["crecimiento"].to_numpy(),
              "personas por hogar 2018": people + x["crecimiento"].to_numpy() - after}
    rows = []
    for name, z in pieces.items():
        for m, term in KEYS:
            if term == EARLIER:
                continue
            terms = [t for t in SPECS[m] if not t.startswith("m_") and t != EARLIER]
            fit = smf.ols("z ~ " + " + ".join(terms) + " + C(departamento)", x.assign(z=z)).fit()
            rows.append({"modelo": m, "termino": term, "pieza": name, "estimado": fit.params[term],
                         "ee": fit.bse[term]})
    return pd.DataFrame(rows).set_index(INDEX)


def nb(inputs: pd.DataFrame) -> None:
    """Part 5: negative binomial models, without the municipality effect, with both kinds of interval."""
    full, rest = refits(inputs, "nb")
    out = jack(full, rest)
    out["theta"], out["dispersion"] = full["theta"], full["suma_pearson"] / full["gl_residual"]
    s = slopes(inputs, "nb", out)
    out[["pendiente_aleatoria", "ee_pa", "ic_inf_pa", "ic_sup_pa", "p_pa", "holm_pa"]] = s[
        ["estimado", "ee", "ic_inf", "ic_sup", "p", "holm"]]
    poisson = own(parallel([("plain", inputs, [m]) for m in SPECS.items()]))
    out["poisson_suma_pearson"], out["poisson_gl_residual"] = poisson["suma_pearson"], poisson["gl_residual"]
    save(out, "addendum_nb.csv")


def main() -> None:
    """Run one step."""
    step = sys.argv[1]
    os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    os.environ[LOG_VAR] = str(HERE / f"r_stderr_addendum_{step}.log")
    Path(os.environ[LOG_VAR]).unlink(missing_ok=True)
    if step != "control" and not json.loads((HERE / "addendum_control.json").read_text(encoding="utf-8"))["pass"]:
        raise SystemExit("the control did not pass")
    inputs = model_frame(pd.read_csv(DATA), pd.read_csv("data/derived/geo_2002.csv"),
                         load_config(Path("config/themes.json"))).drop(columns=["y", "n"])
    steps = {"control": control, "spatial": spatial, "slope": slope, "jackknife": jackknife, "base": base, "nb": nb}
    steps[step](inputs)


if __name__ == "__main__":
    main()
