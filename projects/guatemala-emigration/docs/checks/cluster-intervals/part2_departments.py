"""Part 2 intervals when a condition's slope may differ by department (descriptive, computed after the results).

Why: the published intervals (`reports/part2_models.csv`) come from models with a random intercept per department and
one common slope. If slopes differ between departments, those intervals are too narrow.

Fixed before this was run on the 12 coefficients; an examiner's run had already shown urban share, education and the
border distance.
1. Delete-one-department jackknife: the study's own model and fitter (`src/part2.py`, `src/glmm.R`, engine gam),
   inputs scaled once over the 266 municipalities, 18 refits. Standard error sqrt(17/18 * sum((b_g - b)^2)); interval
   and p-value from t with 17 degrees of freedom; Holm over the same 12 coefficients as docs/results-part2.md.
2. A second view: the same model with a random slope by department for the condition itself (`slopes.R`), Wald 95%.
Earlier emigration has one value per department, so a slope by department is not defined for it: jackknife only.

Run from the project root: .venv/bin/python docs/checks/cluster-intervals/part2_departments.py
"""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, ".")
from src.part2 import EARLIER, NODES, fit, model_frame, model_specs
from src.themes import load_config

HERE = Path("docs/checks/cluster-intervals")
MATCH = 1e-6  # the full fit must give the published estimate back


def own_terms() -> list[tuple[str, str, list[str]]]:
    """Return (model, term, terms with it first) for the 12 coefficients, each from its own theme's model."""
    specs = dict(model_specs())
    return [(theme, t, [t, *(u for u in specs[theme] if u != t)]) for theme, own in NODES.items() for t in own]


def estimates(table: pd.DataFrame) -> pd.Series:
    """Return the estimate of each (model, term)."""
    return table.set_index(["modelo", "termino"])["estimado"]


def holm(p: pd.Series) -> pd.Series:
    """Return Holm-adjusted p-values."""
    order = p.sort_values()
    steps = order * np.arange(len(order), 0, -1)
    return steps.cummax().clip(upper=1.0).reindex(p.index)


def long_table(out: pd.DataFrame) -> pd.DataFrame:
    """Return one interval per row, in the columns the interval gate reads (`.gates`)."""
    names = ["estimado", "ee", "ic_inf", "ic_sup"]
    parts = []
    for view, cols in (
        ("sin un departamento", ["estimado", "ee_jack", "ic_inf_jack", "ic_sup_jack"]),
        ("pendiente aleatoria", ["pendiente_aleatoria", "ee_pa", "ic_inf_pa", "ic_sup_pa"]),
    ):
        part = out[cols].set_axis(names, axis=1).dropna()
        part.insert(0, "vista", view)
        parts.append(part.reset_index())
    t17 = parts[1].assign(vista="pendiente aleatoria, t con 17 gl")  # docs/checks/interval-coverage: the one to quote
    half = stats.t.ppf(0.975, 17) * t17["ee"]
    t17["ic_inf"], t17["ic_sup"] = (t17["estimado"] - half).round(6), (t17["estimado"] + half).round(6)
    return pd.concat([*parts, t17], ignore_index=True)


def full_and_rest(frame: pd.DataFrame, keys: list[tuple[str, str]]) -> tuple[pd.Series, pd.DataFrame]:
    """Return the estimates on every department, which must be the published ones, and without each department."""
    specs = [s for s in model_specs() if "_directo" not in s[0]]
    departments = sorted(frame["departamento"].unique())
    parts = [frame, *(frame[frame["departamento"] != g] for g in departments)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        fits = list(pool.map(lambda f: estimates(fit(f, specs, Path("src/glmm.R"), "gam"))[keys], parts))
    full, rest = fits[0], pd.concat(fits[1:], axis=1)
    published = estimates(pd.read_csv("reports/part2_models.csv"))[keys]
    worst = float((full - published).abs().max(skipna=False))
    if not worst <= MATCH:
        raise ValueError(f"the full fit is not the published one: largest difference {worst}")
    return full, rest


def jackknife(full: pd.Series, rest: pd.DataFrame) -> pd.DataFrame:
    """Return the delete-one-department errors, intervals, p-values and range of each coefficient."""
    k = rest.shape[1]
    ee = np.sqrt((k - 1) / k * rest.sub(full, axis=0).pow(2).sum(axis=1))
    out = pd.DataFrame({"estimado": full, "ee_jack": ee})
    half = stats.t.ppf(0.975, k - 1) * ee
    out["ic_inf_jack"], out["ic_sup_jack"] = full - half, full + half
    out["p_jack"] = 2 * stats.t.sf((full / ee).abs(), k - 1)
    out["holm_jack"] = holm(out["p_jack"])
    out["min_sin_un_dep"], out["max_sin_un_dep"] = rest.min(axis=1), rest.max(axis=1)
    return out


def main() -> None:
    """Refit without each department and with random slopes; write part2_departments.csv and part2_intervals.csv."""
    data = pd.read_csv("data/derived/dataset_dev.csv")
    geo = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "data/derived/geo_2002.csv")
    frame = model_frame(data, geo, load_config(Path("config/themes.json")))
    keys = [(m, t) for m, t, _ in own_terms()]
    out = jackknife(*full_and_rest(frame, keys))
    slope_specs = [(m, terms) for m, t, terms in own_terms() if t != EARLIER]
    slopes = fit(frame, slope_specs, HERE / "slopes.R", "")
    slopes.index = pd.MultiIndex.from_tuples([k for k in keys if k[1] != EARLIER], names=["modelo", "termino"])
    out["pendiente_aleatoria"], out["ee_pa"], out["sd_pendiente"] = (
        slopes["estimado"], slopes["ee"], slopes["sd_pendiente"],
    )
    z = stats.norm.ppf(0.975)
    out["ic_inf_pa"] = out["pendiente_aleatoria"] - z * out["ee_pa"]
    out["ic_sup_pa"] = out["pendiente_aleatoria"] + z * out["ee_pa"]
    out.round(6).to_csv(HERE / "part2_departments.csv")
    long_table(out.round(6)).to_csv(HERE / "part2_intervals.csv", index=False)
    print(out.round(3).to_string())


if __name__ == "__main__":
    main()
