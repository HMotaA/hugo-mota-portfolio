"""Part 4 bake-off runner (prereg-part4 §3-§4): leave one department out over the development departments."""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src import part4_data as p4
from src import part4_folds as pf
from src import part4_score as sc
from src.cli import arguments, need
from src.dataset import locked_codes
from src.run_inputs import digest, guard
from src.themes import load_config


def fold_predictions(frame: pd.DataFrame, keys: list[str], workdir: Path) -> pd.DataFrame:
    """Held-out predictions of every model for every department (folds by sorted code), one parquet per fold.

    A fold whose file exists is read, not refitted; saved folds made from other inputs are refused. Columns: the
    frame's columns, fold, then one column per model in sc.ORDER, then mlp_0..mlp_4 (the ensemble members).
    """
    guard(workdir, "fold_*.parquet", frame=frame, keys=keys, models=sc.ORDER)
    parts = []
    for f, d in enumerate(sorted(frame["dep"].unique())):
        path = workdir / f"fold_{f:02d}.parquet"
        if not path.exists():
            tr, te = frame[frame["dep"] != d], frame[frame["dep"] == d].copy()
            te["fold"] = f
            for name in sc.ORDER:
                p, members = pf.fit_predict(name, tr, te, keys, workdir / "tmp")
                te[name] = p
                for i, m in enumerate(members):
                    te[f"mlp_{i}"] = m
            part = workdir / f".{path.stem}.part.parquet"  # the leading dot keeps it out of every fold_* glob
            te.to_parquet(part, index=False)
            os.replace(part, path)
        parts.append(pd.read_parquet(path))
    return pd.concat(parts, ignore_index=True)


def recalibrated(pred: pd.DataFrame, frame: pd.DataFrame, keys: list[str], name: str, workdir: Path) -> np.ndarray:
    """Model `name`'s held-out predictions, each fold mapped by its inner map (child = fold) fitted on its 17."""
    out: np.ndarray = pred[name].to_numpy().copy()
    for f, d in enumerate(sorted(frame["dep"].unique())):
        ab = pf.inner_map(name, frame[frame["dep"] != d], keys, f, workdir / "tmp")
        rows = (pred["fold"] == f).to_numpy()
        out[rows] = pf.apply_map(out[rows], ab)
    return out


def main(argv: list[str]) -> int:
    """CLI: cells_parquet dataset_dev geo themes test_json workdir out_dir; aggregate outputs only in out_dir."""
    cells_path, dataset_csv, geo_csv, themes_json, test_json, workdir, out_dir = arguments(
        argv, "cells_path dataset_csv geo_csv themes_json test_json workdir out_dir"
    )
    need(cells_path)
    paths = {"cells": cells_path, "dataset": dataset_csv, "geo": geo_csv, "themes": themes_json,
             "test_departments": test_json}
    files = {name: digest(Path(path)) for name, path in paths.items()}
    test = locked_codes(test_json)
    cells = pd.read_parquet(cells_path)
    cells = cells[~cells["dep"].isin(test)]
    data = pd.read_csv(dataset_csv)
    inputs = p4.municipal_inputs(data, pd.read_csv(geo_csv), load_config(Path(themes_json)),
                                 pd.Series(True, index=data.index))
    frame = p4.frame(cells, inputs, p4.CORE, False)
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    pred = fold_predictions(frame, p4.CORE, work)
    py, ev, dep = pred["py"].to_numpy(float), pred["ev"].to_numpy(float), pred["dep"].to_numpy()
    rows, final, qualified, rel = [], {}, {}, []
    for name in sc.ORDER:
        raw = sc.scores(pred[name].to_numpy(), py, ev)
        rows.append({"modelo": name, "version": "original", **raw})
        final[name], qualified[name] = pred[name].to_numpy(), bool(raw["calibrado"])
        if not raw["calibrado"]:
            final[name] = recalibrated(pred, frame, p4.CORE, name, work)
            rec = sc.scores(final[name], py, ev)
            rows.append({"modelo": name, "version": "recalibrado", **rec})
            qualified[name] = bool(rec["calibrado"])
        rel.append(pf.deciles(final[name], py, ev).assign(modelo=name))
    dept = {m: sc.by_department(final[m], py, ev, dep) for m in sc.ORDER}
    idx = sc.draws(np.random.default_rng(pf.seed6(3, 0, 1)), len(dept["logistica"]))
    win, steps = sc.winner(dept, qualified, idx)
    members = [{"miembro": i, "log_loss": sc.scores(pred[f"mlp_{i}"].to_numpy(), py, ev)["log_loss"]}
               for i in range(pf.N_MLP)]
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "comparacion.csv", index=False)
    pd.DataFrame(steps).to_csv(out / "pasos.csv", index=False)
    pd.concat(rel, ignore_index=True).to_csv(out / "fiabilidad.csv", index=False)
    pd.DataFrame(members).to_csv(out / "mlp_miembros.csv", index=False)
    folds = json.loads((work / "inputs.json").read_text(encoding="utf-8"))
    summary = {"ganador": win, "calificados": qualified, "recalibrados": [
        r["modelo"] for r in rows if r["version"] == "recalibrado"], "departamentos": len(dept["logistica"]),
        "celdas": len(pred), "persona_anios": int(py.sum()), "eventos": int(ev.sum()),
        "entradas": {"archivos_sha256": files, "partes": folds}}
    (out / "ganador.json").write_text(json.dumps(summary, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
