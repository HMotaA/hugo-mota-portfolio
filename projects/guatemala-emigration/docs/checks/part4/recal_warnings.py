"""Rerun the bake-off's recalibration fits (MLP, boosting) and boosting's held-out fits, keeping every Python warning.

Companion of mlp_warnings.py, which covers the MLP's 90 held-out fits. One row per department and step. The fits behind
the recalibration were never stored, so they are checked by their result: the maps found here must give back the
published recalibrated scores (row "total"). Row "planted" is a fit cut at 1 epoch: it must show 1 warning, or the
capture is broken. Aggregates only. Usage: recal_warnings.py OUT_CSV WORKERS; finished rows are skipped.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import csv
import os
import time
import warnings
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, as_completed

for var in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"]:
    os.environ.setdefault(var, "2")
sys.path[:0] = [str(Path.cwd()), str(Path(__file__).parent)]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from mlp_warnings import build  # noqa: E402
from sklearn.neural_network import MLPClassifier  # noqa: E402

from src import part4_data as p4  # noqa: E402
from src import part4_folds as pf  # noqa: E402
from src import part4_score as sc  # noqa: E402

FIELDS = ["modelo", "paso", "pliegue", "ajustes", "avisos", "mensajes", "a", "b", "dif_max", "segundos"]
STORED = "sealed/part4/bakeoff/fold_{:02d}.parquet"


def kept(call: Callable[[], object]) -> tuple[object, list[str]]:
    """Run `call`; return its result and every warning it raised, as "Category: first line"."""
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        result = call()
    return result, [f"{w.category.__name__}: {str(w.message).splitlines()[0]}" for w in seen]


def planted() -> dict[str, object]:
    """Return the row of a fit that cannot converge, through the same capture."""
    rng = np.random.default_rng(0)
    x, y = rng.normal(size=(200, 3)), np.arange(200) % 2
    _, seen = kept(lambda: MLPClassifier((4,), max_iter=1, random_state=0).fit(x, y))
    return {
        "modelo": "mlp",
        "paso": "planted",
        "pliegue": -1,
        "ajustes": 1,
        "avisos": len(seen),
        "mensajes": "|".join(seen),
    }


def job(task: tuple[str, str, int]) -> dict[str, object]:
    """Rerun one department's step: the recalibration map, or boosting's held-out predictions."""
    name, step, fold = task
    start, frame = time.time(), build()
    dep = sorted(frame["dep"].unique())[fold]
    tr, te = frame[frame["dep"] != dep], frame[frame["dep"] == dep]
    row: dict[str, object] = {"modelo": name, "paso": step, "pliegue": fold}
    if step == "mapa":
        ab, seen = kept(lambda: pf.inner_map(name, tr, p4.CORE, fold, Path("unused")))
        row |= {"ajustes": pf.N_MLP if name == "mlp" else 1, "a": repr(ab[0]), "b": repr(ab[1])}
    else:
        got, seen = kept(lambda: pf.fit_predict(name, tr, te, p4.CORE, Path("unused"))[0])
        old = pd.read_parquet(STORED.format(fold), columns=[name])[name].to_numpy()
        row |= {"ajustes": 1, "dif_max": float(np.abs(got - old).max())}
    return row | {"avisos": len(seen), "mensajes": "|".join(sorted(set(seen))), "segundos": round(time.time() - start)}


def total(rows: list[dict[str, str]], name: str) -> dict[str, object]:
    """Apply the maps to the stored predictions; return the largest gap to the published recalibrated scores."""
    parts = []
    for r in (r for r in rows if r["modelo"] == name and r["paso"] == "mapa"):
        d = pd.read_parquet(STORED.format(int(r["pliegue"])), columns=["py", "ev", name])
        parts.append(d.assign(p=pf.apply_map(d[name].to_numpy(), (float(r["a"]), float(r["b"])))))
    d = pd.concat(parts, ignore_index=True)
    got = sc.scores(d["p"].to_numpy(), d["py"].to_numpy(float), d["ev"].to_numpy(float))
    pub = (
        pd.read_csv("sealed/part4/bakeoff_out/comparacion.csv")
        .set_index(["modelo", "version"])
        .loc[(name, "recalibrado")]
    )
    gap = max(abs(got[k] - pub[k]) for k in ["log_loss", "brier", "pendiente", "intercepto"])
    return {"modelo": name, "paso": "total", "pliegue": -1, "ajustes": 0, "avisos": 0, "dif_max": gap}


def missing(rows: list[dict[str, str]]) -> list[tuple[str, str, int]]:
    """Return the (model, step, fold) jobs that have no row yet."""
    done = {(r["modelo"], r["paso"], int(r["pliegue"])) for r in rows}
    steps = [("mlp", "mapa"), ("boosting", "mapa"), ("boosting", "directo")]
    return [j for j in ((m, s, f) for m, s in steps for f in range(18)) if j not in done]


def main(argv: list[str]) -> int:
    """Run the missing jobs in parallel, then check the maps against the published scores."""
    out, workers = Path(argv[0]), int(argv[1])
    rows = list(csv.DictReader(out.open(encoding="utf-8"))) if out.exists() else []
    totals = {r["modelo"] for r in rows if r["paso"] == "total"}
    with out.open("a", newline="", encoding="utf-8") as fh, ProcessPoolExecutor(workers) as pool:
        writer = csv.DictWriter(fh, FIELDS)
        if not rows:
            writer.writeheader()
            writer.writerow(planted())
        for f in as_completed([pool.submit(job, j) for j in missing(rows)]):
            writer.writerow(f.result())
            fh.flush()
        rows = list(csv.DictReader(out.open(encoding="utf-8")))
        for name in ["mlp", "boosting"]:
            if name not in totals:
                writer.writerow(total(rows, name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
