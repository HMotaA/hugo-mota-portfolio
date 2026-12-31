"""Amendment 4: compare the width of the gains' intervals with the study's, and read the results at that width.

Run from the project folder, after run.py all WORK: .venv/bin/python docs/checks/design-power/matched.py WORK (a minute)
"""

import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: F401 - a missing file or argument is told in one line

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import power_models as pm
import power_world as pw
import run
import tables as tb

STUDY = "reports/prediccion/comparacion.csv"
DEPARTMENTS = "reports/prediccion/errores_departamento.csv"
NAMES = {"a": "a", "c": "c", "d": "d", "e": "e", "el": "e_lineal"}
TOLERANCE = 0.15
HISTORY = "docs/checks/municipal-history/gains.csv"  # its row (c+h) over (h), history alone
Rows = list[dict[str, Any]]
Matrix = np.ndarray


def study() -> pd.DataFrame:
    """Return the study's interval width and the SD of its gain between departments, by model."""
    ends = pd.read_csv(STUDY).set_index("modelo")
    d = pd.read_csv(DEPARTMENTS)
    out = {}
    for m, name in NAMES.items():
        g = d["b"] - d[name]
        mean = np.average(g, weights=d["municipios"])
        sd = np.sqrt(np.average((g - mean) ** 2, weights=d["municipios"]))
        out[m] = {"width": ends.loc[name, "ic_sup"] - ends.loc[name, "ic_inf"], "sd": sd}
    return pd.DataFrame(out).T


def history_width() -> float:
    """Return the width of the study's interval for what conditions add to a place's own history."""
    t = pd.read_csv(HISTORY).set_index(["modelo", "base", "version"])
    return float(t.loc[("c+h", "h", "any"), "hi"] - t.loc[("c+h", "h", "any"), "lo"])


def numbers(rows: Rows, model: str) -> Matrix:
    """Return gain, lower and upper end of every dataset."""
    return np.array([r[model][:3] for r in rows])


def width(rows: Rows, model: str) -> float:
    """Return the median width of a model's interval."""
    v = numbers(rows, model)
    return float(np.median(v[:, 2] - v[:, 1]))


def stretch(v: Matrix, factor: float) -> Matrix:
    """Multiply every deviation from the cell's average gain by the factor; the average gain stays."""
    centre = v[:, 0].mean()
    return np.asarray(centre + factor * (v - centre))


def hits(v: Matrix) -> np.ndarray:
    """Say which datasets pass the study's rule."""
    return np.asarray((v[:, 0] >= pm.BAR) & (v[:, 1] > 0))


def targets(work: Path) -> dict[str, float]:
    """Return the multiples of the published widths to read the results at (see the rule)."""
    v = numbers(tb.load(work, "closer power|today|18|0.5"), "c")
    ratio = (v[:, 2] - v[:, 1]) / np.median(v[:, 2] - v[:, 1])
    q = {"wide_low": 0.9, "low": 0.75, "high": 0.25, "wide_high": 0.1}
    f = {k: 1 / float(np.quantile(ratio, p)) for k, p in q.items()}
    return {
        "wide_low": f["wide_low"],
        "low": f["low"],
        "published": 1.0,
        "high": f["high"],
        "wide_high": f["wide_high"],
    }


def widths(work: Path) -> pd.DataFrame:
    """Compare every model's median width and spread between departments with the study's, in every world."""
    real, out = study(), []
    cells = [("first", f"power|today|18|{g}", f"spread of (c)|today|18|{g}") for g in tb.GAINS]
    cells += [("closer", f"closer power|today|18|{g}", "") for g in tb.GAINS]
    cells += [("strong", f"closer power|strong|18|{g}", "") for g in ("0.5", "1")]
    cells += [("first, heavy tails", "power|heavy tails|18|1", "")]
    for world, name, other in cells:
        rows = tb.load(work, name)
        spread = tb.load(work, other) if other else rows
        for m in tb.FIVE:
            v = numbers(rows, m)
            w = v[:, 2] - v[:, 1]
            sds = [r["sd"][m] for r in spread if m in r.get("sd", {})]
            one = {"world": world, "true_gain": float(name.split("|")[3]), "model": m, "datasets": len(rows)}
            one |= {"study_width": real.loc[m, "width"], "width": np.median(w)}
            one |= {"width_p5": np.quantile(w, 0.05), "width_p95": np.quantile(w, 0.95)}
            one |= {"at_least_as_wide": 100 * np.mean(w >= real.loc[m, "width"]), "study_sd": real.loc[m, "sd"]}
            one |= {"sd": np.median(sds) if sds else np.nan}
            one["sd_once_matched"] = one["sd"] * one["study_width"] / one["width"]
            near = [abs(one[k] / one[f"study_{k}"] - 1) <= TOLERANCE for k in ("width", "sd")]
            out.append(one | {"matches": bool(all(near)) if sds else ""})
    return pd.DataFrame(out)


def factors(rows: Rows, at: dict[str, float], models: Sequence[str] = tuple(tb.FIVE)) -> dict[str, dict[str, float]]:
    """Return, by target and model, the factor that brings a cell's median width to the target."""
    real = study()["width"]
    now = {m: width(rows, m) for m in models}
    return {"as_simulated": dict.fromkeys(models, 1.0)} | {
        k: {m: f * float(real[m]) / now[m] for m in models} for k, f in at.items()
    }


def power(work: Path, at: dict[str, float]) -> pd.DataFrame:
    """Count how often a true gain is reported at each target, by world."""
    names = [("closer", f"closer power|today|18|{g}") for g in tb.GAINS]
    names += [("closer, combination", f"closer power|combination|18|{g}") for g in ("0.5", "1", "1.5")]
    names += [("strong", f"closer power|strong|18|{g}") for g in ("0.5", "1")]
    names += [("first", f"power|today|18|{g}") for g in tb.GAINS]
    names += [("first, combination", f"power|combination|18|{g}") for g in ("0.5", "1", "1.5")]
    out = []
    for world, name in names:
        rows = tb.load(work, name)
        for target, f in factors(rows, at).items():
            one = {"world": world, "true_gain": float(name.split("|")[3]), "target": target, "datasets": len(rows)}
            v = {m: stretch(numbers(rows, m), f[m]) for m in tb.FIVE}
            found = {m: hits(q) for m, q in v.items()}
            out.append(
                one
                | {"model": "any"}
                | tb.columns("passes", list(np.any(list(found.values()), axis=0)))
                | {
                    "best_gain_at_most_published": 100
                    * np.mean(np.max([q[:, 0] for q in v.values()], axis=0) <= tb.BEST)
                }
            )
            out += [
                one
                | {"model": m, "factor": f[m], "mean_gain": v[m][:, 0].mean()}
                | tb.columns("passes", list(found[m]))
                for m in tb.FIVE
            ]
    return pd.DataFrame(out)


def detectable(t: pd.DataFrame) -> pd.DataFrame:
    """Return the true gain, and the gain shown on average, that are found 4 times in 5 in the closer world."""
    out = []
    for (target, model), cell in t[t["world"] == "closer"].groupby(["target", "model"], sort=False):
        part = cell.sort_values("true_gain")
        p, got = part["passes"].to_numpy() / 100, {"true_gain_at_80": "true_gain", "realised_gain_at_80": "mean_gain"}
        ends = {k: np.interp(tb.POWER, p, part[v]) if p.max() >= tb.POWER else np.nan for k, v in got.items()}
        out.append({"target": target, "model": model} | ends)
    return pd.DataFrame(out)


def designs(work: Path, at: dict[str, float]) -> pd.DataFrame:
    """Read (c) alone in larger designs, with the factor its 18-department cell needs."""
    out = []
    for name in (n for n in run.cells(pw.settings()) if n.startswith("closer design|")):
        _, change, d, g = name.split("|")
        own = change == "own history as baseline"
        first = tb.load(work, f"closer design|{change if own else 'today'}|18|{g}")
        goal = history_width() if own else float(study().loc["c", "width"])
        v = numbers(tb.load(work, name), "c")
        for target, f in ({"as_simulated": 0.0} | at).items():
            k = f * goal / width(first, "c") if f else 1.0
            q = stretch(v, k)
            out.append(
                {
                    "change": change,
                    "departments": int(d),
                    "true_gain": float(g),
                    "target": target,
                    "factor": k,
                    "datasets": len(v),
                    "mean_gain": q[:, 0].mean(),
                }
                | tb.columns("passes", list(hits(q)))
                | tb.columns("above_zero", list(q[:, 1] > 0))
            )
    return pd.DataFrame(out)


def smallest(t: pd.DataFrame) -> pd.DataFrame:
    """Return the departments needed to find 0.5 points 4 times in 5 with the interval alone; empty if none does."""
    out = []
    for (change, target), cell in t[t["true_gain"] == pm.BAR].groupby(["change", "target"], sort=False):
        part = cell.sort_values("departments")
        d, p = part["departments"].to_numpy(float), part["above_zero"].to_numpy() / 100
        k = int(np.argmax(p >= tb.POWER))
        need = (
            np.nan
            if p.max() < tb.POWER
            else d[0]
            if k == 0
            else np.interp(tb.POWER, p[k - 1 : k + 1], d[k - 1 : k + 1])
        )
        out.append({"change": change, "target": target, "largest_tried": int(d[-1]), "departments_needed": need})
    return pd.DataFrame(out)


def folds(work: Path, at: dict[str, float]) -> pd.DataFrame:
    """Compare whole departments left out with random folds on the same datasets, with the same factors for both."""
    out = []
    for g in ("0", "0.5", "1"):
        rows = tb.load(work, f"closer power|today|18|{g}")
        both = {"department": rows[:200], "random": tb.load(work, f"closer random folds|today|18|{g}")}
        for target, f in factors(rows, at).items():
            for how, part in both.items():
                found = {m: hits(stretch(numbers(part, m), f[m])) for m in tb.FIVE}
                found = {"any": np.any(list(found.values()), axis=0)} | found
                one = {"true_gain": float(g), "target": target, "folds": how, "datasets": len(part)}
                out += [one | {"model": m} | tb.columns("passes", list(v)) for m, v in found.items()]
    return pd.DataFrame(out)


def sources(work: Path, at: dict[str, float]) -> pd.DataFrame:
    """Read the closer world with one factor for every true gain, taken from one cell (computed after, not in the rule).

    The rule takes a new factor in each cell, so the noise is the same at every true gain.
    """
    cells = {g: tb.load(work, f"closer power|today|18|{g}") for g in tb.GAINS}
    grid = [
        int(n.split("|")[2])
        for n in run.cells(pw.settings())
        if n.startswith("closer design|today|") and n.endswith("|0.5")
    ]
    sizes = {d: numbers(tb.load(work, f"closer design|today|{d}|0.5"), "c") for d in grid}
    fixed = {
        s: {t: v["c"] for t, v in factors(tb.load(work, f"closer design|today|18|{s}"), at, ("c",)).items()}
        for s in ("0", "0.5")
    }
    out = []
    for source in ("each cell", "0.5", "0"):
        for target in at:
            for g, rows in cells.items():
                f = factors(cells[g if source == "each cell" else source], at)[target]
                found = np.any([hits(stretch(numbers(rows, m), f[m])) for m in tb.FIVE], axis=0)
                out.append(
                    {"factor_from": source, "target": target, "true_gain": float(g), "datasets": len(rows)}
                    | tb.columns("passes", list(found))
                )
            k = fixed["0.5" if source == "each cell" else source][target]
            t = pd.DataFrame(
                {
                    "change": "today",
                    "target": target,
                    "true_gain": pm.BAR,
                    "departments": grid,
                    "above_zero": [100 * np.mean(stretch(v, k)[:, 1] > 0) for v in sizes.values()],
                }
            )
            need = smallest(t)["departments_needed"].iloc[0]
            for row in out[-len(cells) :]:
                row["departments_needed"] = need
    return pd.DataFrame(out)


def main(argv: list[str]) -> None:
    """Write the tables of amendment 4."""
    work = Path(argv[0])
    at = targets(work)
    d, p = designs(work, at), power(work, at)
    ready = {
        "widths": widths(work),
        "matched_targets": pd.DataFrame(at.items(), columns=["target", "times_published"]),
        "matched_power": p,
        "matched_detectable": detectable(p),
        "matched_designs": d,
        "matched_smallest": smallest(d),
        "matched_folds": folds(work, at),
        "factor_source": sources(work, at),
    }
    for name, t in ready.items():
        t.round(4).to_csv(pw.HERE / f"{name}.csv", index=False)
        sys.stdout.write(f"{name}.csv: {len(t)} rows\n")


if __name__ == "__main__":
    main(sys.argv[1:])
