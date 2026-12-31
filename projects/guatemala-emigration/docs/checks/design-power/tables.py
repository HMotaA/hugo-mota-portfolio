"""Turn the simulated datasets into the tables of the page. Run from the project folder, after run.py all WORK.

.venv/bin/python docs/checks/design-power/tables.py WORK (under a minute)
"""

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd
import power_models as pm
import power_world as pw
import run

FIVE = ["a", "c", "d", "e", "el"]
POWER = 0.8  # found 4 times in 5
BEST = 0.32  # the best gain the study published
PUBLISHED = {"a": 0.80, "c": 1.31, "d": 1.10, "e": 1.23, "el": 0.70}  # reports/prediccion/mde.json
GAINS = ("0", "0.25", "0.5", "1", "1.5", "2")
Rows = list[dict[str, Any]]
Record = dict[str, Any]


def share(hits: list[bool]) -> tuple[float, float, float]:
    """Return a share in percent with its Wilson 95% interval."""
    n, p, z = len(hits), float(np.mean(hits)), 1.959964
    mid, half = p + z * z / (2 * n), z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    low, high = (mid - half) / (1 + z * z / n), (mid + half) / (1 + z * z / n)
    return 100 * p, 100 * max(low, 0), 100 * min(high, 1)


def columns(prefix: str, hits: list[bool]) -> Record:
    """Name a share and its interval."""
    return dict(zip((prefix, f"{prefix}_low", f"{prefix}_high"), share(hits), strict=True))


def gain(values: list[float]) -> Record:
    """Return the average gain shown, its Monte Carlo error and the spread between datasets."""
    v = np.array(values)
    return {"mean_gain": v.mean(), "mean_gain_se": v.std(ddof=1) / np.sqrt(len(v)), "sd_gain": v.std(ddof=1)}


def load(work: Path, name: str) -> Rows:
    """Return a cell, and stop when it is not complete."""
    path = work / (name.replace("|", "__").replace(" ", "_") + ".jsonl")
    plain_errors.need(path)
    rows, want = run.read(work, name), run.cells(pw.settings())[name]["datasets"]
    if len(rows) != want:
        raise SystemExit(f"{path} holds {len(rows)} of {want} datasets; run.py all goes on where it stopped")
    return rows


def power(work: Path, names: list[str]) -> pd.DataFrame:
    """Count how often the study's procedure reports a gain: any of the five models, and each one."""
    out = []
    for name in names:
        _, world, _, g = name.split("|")
        rows = load(work, name)
        one = {"world": world, "true_gain": float(g), "datasets": len(rows)}
        out.append(
            one
            | {"model": "any"}
            | columns("passes", [any(pm.passes(r[m]) for m in FIVE) for r in rows])
            | columns("above_zero", [any(r[m][1] > 0 for m in FIVE) for r in rows])
            | {"best_gain_at_most_published": 100 * np.mean([max(r[m][0] for m in FIVE) <= BEST for r in rows])}
        )
        out += [
            one
            | {"model": m}
            | columns("passes", [pm.passes(r[m]) for r in rows])
            | columns("above_zero", [r[m][1] > 0 for r in rows])
            | gain([r[m][0] for r in rows])
            for m in FIVE
        ]
    return pd.DataFrame(out)


def designs(work: Path, names: list[str]) -> pd.DataFrame:
    """(c) alone in each design, under the study's bar and with the interval alone."""
    out = []
    for name in names:
        _, change, d, g = name.split("|")
        rows = load(work, name)
        out.append(
            {"change": change, "departments": int(d), "true_gain": float(g), "datasets": len(rows)}
            | columns("passes", [pm.passes(r["c"]) for r in rows])
            | columns("above_zero", [r["c"][1] > 0 for r in rows])
            | gain([r["c"][0] for r in rows])
            | {"known_gain": np.mean([r["known_all"][0] - r["known_z"][0] for r in rows])}
        )
    return pd.DataFrame(out).sort_values(["change", "true_gain", "departments"])


def detectable(work: Path) -> pd.DataFrame:
    """Return the realised gain found 4 times in 5: by the published shortcut (errors shifted) and by the true gains."""
    cells = {g: load(work, f"power|today|18|{g}") for g in GAINS}
    out = []
    for m in FIVE:
        row: Record = {"model": m, "published": PUBLISHED[m]}
        shown = [float(np.mean([r[m][0] for r in cells[g]])) for g in GAINS]
        found = [float(np.mean([pm.passes(r[m]) for r in cells[g]])) for g in GAINS]
        reached = max(found) >= POWER
        row["realised_gain_at_80"] = np.interp(POWER, found, shown) if reached else np.nan
        row["true_gain_at_80"] = np.interp(POWER, found, [float(g) for g in GAINS]) if reached else np.nan
        for g in ("0", "1"):
            mean = np.mean([r[m][0] for r in cells[g]])
            needed = np.sort([max(pm.BAR - (r[m][0] - mean), mean - r[m][1]) for r in cells[g]])
            row[f"shortcut_at_true_gain_{g}"] = needed[int(np.ceil(POWER * len(needed))) - 1]
        out.append(row)
    found = [float(np.mean([any(pm.passes(r[m]) for m in FIVE) for r in cells[g]])) for g in GAINS]
    out.append({"model": "any", "true_gain_at_80": np.interp(POWER, found, [float(g) for g in GAINS])})
    return pd.DataFrame(out)


def folds(work: Path) -> pd.DataFrame:
    """Whole departments left out against random folds, on the same datasets."""
    out = []
    for g in ("0", "0.5", "1", "2"):
        both = {
            "department": load(work, f"power|today|18|{g}")[:200],
            "random": load(work, f"random folds|today|18|{g}"),
        }
        for how, rows in both.items():
            models: dict[str, list[str]] = {"any": FIVE} | {m: [m] for m in FIVE}
            if how == "random":
                models |= {"cre": ["cre"], "any or cre": [*FIVE, "cre"]}
            for name, ms in models.items():
                row = {"true_gain": float(g), "folds": how, "model": name, "datasets": len(rows)}
                row |= columns("passes", [any(pm.passes(r[m]) for m in ms) for r in rows])
                if how == "random":
                    row["passes_interval_by_place"] = share([any(pm.passes(r[m], 3) for m in ms) for r in rows])[0]
                out.append(row | (gain([r[ms[0]][0] for r in rows]) if len(ms) == 1 else {}))
    return pd.DataFrame(out)


def matched(work: Path) -> pd.DataFrame:
    """Power when both kinds of folds find 5% at a true gain of 0, judged by the gain; bootstrap over datasets."""
    rng, out = np.random.default_rng(1), []
    sets = {"best of the five": FIVE, "c": ["c"], "d": ["d"], "el": ["el"]}
    cells = {
        g: (load(work, f"power|today|18|{g}")[:200], load(work, f"random folds|today|18|{g}"))
        for g in ("0", "0.5", "1")
    }
    for name, ms in sets.items():
        s = {g: np.array([[max(r[m][0] for m in ms) for r in rows] for rows in pair]) for g, pair in cells.items()}
        for g in ("0.5", "1"):

            def found(zero: np.ndarray, more: np.ndarray) -> list[float]:
                return [100 * float(np.mean(more[k] > np.quantile(zero[k], 0.95))) for k in (0, 1)]

            boot = []
            for _ in range(2000):
                i, j = rng.integers(0, 200, (2, 200))
                boot.append(found(s["0"][:, i], s[g][:, j]))
            b, p = np.array(boot), found(s["0"], s[g])
            row: Record = {"model": name, "true_gain": float(g)}
            for k, v, q in (
                ("department", b[:, 0], p[0]),
                ("random", b[:, 1], p[1]),
                ("difference", b[:, 0] - b[:, 1], p[0] - p[1]),
            ):
                row |= {k: q, f"{k}_low": np.quantile(v, 0.025), f"{k}_high": np.quantile(v, 0.975)}
            out.append(row)
    return pd.DataFrame(out)


def planted(work: Path) -> pd.DataFrame:
    """Score the predictor that knows the coefficients, at true gains of 0 and 2."""
    out = []
    for g in ("0", "2"):
        rows = [r["planted"] for r in load(work, f"power|today|18|{g}")]
        one = {"true_gain": float(g), "datasets": len(rows)}
        out.append(one | gain([r[0] for r in rows]) | columns("passes", [pm.passes(r) for r in rows]))
    return pd.DataFrame(out)


def main(argv: list[str]) -> None:
    """Write every table."""
    work = Path(argv[0])
    names = list(run.cells(pw.settings()))
    of = {q: [n for n in names if n.startswith(f"{q}|")] for q in ("power", "design")}
    tables: dict[str, Callable[[], pd.DataFrame]] = {
        "power": lambda: power(work, of["power"]),
        "designs": lambda: designs(work, of["design"]),
        "detectable": lambda: detectable(work),
        "folds": lambda: folds(work),
        "folds_same_false_finds": lambda: matched(work),
        "planted": lambda: planted(work),
    }
    ready = {name: make() for name, make in tables.items()}  # nothing is written unless every cell is there
    for name, t in ready.items():
        t.round(3).to_csv(pw.HERE / f"{name}.csv", index=False)
        sys.stdout.write(f"{name}.csv: {len(t)} rows\n")


if __name__ == "__main__":
    main(sys.argv[1:])
