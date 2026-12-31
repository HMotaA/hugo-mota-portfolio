"""Model (c) with the graph triangulated again in each fold, beside the published reading (RULE.md, computed after).

From the project folder, WORK being a folder outside the repository (it holds municipal predictions):
    python docs/checks/fold-graph/graph_fits.py first WORK     the study's fit in 18 folds of 4 runs, 3 minutes each
    python docs/checks/fold-graph/graph_fits.py second WORK    the same fits again from a far start
    python docs/checks/fold-graph/graph_fits.py tables WORK    scores.csv, gap_map.csv, folds.csv and summary.json
Both steps of fits use 2 processes and go on where they stopped.
"""

import json
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(ROOT)]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plain_errors  # noqa: E402 - a missing file or argument is told in one line

from src import compare, gap_map, geo2018, sensitivity  # noqa: E402
from src import predict_base as pb  # noqa: E402
from src.predict_glmm import model_c  # noqa: E402
from src.rlog import run_rscript  # noqa: E402
from src.themes import load_config  # noqa: E402

PROCESSES = 2
CAP_KM = 100
HALF = 0.5
SAME = 0.1  # points: the largest move of a prediction that still counts as the same answer
RUNS = ("base", "sin_divididos", "ventana_2009", "cota_superior")  # docs/rule-sensitivity.md
CLASSES = ["mas", "menos", "ninguno"]
Frames = tuple[pd.DataFrame, pd.DataFrame]


def data_of(run: str) -> pd.DataFrame:
    """Return the input table of one run: the published one ("base") or one of the three sensitivity runs."""
    parents = set(pd.read_csv(ROOT / "data/crosswalk/crosswalk_2018_to_2002.csv")["cod_padre_2018"])
    return sensitivity.variants(pd.read_csv(ROOT / "data/derived/dataset_dev.csv"), parents)[run]


def geo() -> pd.DataFrame:
    """Return the centres of the municipalities."""
    return pd.read_csv(ROOT / "data/derived/geo_2002.csv")


def frames(run: str, dept: int) -> Frames:
    """Return the training and held-out rows of one fold, as in src/compare.py."""
    return pb.fold_frames(data_of(run), geo(), load_config(ROOT / "config/themes.json"), dept)


def again(ids: set[int]) -> pd.DataFrame:
    """Triangulate the centres of these municipalities only."""
    g = geo()
    return geo2018.neighbours(g[g["muni_2002"].isin(ids)].reset_index(drop=True))


def study_graph() -> pd.DataFrame:
    """Return the study's graph of all 331 municipalities."""
    return pd.read_csv(ROOT / "data/derived/vecinos_2002.csv")


def dropped(ids: set[int]) -> pd.DataFrame:
    """Return the study's graph without the edges that touch a municipality outside `ids`."""
    e = study_graph()
    return e[e["muni_a"].isin(ids) & e["muni_b"].isin(ids)]


def save(table: pd.DataFrame, path: Path) -> None:
    """Write a file whole or not at all."""
    part = path.with_suffix(".part")
    table.to_csv(part, index=False)
    part.replace(path)


def first(job: tuple[str, int, Path]) -> str:
    """Fit one fold with the study's own function and the new graph."""
    run, dept, work = job
    tr, te = frames(run, dept)
    with tempfile.TemporaryDirectory() as tmp:
        again(set(tr["muni_2002"])).to_csv(Path(tmp) / "nb.csv", index=False)
        p = model_c(tr, te, ROOT / "src/glmm_pred.R", Path(tmp) / "nb.csv")
    keep = {c: te[c].to_numpy() for c in ("muni_2002", "y", "n")}
    save(p.assign(modelo="c", departamento=dept, **keep), work / f"{run}_{dept}.csv")
    return run


def from_start(job: tuple[str, int, Path, str]) -> str:
    """Fit one fold of a run from the named start; keep the criterion and the SDs."""
    run, dept, work, start = job
    tr, te = frames(run, dept)
    xtr, xte = pb.standardise(tr, te, pb.INPUTS)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        keys = ["muni_2002", "departamento", "y", "n"]
        for part, x, name in ((tr, xtr, "tr"), (te, xte, "te")):
            part[keys].join(pd.DataFrame(x, columns=pb.INPUTS)).to_csv(t / f"{name}.csv", index=False)
        again(set(tr["muni_2002"])).to_csv(t / "nb.csv", index=False)
        files = [str(t / f"{n}.csv") for n in ("tr", "te", "nb", "out")]
        run_rscript(["Rscript", str(HERE / "second_start.R"), *files, ",".join(pb.INPUTS), start])
        o = pd.read_csv(t / "out.csv")
    p = pb.interval(o["eta"].to_numpy(), np.sqrt(o["var"].to_numpy()))
    more = o[["reml", "sd_dep", "sd_muni", "sd_map"]]
    save(p.join(more).assign(muni_2002=te["muni_2002"].to_numpy()), work / f"{start}_{run}_{dept}.csv")
    return f"{start} {run}"


def fits(step: str, work: Path) -> None:
    """Run every missing fit of a step."""
    os.environ.update(dict.fromkeys(compare.THREAD_VARS, "1"))
    depts = sorted(int(d) for d in data_of("base")["departamento"].unique())
    with ProcessPoolExecutor(PROCESSES) as pool:
        if step == "first":
            runs = [(r, d) for r in RUNS for d in depts]
            todo = [pool.submit(first, (r, d, work)) for r, d in runs if not (work / f"{r}_{d}.csv").exists()]
        else:
            runs = [(r, d) for r in RUNS for d in depts if not (work / f"far_{r}_{d}.csv").exists()]
            todo = [pool.submit(from_start, (r, d, work, "far")) for r, d in runs]
        for i, one in enumerate(as_completed(todo), 1):
            sys.stdout.write(f"{i}/{len(todo)} {one.result()}\n")
            sys.stdout.flush()


def model_b(run: str) -> pd.DataFrame:
    """Return the baseline's held-out predictions in one run."""
    parts = []
    for dept in sorted(data_of(run)["departamento"].unique()):
        tr, te = frames(run, dept)
        keep = {c: te[c].to_numpy() for c in ("muni_2002", "y", "n")}
        parts.append(pb.model_b(tr, te).assign(modelo="b", departamento=dept, **keep))
    return pd.concat(parts, ignore_index=True)


def score(c: pd.DataFrame, b: pd.DataFrame) -> dict[str, Any]:
    """Score (c) and compare it with (b) by the study's own code."""
    pred, models = pd.concat([c, b], ignore_index=True), compare.MODELS
    compare.MODELS = ["b", "c"]
    try:
        s, g = compare.scores(pred), compare.compare(pred, pb.SEED)
    finally:
        compare.MODELS = models
    out: dict[str, Any] = s.set_index("modelo").loc["c"].to_dict() | g.set_index("modelo").loc["c"].to_dict()
    return out


def published_c() -> pd.DataFrame:
    """Return (c)'s published predictions with the counts of the input table (the public file hides some)."""
    p = pd.read_csv(ROOT / "reports/prediccion/predicciones.csv")
    p = p[p["modelo"] == "c"].drop(columns=["y", "n"])
    d = data_of("base")[["muni_2002", sensitivity.TARGET, "hogares"]]
    return p.merge(d.rename(columns={sensitivity.TARGET: "y", "hogares": "n"}), on="muni_2002", validate="one_to_one")


def losses(ids: set[int]) -> dict[str, float]:
    """Count the training municipalities that lose neighbours when edges are dropped; count both graphs' edges."""
    count = {}
    for name, graph in (("full", study_graph()), ("dropped", dropped(ids)), ("again", again(ids))):
        e = graph[graph["km"] <= CAP_KM]
        count[name] = pd.concat([e["muni_a"], e["muni_b"]]).value_counts().reindex(sorted(ids), fill_value=0)
    gone = 1 - count["dropped"] / count["full"]
    return {
        "lose_any_percent": 100 * float((gone > 0).mean()),
        "lose_over_half_percent": 100 * float((gone > HALF).mean()),
        "lose_all": int((gone == 1).sum()),
        "edges_dropped": int(count["dropped"].sum() // 2),
        "edges_again": int(count["again"].sum() // 2),
    }


def second_start(run: str, c: pd.DataFrame, work: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Compare both starts; where they part, keep the fit with the lower REML."""
    moved, better = [], 0
    out = c.set_index("muni_2002").copy()
    for dept in sorted(c["departamento"].unique()):
        far = pd.read_csv(work / f"far_{run}_{dept}.csv").set_index("muni_2002")
        gap = float((100 * (far["pred"] - out.loc[far.index, "pred"])).abs().max())
        moved.append(gap)
        if gap <= SAME:
            continue
        usual = work / f"usual_{run}_{dept}.csv"
        if not usual.exists():
            from_start((run, int(dept), work, "usual"))
        if far["reml"].iloc[0] < pd.read_csv(usual)["reml"].iloc[0]:
            better += 1
            out.loc[far.index, ["pred", "lo", "hi"]] = far[["pred", "lo", "hi"]]
    found = {"folds": len(moved), "largest_move_points": round(max(moved), 4),
             "folds_that_part": sum(m > SAME for m in moved), "folds_where_far_start_is_better": better}  # fmt: skip
    return out.reset_index(), found


def flags(new: pd.DataFrame, old: pd.DataFrame) -> pd.DataFrame:
    """Count the development municipalities in each pair of gap-map classes: published, and with the other graph."""
    a, b = (
        gap_map.gap_table(x.sort_values("muni_2002").reset_index(drop=True).assign(conjunto="d")) for x in (old, new)
    )
    rows = []
    for level, col in ((90, "marca"), (95, "marca_95")):
        t = pd.crosstab(a[col], b[col]).reindex(index=CLASSES, columns=CLASSES, fill_value=0)
        rows += [{"level": level, "published": i, "triangulated_again": j, "municipalities": int(t.loc[i, j])}
                 for i in CLASSES for j in CLASSES]  # fmt: skip
    return pd.DataFrame(rows)


def tables(work: Path) -> None:
    """Write the four files; stop unless the published rows come back from the same code."""
    depts = sorted(int(d) for d in data_of("base")["departamento"].unique())
    plain_errors.need(
        *(work / f"{r}_{d}.csv" for r in RUNS for d in depts),
        *(work / f"far_{r}_{d}.csv" for r in RUNS for d in depts),
    )
    new = {r: pd.concat([pd.read_csv(work / f"{r}_{d}.csv") for d in depts], ignore_index=True) for r in RUNS}
    summary: dict[str, Any] = {"starts": {}}
    for r in RUNS:
        new[r], summary["starts"][r] = second_start(r, new[r], work)
    places = sensitivity.ROUND_SCORES | {k: 2 for k in ("mejora_vs_b", "ic_inf", "ic_sup")}
    old_c, known = (
        published_c(),
        pd.read_csv(ROOT / "reports/sensibilidad/puntajes.csv").set_index(["corrida", "modelo"]),
    )
    parts = [pd.read_csv(ROOT / f"reports/{folder}/comparacion.csv") for folder in ("prediccion", "sensibilidad")]
    gains = pd.concat([parts[0].assign(corrida="base"), parts[1]]).set_index(["corrida", "modelo"])
    b = {r: model_b(r) for r in RUNS}
    control = score(old_c, b["base"])
    rows = []
    for r in RUNS:
        shown = (
            known.loc[(r, "c")].to_dict()
            | gains.loc[(r, "c"), ["mejora_vs_b", "ic_inf", "ic_sup", "supera_b"]].to_dict()
        )
        if r == "base":
            for k, digits in places.items():
                if abs(control[k] - shown[k]) > 0.5 * 10.0**-digits + 1e-9:
                    raise ValueError(f"the published row does not come back: {k}")
        base_error = (100 * (b[r]["pred"] - b[r]["y"] / b[r]["n"])).abs().mean()
        if abs(base_error - known.loc[(r, "b"), "mae_municipio"]) > 0.005 + 1e-9:
            raise ValueError(f"the published error of (b) does not come back in {r}")
        rows += [{"run": r, "graph": "edges dropped (published)"} | shown,
                 {"run": r, "graph": "triangulated again (computed after)"} | score(new[r], b[r])]  # fmt: skip
    pd.DataFrame(rows).round(places).to_csv(HERE / "scores.csv", index=False)
    flags(new["base"], old_c).to_csv(HERE / "gap_map.csv", index=False)

    both = old_c.merge(new["base"], on="muni_2002", suffixes=("_old", "_new"), validate="one_to_one")
    miss = {k: (100 * (both[f"pred_{k}"] - both["y_old"] / both["n_old"])).abs() for k in ("old", "new")}
    by_fold = (miss["old"] - miss["new"]).groupby(both["departamento_old"]).sum()
    shift = (100 * (both["pred_old"] - both["pred_new"])).abs().groupby(both["departamento_old"]).mean()
    summary["one_fold_holds_nine_tenths"] = bool(by_fold.max() >= 0.9 * by_fold.sum() > 0)
    everyone = set(old_c["muni_2002"])
    lost = pd.DataFrame(
        {d: losses(everyone - set(old_c.loc[old_c["departamento"] == d, "muni_2002"])) for d in depts}
    ).T
    summary["spearman_loss_and_change"] = round(float(lost["lose_any_percent"].corr(shift, method="spearman")), 2)
    for k in ("edges_dropped", "edges_again"):
        summary[k] = [int(lost[k].min()), int(lost[k].max())]
    lost = lost.drop(columns=["edges_dropped", "edges_again"])
    listed = lost.sort_values("lose_any_percent", ascending=False).round(0).astype(int)
    listed.insert(0, "fold", range(1, len(listed) + 1))  # an order of size, not a code
    listed.to_csv(HERE / "folds.csv", index=False)
    (HERE / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    step, folder = sys.argv[1], Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    if step == "tables":
        tables(folder)
    elif step in ("first", "second"):
        fits(step, folder)
    else:
        raise SystemExit(f"unknown step {step}: first, second or tables")
