"""Part 4 robustness runs (prereg-part4 §5): extended model, bounding run (b) and the sensitivity run."""

import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from src import part4_data as p4
from src import part4_final as fn
from src import part4_folds as pf
from src import part4_outputs as po
from src import part4_tables as tb
from src.run_inputs import digest, guard

N_IMP = 20
N_ARGS = 10


def predict(name: str, frame: pd.DataFrame, keys: list[str], recalibrate: bool, workdir: Path) -> np.ndarray:
    """Fit on all of frame and predict it; recalibrated models get fn.final_map; workdir/fit is then removed."""
    ab = fn.final_map(name, frame, keys, recalibrate, workdir / "map")
    p = fn.fit_full(name, frame, frame, keys, workdir / "fit")
    shutil.rmtree(workdir / "fit", ignore_errors=True)
    return p if ab == (0.0, 1.0) else pf.apply_map(p, ab)


def b_prediction(  # noqa: PLR0913 - one run's inputs, passed explicitly
    i: int, cells_dir: str, data: tuple[str, str, str, str], name: str, recalibrate: bool, work: Path
) -> Path:
    """Imputation i's predictions as work/b/p_{i:02d}.npy; kept if present; written to a part file, then renamed."""
    path = work / "b" / f"p_{i:02d}.npy"
    if not path.exists():
        frame = po.dev_frame(str(Path(cells_dir) / f"cells_b_{i:02d}.parquet"), *data, p4.CORE, False)
        p = predict(name, frame, p4.CORE, recalibrate, work / "b" / f"imp_{i:02d}")
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(f"p_{i:02d}.part.npy")
        np.save(part, p)
        os.replace(part, path)
    return path


def b_predictions(  # noqa: PLR0913 - one run's inputs, passed explicitly
    cells_dir: str, data: tuple[str, str, str, str], name: str, recalibrate: bool, work: Path, workers: int
) -> list[Path]:
    """All N_IMP prediction files, in order; workers > 1 runs the missing fits in a thread pool of that size."""
    if workers < 1:
        raise ValueError("workers must be at least 1")
    files = [Path(cells_dir) / f"cells_b_{i:02d}.parquet" for i in range(N_IMP)] + [Path(p) for p in data]
    guard(work / "b", "p_*.npy", files=[digest(f) for f in files], name=name, recalibrate=recalibrate)
    if workers == 1:
        return [b_prediction(i, cells_dir, data, name, recalibrate, work) for i in range(N_IMP)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = [pool.submit(b_prediction, i, cells_dir, data, name, recalibrate, work) for i in range(N_IMP)]
        return [j.result() for j in jobs]


def masked(t: pd.DataFrame, base: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Apply run (a)'s `mostrado` to t (keys matched as text; groups absent from base hidden); blank hidden numbers."""
    b = base[keys].astype(str).assign(mostrado=base["mostrado"].astype(bool))
    out = t.drop(columns="mostrado").assign(_k=t[keys].astype(str).agg("|".join, axis=1))
    show = out["_k"].map(dict(zip(b[keys].agg("|".join, axis=1), b["mostrado"], strict=True))).fillna(False)
    num = [c for c in out.columns if c not in [*keys, "_k"]]
    out.loc[~show.astype(bool), num] = np.nan
    return out.drop(columns="_k").assign(mostrado=show.astype(bool).to_numpy())


def combine(tables: list[pd.DataFrame], keys: list[str]) -> pd.DataFrame:
    """Across imputations: mean observed rate, mean model probability, and its min and max, per group (sorted)."""
    g = pd.concat(tables, ignore_index=True).groupby(keys, sort=True)
    return pd.DataFrame({"tasa_observada_media": g["tasa_observada"].mean(), "p_modelo_media": g["p_modelo"].mean(),
                         "p_modelo_min": g["p_modelo"].min(), "p_modelo_max": g["p_modelo"].max()}).reset_index()


def write_b(paths: list[Path], cells_dir: str, data: tuple[str, str, str, str], a_dir: Path, out: Path) -> None:
    """Crossings 1-8 of run (b), combined over the imputations in paths, with run (a)'s mask -> b_cruce_{n}.csv.

    No imputation is masked by its own counts: its group would leave the mean and the range without a word.
    """
    per: dict[int, list[pd.DataFrame]] = {n: [] for n in range(1, 9)}
    for i, path in enumerate(paths):
        frame = po.dev_frame(str(Path(cells_dir) / f"cells_b_{i:02d}.parquet"), *data, p4.CORE, False)
        cells = frame[tb.window(frame)]
        every = {n: np.ones(tb.group_count(cells, [k for part in tb.CROSSINGS[n] for k in part]), bool) for n in per}
        for n, t in po.crossings(frame, np.load(path), None, list(range(1, 9)), every).items():
            per[n].append(t)
    for n, ts in per.items():
        keys = [k for part in tb.CROSSINGS[n] for k in part]
        base = pd.read_csv(a_dir / f"cruce_{n}.csv")
        masked(combine(ts, keys).assign(mostrado=True), base, keys).to_csv(out / f"b_cruce_{n}.csv", index=False)


def main(argv: list[str]) -> int:
    """CLI: mode cells_dir dataset_dev geo themes test_json bakeoff_json a_dir workdir out_dir [workers].

    mode is extendido, b or sensibilidad; aggregates only, written to out_dir. workers (default 1) is the number of
    run (b) fits run at once; the output does not depend on it.

    extendido: logistica and the winner with EXTENDED keys, crossings 1, 2, 9 -> extendido_{model}_cruce_{n}.csv.
    b: the winner on each cells_b_{i:02d}.parquet (predictions kept as workdir/b/p_{i:02d}.npy, resumable),
    crossings 1-8, combined over imputations, run (a)'s mask from a_dir/cruce_{n}.csv -> b_cruce_{n}.csv.
    sensibilidad: the winner without unlisted households, crossings 1, 2 -> sensibilidad_cruce_{n}.csv.
    """
    if len(argv) not in (N_ARGS, N_ARGS + 1):
        raise ValueError("expected 10 or 11 arguments")
    mode, cells_dir, dataset_csv, geo_csv, themes_json, test_json, bakeoff_json, a_dir, workdir, out_dir = argv[:N_ARGS]
    workers = int(argv[N_ARGS]) if len(argv) > N_ARGS else 1
    win = json.loads(Path(bakeoff_json).read_text(encoding="utf-8"))
    name, recal = win["ganador"], set(win["recalibrados"])
    data = (dataset_csv, geo_csv, themes_json, test_json)
    work, out = Path(workdir), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cells_a = str(Path(cells_dir) / "cells_a.parquet")
    if mode == "extendido":
        frame = po.dev_frame(cells_a, *data, p4.EXTENDED, False)
        for m in dict.fromkeys(["logistica", name]):
            p = predict(m, frame, p4.EXTENDED, m in recal, work / "extendido" / m)
            for n, t in po.crossings(frame, p, None, [1, 2, 9]).items():
                t.to_csv(out / f"extendido_{m}_cruce_{n}.csv", index=False)
    elif mode == "b":
        paths = b_predictions(cells_dir, data, name, name in recal, work, workers)
        write_b(paths, cells_dir, data, Path(a_dir), out)
    elif mode == "sensibilidad":
        frame = po.dev_frame(cells_a, *data, p4.CORE, True)
        p = predict(name, frame, p4.CORE, name in recal, work / "sensibilidad")
        for n, t in po.crossings(frame, p, None, [1, 2]).items():
            t.to_csv(out / f"sensibilidad_cruce_{n}.csv", index=False)
    else:
        raise ValueError(f"unknown mode {mode}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
