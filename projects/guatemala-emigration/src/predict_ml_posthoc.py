"""Post-hoc model (d) tuned on municipality MAE (brief B-054, T-006): labelled post hoc, computed after."""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.special import logit

from src import compare as cmp
from src import predict_base as pb
from src.cli import arguments
from src.predict_ml import DEPTHS, MAX_TREES, STEP, _gbm, _two_rows
from src.themes import load_config

LABEL = "d_mae"
NOTE = "post hoc, computed after"
WORKERS = 18


def inner_paths(tr: pd.DataFrame) -> tuple[dict[int, np.ndarray], dict[int, np.ndarray]]:
    """Inner leave-one-department-out: pooled municipality MAE (points) and held-out logits per depth and count."""
    x, k, n, dep = tr[pb.INPUTS].to_numpy(), tr["y"].to_numpy(), tr["n"].to_numpy(), tr["departamento"].to_numpy()
    counts = np.arange(STEP, MAX_TREES + 1, STEP)
    err = {d: np.zeros(len(counts)) for d in DEPTHS}
    eta = {d: np.zeros((len(counts), len(tr))) for d in DEPTHS}
    for g in sorted(set(dep.tolist())):
        inn, out = dep != g, dep == g
        for d in DEPTHS:
            xs, ys, ws = _two_rows(x[inn], k[inn], n[inn])
            m = _gbm(d, MAX_TREES).fit(xs, ys, sample_weight=ws)
            for j, p in enumerate(m.staged_predict_proba(x[out])):
                if (j + 1) % STEP == 0:
                    i = (j + 1) // STEP - 1
                    q = np.clip(p[:, 1], 1e-12, 1 - 1e-12)
                    err[d][i] += float(np.sum(np.abs(100 * (q - k[out] / n[out]))))
                    eta[d][i, out] = logit(q)
    return {d: err[d] / len(tr) for d in DEPTHS}, eta


def model_d_mae(tr: pd.DataFrame, te: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Predict (d) with depth and tree count at the lowest inner MAE over the grid; ties to fewer trees, depth 2."""
    mae, eta = inner_paths(tr)
    counts = np.arange(STEP, MAX_TREES + 1, STEP)
    _, i, depth = min((mae[d][i], i, d) for d in DEPTHS for i in range(len(counts)))
    k, n = tr["y"].to_numpy(), tr["n"].to_numpy()
    sd = float(np.std(pb.emp_logit(k, n) - eta[depth][i], ddof=1))
    xs, ys, ws = _two_rows(tr[pb.INPUTS].to_numpy(), k, n)
    m = _gbm(depth, int(counts[i])).fit(xs, ys, sample_weight=ws)
    q = np.clip(m.predict_proba(te[pb.INPUTS].to_numpy())[:, 1], 1e-12, 1 - 1e-12)
    notes = {"depth": depth, "trees": int(counts[i]), "mae_interna": round(float(mae[depth][i]), 6)}
    return pb.interval(logit(q), sd), notes


def run_fold(args: tuple[Any, ...]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Run the post-hoc (d) for one held-out department; long rows labelled d_mae and the tuning notes."""
    data_csv, geo_csv, themes_json, dept = args
    tr, te = pb.fold_frames(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)), dept)
    out, notes = model_d_mae(tr, te)
    return out.assign(modelo=LABEL, departamento=dept, muni_2002=te["muni_2002"].to_numpy(),
                      y=te["y"].to_numpy(), n=te["n"].to_numpy()), {str(dept): notes}


def summarise(new: pd.DataFrame, old: pd.DataFrame) -> pd.DataFrame:
    """Score the pre-registered (d) and the post-hoc (d) with compare.scores and compare.compare; two rows."""
    swapped = pd.concat([old[old["modelo"] != "d"], new.assign(modelo="d")], ignore_index=True)
    rows = []
    for name, pred, note in [("d", old, "pre-registered"), (LABEL, swapped, NOTE)]:
        sc = cmp.scores(pred).set_index("modelo").loc["d"]
        cp = cmp.compare(pred, pb.SEED).set_index("modelo").loc["d"]
        rows.append({"modelo": name, "etiqueta": note, **sc.to_dict(), **cp.to_dict()})
    return pd.DataFrame(rows)


def main(argv: list[str]) -> int:
    """CLI: dataset_dev geo themes predicciones out_dir; writes the post-hoc predictions, scores and notes."""
    data_csv, geo_csv, themes_json, old_csv, out_dir = arguments(argv, "data_csv geo_csv themes_json old_csv out_dir")
    depts = sorted(pd.read_csv(data_csv)["departamento"].unique().tolist())
    jobs = [(data_csv, geo_csv, themes_json, d) for d in depts]
    os.environ.update(dict.fromkeys(cmp.THREAD_VARS, "1"))
    if WORKERS > 1:
        with ProcessPoolExecutor(max_workers=WORKERS) as pool:
            res = list(pool.map(run_fold, jobs))
    else:
        res = [run_fold(j) for j in jobs]
    new = pd.concat([r[0] for r in res], ignore_index=True)
    notes = {k: v for r in res for k, v in r[1].items()}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    new.to_csv(out / "posthoc_d_mae_predicciones.csv", index=False)
    table = summarise(new, pd.read_csv(old_csv))
    table.to_csv(out / "posthoc_d_mae.csv", index=False)
    (out / "posthoc_d_mae_ajustes.json").write_text(json.dumps(notes, indent=1, sort_keys=True, allow_nan=False) + "\n",
                                                     encoding="utf-8")
    print(json.dumps({"supera_b": bool(table.loc[1, "supera_b"])}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
