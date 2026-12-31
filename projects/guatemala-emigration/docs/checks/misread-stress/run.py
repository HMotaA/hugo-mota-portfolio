"""Do the study's findings survive misread 2002 values? Plant them, run the pipeline again, count (RULE.md).

From the project root; <scratch> is a folder outside the repository, with one small file per planted set:
  .venv/bin/python docs/checks/misread-stress/run.py zero  <scratch>          no planted error: the published numbers
  .venv/bin/python docs/checks/misread-stress/run.py plant <scratch> [HH:MM]  every planned set, 4 processes, resumable
  .venv/bin/python docs/checks/misread-stress/run.py check <scratch>          planted sets fitted again with mgcv (R)
  .venv/bin/python docs/checks/misread-stress/run.py signal <scratch>         finding 1, an input that knows the outcome
  .venv/bin/python docs/checks/misread-stress/run.py table <scratch>          at_135.csv, needed.csv and more
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json
import os
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from typing import Any

import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

for _name in ("OPENBLAS", "OMP", "MKL", "NUMBA"):
    os.environ[f"{_name}_NUM_THREADS"] = "1"
os.environ["VECLIB_MAXIMUM_THREADS"] = "1"

import numpy as np  # noqa: E402 - one thread per process must be set first
import pandas as pd  # noqa: E402
from sklearn.metrics import adjusted_rand_score  # noqa: E402

sys.path[:0] = [".", str(Path(__file__).parent)]
import findings  # noqa: E402
import plant  # noqa: E402

from src import part2  # noqa: E402
from src import predict_base as pb  # noqa: E402
from src.predict_glmm import model_c  # noqa: E402
from src.rlog import run_rscript  # noqa: E402

HERE = Path(__file__).parent
PROCESSES = 4
CURVE = (540, 1350, 2700, 5400, 15428)
THEMES = ("Age", "Education", "Farm", "Housing", "Identity", "Labour", "Services", "Urban")
ARMS = ("random", "hidden", *(f"theme-{t}" for t in THEMES), "digit", "dropped", "row")
PARTS = {"part2": findings.part_two, "prediction": findings.prediction, "types": findings.types}
FINDINGS = {"1": "prediction", "2": "part2", "2b": "part2", "2c": "part2", "3": "part2", "4": "types"}
Job = tuple[str, str, int, int]


def jobs() -> list[Job]:
    """Return every planned set (part, arm, errors, repeat), in the order they run."""
    themes = [f"theme-{t}" for t in THEMES]
    out: list[Job] = []

    def add(part: str, arms: list[str], counts: tuple[int, ...], repeats: int) -> None:
        out.extend((part, a, n, r) for r in range(repeats) for n in counts for a in arms)

    add("part2", ["random", "hidden"], (135,), 200)
    add("part2", themes, (135,), 25)
    add("prediction", ["random", "hidden"], (135,), 12)
    add("prediction", themes, (135,), 2)
    add("part2", ["random", "hidden"], CURVE, 50)
    add("part2", ["digit", "dropped", "row"], (135, *CURVE), 50)
    add("types", ["random", "hidden"], (135,), 40)
    add("types", themes, (135,), 5)
    add("prediction", ["random"], CURVE[::-1], 3)
    add("types", ["random", "hidden"], CURVE, 10)
    add("types", ["digit", "dropped", "row"], (135, *CURVE), 10)
    return out


@cache
def inputs() -> plant.Census:
    """Return the census inputs, read once per process."""
    return plant.census()


def planted(arm: str, count: int, repeat: int) -> np.ndarray:
    """Return the values of one planted set."""
    theme = arm.removeprefix("theme-") if arm.startswith("theme-") else ""
    kind = arm if arm in plant.KINDS else ""
    return plant.plant(inputs(), count, arm == "hidden" or bool(theme), plant.stream(arm, count, repeat), theme, kind)


def one(job: tuple[str, Job, float]) -> str:
    """Plant one set, compute its findings and save them; a finished file, or a late start, is skipped."""
    folder, (part, arm, count, repeat), stop = job
    path = Path(folder) / f"{part}_{arm}_{count}_{repeat:03d}.json"
    if path.exists():
        return "kept"
    if time.time() > stop:
        return "late"
    c = inputs()
    v = planted(arm, count, repeat)
    wrong = v != c.values
    size = np.abs(v - c.values)[wrong] / np.maximum(c.values[wrong], 1)
    row: dict[str, Any] = {"part": part, "arm": arm, "count": count, "repeat": repeat, "planted": int(wrong.sum()),
                           "median_change": float(np.median(size)), "over_half": float(np.mean(size > 0.5))}
    try:
        row |= PARTS[part](plant.table(c, v))
    except (ValueError, np.linalg.LinAlgError) as reason:
        row["failed"] = f"{type(reason).__name__}: {reason}"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(row, default=float), encoding="utf-8")
    tmp.rename(path)
    return "failed" if "failed" in row else "done"


def run(folder: Path, until: str) -> None:
    """Run every planned set that has no file yet, until the given time of day."""
    stop = time.mktime(time.strptime(time.strftime("%Y-%m-%d ") + until, "%Y-%m-%d %H:%M"))
    with ProcessPoolExecutor(max_workers=PROCESSES) as pool:
        got = list(pool.map(one, [(str(folder), j, stop) for j in jobs()]))
    print({k: got.count(k) for k in sorted(set(got))})


def published_types() -> np.ndarray:
    """Return the published type of each development municipality."""
    types = pd.read_csv("reports/tipos_municipios/asignacion.csv")
    return types[types["muestra"] == "desarrollo"].sort_values("muni_2002")["tipo"].to_numpy()


def zero(folder: Path) -> None:
    """Plant nothing: every published number must come back, or the script stops."""
    c = inputs()
    data = plant.table(c, c.values)
    pd.testing.assert_frame_equal(data, pd.read_csv("data/derived/dataset_dev.csv"), check_dtype=False)
    two, four = findings.part_two(data), findings.types(data)
    one_ = findings.prediction(data, with_e=True)
    shown = pd.read_csv("reports/part2_models.csv").set_index(["modelo", "termino"])["estimado"]
    mine = pd.DataFrame(two["table"]).set_index("term")["b"]
    worst = max(abs(mine[t] - shown[theme, t]) for theme, own in part2.NODES.items() for t in own)
    gains = pd.read_csv("reports/prediccion/comparacion.csv").set_index("modelo")["mejora_vs_b"]
    apart = {m: round(abs(g - gains[m]), 4) for m, g in one_["gains"].items()}
    same = len(set(zip(published_types().tolist(), four["labels_2"], strict=True))) == 2  # noqa: PLR2004 - one label per type
    out = {
        "largest_gap_part2": round(float(worst), 6), "gap_of_each_gain": {m: round(g, 2) for m, g in apart.items()},
        "same_two_types": same,
        "urban": round(two["urban"], 4), "urban_slope_high": round(float(two["urban_slope_high"]), 4),
        "least_holm_jack": round(two["least_holm_jack"], 4), "ari_2": four["ari_2"],
        "gains": {m: round(g, 2) for m, g in one_["gains"].items()},
        "best_ari_passing": four["best_ari_passing"],
        "changed": {f: bool({**one_, **two, **four}[f"changed_{f}"]) for f in FINDINGS},
    }
    print(json.dumps(out, indent=1))
    slack = {m: 0.02 if m.startswith("e") else 0.01 for m in apart}
    if worst > 1e-3 or any(apart[m] > slack[m] + 0.005 for m in apart) or not same or any(out["changed"].values()):  # noqa: PLR2004 - RULE.md; the page prints two decimals
        raise ValueError("the published numbers do not come back")
    (HERE / "zero.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    del folder


def random_slope(frame: pd.DataFrame, terms: list[str]) -> float:
    """Return the first term's estimate from the study's R script with a slope per department, which writes one row."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        frame.to_csv(t / "d.csv", index=False)
        (t / "s.tsv").write_text(f"Urban\t{','.join(terms)}\n", encoding="utf-8")
        script = "docs/checks/cluster-intervals/slopes.R"
        run_rscript(["Rscript", script, str(t / "d.csv"), str(t / "s.tsv"), str(t / "o.csv")])
        return float(pd.read_csv(t / "o.csv")["estimado"].iloc[0])


def check(folder: Path) -> None:
    """Fit planted sets again with the study's own R scripts and with the full search; print the largest gaps."""
    c, rows = inputs(), []
    geo, config = findings.shared()
    for arm, count in (("random", 135), ("theme-Urban", 135), ("random", 5400)):
        data = plant.table(c, planted(arm, count, 0))
        fast = findings.part_two(data)
        frame = part2.model_frame(data, geo, config)
        terms = part2.theme_terms("Urban", [])
        slow = part2.fit(frame, [("Urban", terms)], Path("src/glmm.R"), "gam").iloc[0]
        rows.append({"arm": arm, "count": count, "fit": "Urban", "gap": abs(slow["estimado"] - fast["urban"])})
        rows.append({"arm": arm, "count": count, "fit": "Urban, random slope",
                     "gap": abs(random_slope(frame, terms) - fast["urban_slope"])})
        tr, te = pb.fold_frames(data, geo, config, 18)
        full = findings.predict_ml.model_d(tr, te)[0]["pred"]
        rows.append({"arm": arm, "count": count, "fit": "boosting, one fold",
                     "gap": float((full - findings.boosted(tr, te)["pred"]).abs().max())})
        mgcv = model_c(tr, te, Path("src/glmm_pred.R"), Path(findings.NEIGHBOURS))["pred"]
        rows.append({"arm": arm, "count": count, "fit": "model c, one fold",
                     "gap": float((mgcv - findings.multilevel(tr, te)["pred"]).abs().max())})
        print(pd.DataFrame(rows[-4:]).to_string(header=False), flush=True)
    pd.DataFrame(rows).round(6).to_csv(HERE / "second_fit.csv", index=False)
    del folder


def signal(folder: Path) -> None:
    """Replace the urban share by one that follows the outcome: finding 1 must then change."""
    c = inputs()
    v, place = c.values.copy(), {name: j for j, name in enumerate(c.columns)}
    counts = c.target.sort_values("muni_2002")
    rank = (counts["hogares_emig_2008_2018"] / counts["hogares"]).rank(pct=True).to_numpy()
    v[:, place["a1__urbana"]] = np.round(rank * v[:, place["a1__poblacion_total"]])
    got = findings.prediction(plant.table(c, v))
    print(got)
    if not got["changed_1"]:
        raise ValueError("an input that knows the outcome does not change finding 1")
    out = {"changed": True, "gains": {m: round(g, 1) for m, g in got["gains"].items()}}
    (HERE / "signal.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    del folder


def wilson(hits: int, n: int) -> tuple[float, float]:
    """Return the 95% Wilson interval of a share."""
    z = 1.959963984540054
    p, d = hits / n, 1 + z * z / n
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    mid = (p + z * z / (2 * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def verdict(low: float, high: float) -> str:
    """Return the rule's word for one placement."""
    return "survives" if high < 0.1 else "does not" if low > 0.1 else "not settled"  # noqa: PLR2004 - RULE.md


def rows_of(folder: Path) -> pd.DataFrame:
    """Return every finished set."""
    return pd.DataFrame([json.loads(p.read_text(encoding="utf-8")) for p in plain_errors.files(folder, "*_*_*.json")])


def counted(got: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Return, per finding and group, in how many sets it changed, with the Wilson interval."""
    rows = []
    for finding, part in FINDINGS.items():
        mine = got[(got["part"] == part) & got[f"changed_{finding}"].notna()]
        for key, g in mine.groupby(by, sort=True):
            hits = int(g[f"changed_{finding}"].astype(bool).sum())
            low, high = wilson(hits, len(g))
            rows.append({"finding": finding, **dict(zip(by, key, strict=True)), "planted": round(g["planted"].mean()),
                         "sets": len(g), "changed": hits, "share": hits / len(g), "low": low, "high": high})
    return pd.DataFrame(rows)


def needed(curve: pd.DataFrame) -> pd.DataFrame:
    """Return the smallest number of errors tried at which each finding changed in 10% and in half of the sets."""
    rows = []
    for (finding, arm), g in curve.groupby(["finding", "arm"], sort=True):
        first = [g.loc[g["share"] >= bar, "count"].min() for bar in (0.1, 0.5)]
        words = ["not reached" if np.isnan(x) else "all" if x == CURVE[-1] else f"{x:,.0f}" for x in first]
        rows.append({"finding": finding, "arm": arm, "in_10_percent": words[0], "in_half": words[1],
                     "largest_share": round(float(g["share"].max()), 2), "fewest_sets": int(g["sets"].min())})
    return pd.DataFrame(rows)


def table(folder: Path) -> None:
    """Write at_135.csv, curve.csv and planted.csv."""
    got = rows_of(folder)
    if "failed" in got:
        print("failed:", got["failed"].notna().sum())
    got["placement"] = got["arm"].str.replace(r"-.*", "", regex=True)
    at = got[(got["count"] == 135) & ~got["arm"].isin(plant.KINDS)]  # noqa: PLR2004 - the bound of reread/
    main = counted(at, ["placement"])
    whole = counted(at.assign(placement="all three"), ["placement"])
    main = pd.concat([main, whole[whole["finding"] == "1"]], ignore_index=True)
    main["verdict"] = [verdict(a, b) for a, b in zip(main["low"], main["high"], strict=True)]
    main.round(4).to_csv(HERE / "at_135.csv", index=False)
    counted(at[at["placement"] == "theme"], ["arm"]).round(4).to_csv(HERE / "themes.csv", index=False)
    curve = counted(got[got["placement"] != "theme"], ["arm", "count"])
    curve.round(4).to_csv(HERE / "curve.csv", index=False)
    needed(curve).to_csv(HERE / "needed.csv", index=False)
    size = got.groupby(["placement", "count"]).agg(
        sets=("planted", "size"), planted=("planted", "mean"), median_change=("median_change", "median"),
        over_half=("over_half", "mean"),
    )
    size.round(3).reset_index().to_csv(HERE / "planted.csv", index=False)
    if "labels_2" in got:
        mine = published_types()
        got["same_types"] = [adjusted_rand_score(mine, x) if isinstance(x, list) else np.nan for x in got["labels_2"]]
    names = ["urban", "urban_high", "urban_slope_high", "least_holm_jack", "ari_2", "best_ari_passing", "same_types"]
    gains = got["gains"].apply(lambda g: g if isinstance(g, dict) else {}).apply(pd.Series).add_prefix("gain_")
    wide = pd.concat([got[["placement", "count", *names]], gains], axis=1)
    long = wide.melt(["placement", "count"], var_name="measure").dropna()
    q = long.groupby(["measure", "placement", "count"])["value"].quantile([0, 0.025, 0.5, 0.975, 1]).unstack()
    q.columns = ["min", "p2_5", "median", "p97_5", "max"]
    q[q.index.get_level_values("measure").str.startswith("gain_")] = q.round(2)  # as published (D-40)
    q.round(4).reset_index().to_csv(HERE / "measures.csv", index=False)
    print(main.round(3).to_string(), "\n", pd.read_csv(HERE / "curve.csv").to_string())


def main() -> None:
    """Run the part named on the command line."""
    if len(sys.argv) < 3 or sys.argv[1] not in {"zero", "plant", "check", "signal", "table"}:  # noqa: PLR2004 - part and folder
        raise SystemExit(__doc__)
    folder = Path(sys.argv[2]).expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "plant":
        run(folder, sys.argv[3] if len(sys.argv) > 3 else "23:59")  # noqa: PLR2004 - the optional time
    else:
        {"zero": zero, "check": check, "signal": signal, "table": table}[sys.argv[1]](folder)


if __name__ == "__main__":
    main()
