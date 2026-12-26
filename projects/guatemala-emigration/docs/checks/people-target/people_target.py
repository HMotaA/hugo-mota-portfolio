"""Part 2 on the plan's secondary target: emigrants of 2008-2018 per 1,000 people counted in 2002.

Descriptive, computed after the results. The method and the reading rule are in RULE.md, committed before any
coefficient. Run from the project root, in this order:
    .venv/bin/python docs/checks/people-target/people_target.py base    # the 2002 population against the printed totals
    .venv/bin/python docs/checks/people-target/people_target.py engine  # the faster engine against gam, simulated counts
    .venv/bin/python docs/checks/people-target/people_target.py plant   # simulated counts only
    .venv/bin/python docs/checks/people-target/people_target.py real    # the real counts; refuses if a check did not pass
"""

import json
import os
import sys
import tempfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

sys.path.insert(0, ".")
from src.part2 import NODES, SEED, model_frame, model_specs
from src.rlog import LOG_VAR, run_rscript
from src.themes import load_config

HERE = Path("docs/checks/people-target")
DATA = Path("data/derived/dataset_dev.csv")
COUNT, HOUSEHOLDS_WITH = "emigrantes_2008_2018", "hogares_emig_2008_2018"
PEOPLE, HOUSEHOLDS = "a1__poblacion_total", "hogares"
WORKERS = 4
REPS = 20
SAME = 0.001  # RULE.md, amendment 1
EFFECT = 0.3
KEYS = [(theme, t) for theme, own in NODES.items() for t in own]
Spec = list[tuple[str, list[str]]]


def holm(p: pd.Series) -> pd.Series:
    """Return Holm-adjusted p-values."""
    order = p.sort_values()
    return (order * np.arange(len(order), 0, -1)).cummax().clip(upper=1.0).reindex(p.index)


def run(mode: str, inputs: pd.DataFrame, specs: Spec, *extra: str) -> pd.DataFrame:
    """Run people.R on the inputs (no outcome column goes to the temporary folder); return its table."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        inputs.to_csv(t / "inputs.csv", index=False)
        (t / "s.tsv").write_text("".join(f"{n}\t{','.join(v)}\n" for n, v in specs), encoding="utf-8")
        run_rscript(["Rscript", str(HERE / "people.R"), mode, str(t / "inputs.csv"), str(DATA), str(t / "s.tsv"),
                     str(t / "o.csv"), *extra])
        return pd.read_csv(t / "o.csv")


def parallel(jobs: list[Callable[[], pd.DataFrame]]) -> list[pd.DataFrame]:
    """Run the jobs, at most WORKERS R processes at once, in order."""
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(lambda job: job(), jobs))


def base(data: pd.DataFrame) -> None:
    """Fail unless the 2002 population sums to the printed total of each of the 18 departments, in two tables."""
    a1 = pd.read_csv("data/ine2002/cuadro_A1_departamentos.csv")
    c3 = pd.read_csv("data/ine2002/cuadro_03_poblacion_1981_1994_2002.csv")
    printed = a1.iloc[1:].reset_index(drop=True)
    if printed["poblacion_total"].sum() != a1["poblacion_total"].iloc[0] or not np.array_equal(
        printed["departamento"], c3["departamento"].iloc[: len(printed)]
    ):
        raise ValueError("the printed department table does not match its own total or Cuadro 3")
    ours = data.groupby("departamento")[PEOPLE].sum()
    at = ours.index.to_numpy() - 1  # official department codes 1 to 22 follow the printed order
    if (ours.to_numpy() != printed["poblacion_total"].to_numpy()[at]).any() or (
        ours.to_numpy() != c3["censo_2002"].to_numpy()[at]
    ).any():
        raise ValueError("a department's municipalities do not sum to its printed population")
    print(json.dumps({"departments": len(ours), "people_2002": int(ours.sum()),  # noqa: T201
                      "printed_national": int(a1["poblacion_total"].iloc[0])}))


def plant(inputs: pd.DataFrame, specs: Spec) -> None:
    """Check on simulated counts: known effects come back, null ones do not, a missing offset is caught."""
    def runs(effect: float, offset: str, which: Spec) -> pd.DataFrame:
        seed = SEED + (0 if effect else 100_000)  # other draws for the null
        cuts = [f"{a[0]}:{a[-1]}" for a in np.array_split(np.arange(1, REPS + 1), WORKERS)]
        return pd.concat(parallel([lambda c=c: run("plant", inputs, which, c, str(seed), str(effect), offset)
                                   for c in cuts]))

    def summary(t: pd.DataFrame, name: str) -> pd.DataFrame:
        t = t.assign(cubre=(t["estimado"] - t["verdad"]).abs() < stats.norm.ppf(0.975) * t["ee"])
        g = t.groupby(["modelo", "termino"], sort=False)
        s = g.agg(verdad=("verdad", "first"), media=("estimado", "mean"), sd=("estimado", "std"),
                  cobertura=("cubre", "mean"), sd_dep=("sd_dep", "mean"), sd_muni=("sd_muni", "mean"))
        s["sesgo_en_ee"] = (s["media"] - s["verdad"]) / (s["sd"] / np.sqrt(REPS))
        return s.assign(corrida=name).reset_index()

    known = summary(runs(EFFECT, "TRUE", specs), "efecto plantado")
    null = summary(runs(0.0, "TRUE", specs), "efecto nulo")
    broken = summary(runs(EFFECT, "FALSE", [s for s in specs if s[0] == "Urban"]), "sin offset")
    out = pd.concat([known, null, broken], ignore_index=True)
    out.round(4).to_csv(HERE / "plant.csv", index=False)
    good = pd.concat([known, null])
    verdict = {
        "recovered": bool((good["sesgo_en_ee"].abs() < 3.5).all()),  # noqa: PLR2004 - RULE.md
        "coverage_planted": round(float(known["cobertura"].mean()), 3),
        "coverage_null": round(float(null["cobertura"].mean()), 3),
        "missing_offset_caught": bool((broken["sesgo_en_ee"].abs() >= 3.5).all()),  # noqa: PLR2004 - RULE.md
    }
    low, high = 0.90, 0.99
    verdict["pass"] = bool(verdict["recovered"] and verdict["missing_offset_caught"] and all(
        low <= float(verdict[k]) <= high for k in ("coverage_planted", "coverage_null")))
    (HERE / "plant.json").write_text(json.dumps(verdict, indent=1) + "\n", encoding="utf-8")
    print(out.round(3).to_string(), json.dumps(verdict), sep="\n")  # noqa: T201


def engine(inputs: pd.DataFrame, specs: Spec) -> None:
    """Compare bam (fREML) with gam (REML) on 20 simulated data sets, 2 per theme model."""
    seed = str(SEED + 200_000)
    t = pd.concat(parallel([lambda s=s: run("engine", inputs, [s], "1:2", seed, str(EFFECT), "TRUE") for s in specs]))
    worst = float((t["estimado"] - t["estimado_gam"]).abs().max())
    verdict = {"data_sets": 2 * len(specs), "largest_difference": round(worst, 7),
               "largest_se_ratio_gap": round(float((t["ee"] / t["ee_gam"] - 1).abs().max()), 5), "pass": worst < SAME}
    (HERE / "engine.json").write_text(json.dumps(verdict, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(verdict))  # noqa: T201


def reading(row: pd.Series) -> str:
    """Apply RULE.md to one coefficient."""
    why = []
    if np.sign(row["estimado"]) != np.sign(row["publicado"]):
        why.append("sign")
    elif abs(row["estimado"] - row["publicado"]) > abs(row["publicado"]) / 2:
        why.append("size")
    now, before = row["ic_inf"] * row["ic_sup"] > 0, row["pub_ic_inf"] * row["pub_ic_sup"] > 0
    if now != before:
        why.append("interval")
    if not why:
        return "held"
    return f"changed ({', '.join(why)})" + ("" if now or before else ", no signal in either")


def log_rate(inputs: pd.DataFrame, data: pd.DataFrame, specs: Spec) -> pd.Series:
    """Second path, another tool: a linear mixed model of log((count + 0.5) / people) in statsmodels."""
    f = inputs.assign(z=np.log((data[COUNT].to_numpy() + 0.5) / data[PEOPLE].to_numpy()))
    fits = {name: smf.mixedlm("z ~ " + " + ".join(v), f, groups=f["departamento"]).fit(reml=True).params
            for name, v in specs}
    return pd.Series({(m, t): fits[m][t] for m, t in KEYS})


def real(inputs: pd.DataFrame, data: pd.DataFrame, specs: Spec) -> None:
    """Fit the 10 theme models to the real counts, 18 leave-one-department-out refits, checks and the reading."""
    for check in ("engine.json", "plant.json"):
        if not json.loads((HERE / check).read_text(encoding="utf-8"))["pass"]:
            raise SystemExit(f"{check} did not pass: the real counts are not read")
    departments = sorted(inputs["departamento"].unique())
    parts = [inputs, *(inputs[inputs["departamento"] != g] for g in departments)]
    jobs = [lambda p=p: run("fit", p, specs, COUNT, PEOPLE, "gam" if p is inputs else "bam") for p in parts]
    jobs += [lambda c=c, b=b: run("fit", inputs, specs, c, b, "bam")
             for c, b in ((COUNT, HOUSEHOLDS), (HOUSEHOLDS_WITH, PEOPLE))]
    jobs += [lambda s=s: run("diag", inputs, [s], COUNT, PEOPLE, "data/derived/vecinos_2002.csv") for s in specs]
    tables = parallel(jobs)
    fits = [t.set_index(["modelo", "termino"]).loc[KEYS] for t in tables[: len(parts) + 2]]
    full, rest = fits[0], pd.concat([f["estimado"] for f in fits[1:len(parts)]], axis=1)
    k = len(departments)
    out = full[["estimado"]].copy()
    out["ee"] = np.sqrt((k - 1) / k * rest.sub(full["estimado"], axis=0).pow(2).sum(axis=1))
    half = stats.t.ppf(0.975, k - 1) * out["ee"]
    out["ic_inf"], out["ic_sup"] = out["estimado"] - half, out["estimado"] + half
    out["p"] = 2 * stats.t.sf((out["estimado"] / out["ee"]).abs(), k - 1)
    out["holm"] = holm(out["p"])
    out["min_sin_un_dep"], out["max_sin_un_dep"] = rest.min(axis=1), rest.max(axis=1)
    out["ee_wald"] = full["ee"]
    z = stats.norm.ppf(0.975)
    out["ic_inf_wald"], out["ic_sup_wald"] = out["estimado"] - z * full["ee"], out["estimado"] + z * full["ee"]
    pub = pd.read_csv("docs/checks/cluster-intervals/part2_departments.csv").set_index(["modelo", "termino"]).loc[KEYS]
    wald = pd.read_csv("reports/part2_models.csv").set_index(["modelo", "termino"]).loc[KEYS]
    out["publicado"], out["pub_ic_inf"], out["pub_ic_sup"] = pub["estimado"], pub["ic_inf_jack"], pub["ic_sup_jack"]
    out["pub_ic_inf_wald"], out["pub_ic_sup_wald"] = wald["ic_inf"], wald["ic_sup"]
    out["emigrantes_por_hogar_2018"] = fits[-2]["estimado"]
    out["hogares_con_emigrante_por_persona_2002"] = fits[-1]["estimado"]
    out["log_tasa_statsmodels"] = log_rate(inputs, data, specs)
    out["sd_dep"], out["sd_muni"] = full["sd_dep"], full["sd_muni"]
    out["lectura"] = out.apply(reading, axis=1)
    out.round(6).to_csv(HERE / "people_target.csv")
    checks = pd.concat(tables[len(parts) + 2:], ignore_index=True)
    checks.round(6).to_csv(HERE / "diagnostics.csv", index=False)
    print(out.round(3).T.to_string(), checks.round(4).T.to_string(), sep="\n")  # noqa: T201


def main() -> None:
    """Run one step: base, engine, plant or real."""
    step = sys.argv[1]
    os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    os.environ[LOG_VAR] = str(HERE / f"r_stderr_{step}.log")
    Path(os.environ[LOG_VAR]).unlink(missing_ok=True)
    data = pd.read_csv(DATA)
    base(data)
    if step == "base":
        return
    frame = model_frame(data, pd.read_csv("data/derived/geo_2002.csv"), load_config(Path("config/themes.json")))
    inputs = frame.drop(columns=["y", "n"])
    specs = [s for s in model_specs() if "_directo" not in s[0]]
    if step == "engine":
        engine(inputs, specs)
    elif step == "plant":
        plant(inputs, specs)
    elif step == "real":
        real(inputs, data, specs)
    else:
        raise SystemExit(f"unknown step {step}")


if __name__ == "__main__":
    main()
