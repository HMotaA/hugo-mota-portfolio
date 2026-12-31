"""Refit the bake-off's network members and record whether scikit-learn's convergence warning fires (prereg-part4 §2).

The bake-off's Python messages were not kept. Each refit repeats one published member (one held-out department, one
seed) and is compared with its stored held-out predictions, so a match shows it is the same fit. Aggregates only.
Usage: mlp_warnings.py OUT_CSV WORKERS [FOLD:MEMBER ...]; finished fits in OUT_CSV are skipped.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import csv
import json
import os
import time
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed

for var in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"]:
    os.environ.setdefault(var, "2")
sys.path.insert(0, str(Path.cwd()))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.exceptions import ConvergenceWarning  # noqa: E402

from src import part4_data as p4  # noqa: E402
from src import part4_folds as pf  # noqa: E402
from src import part4_ml as ml  # noqa: E402
from src.dataset import DEPT_CODES  # noqa: E402
from src.themes import load_config  # noqa: E402

CELLS = "sealed/person_years/cells_a.parquet"

FIELDS = ["pliegue", "miembro", "aviso", "epocas", "max_epocas", "perdida_final", "dif_max", "segundos"]


def build() -> pd.DataFrame:
    """Build the bake-off's frame exactly as src/part4_bakeoff.py does."""
    names = json.loads(Path("config/test_departments.json").read_text(encoding="utf-8"))["test_departments"]
    cells = pd.read_parquet(CELLS)
    cells = cells[~cells["dep"].isin({DEPT_CODES[n] for n in names})]
    data = pd.read_csv("data/derived/dataset_dev.csv")
    geo = pd.read_csv("data/derived/geo_2002.csv")
    everyone = pd.Series(True, index=data.index)
    inputs = p4.municipal_inputs(data, geo, load_config(Path("config/themes.json")), everyone)
    return p4.frame(cells, inputs, p4.CORE, False)


def refit(job: tuple[int, int]) -> dict[str, object]:
    """Refit one member of one fold; return its warning flag, epochs and largest difference from the stored one."""
    fold, member = job
    start = time.time()
    frame, keys = build(), p4.CORE
    dep = sorted(frame["dep"].unique())[fold]
    te = pd.read_parquet(f"sealed/part4/bakeoff/fold_{fold:02d}.parquet", columns=["dep", f"mlp_{member}"])
    if set(te["dep"]) != {dep}:
        raise ValueError(f"fold {fold} holds another department")
    tr, held = frame[frame["dep"] != dep], frame[frame["dep"] == dep]
    lv = ml.levels(tr, keys)
    x, y, w = ml.rows(ml.onehot(tr, keys, lv), tr["py"].to_numpy(float), tr["ev"].to_numpy(float))
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        model = ml.fit_mlp(x, y, w, [pf.seed6(2, member, pf.N_MLP)])[0]
    p = model.predict_proba(ml.onehot(held, keys, lv))[:, 1]
    return {
        "pliegue": fold,
        "miembro": member,
        "aviso": any(issubclass(s.category, ConvergenceWarning) for s in seen),
        "epocas": model.n_iter_,
        "max_epocas": model.max_iter,
        "perdida_final": round(float(model.loss_), 8),
        "dif_max": float(np.abs(p - te[f"mlp_{member}"].to_numpy()).max()),
        "segundos": round(time.time() - start),
    }


def missing(out: Path, asked: list[str]) -> tuple[list[tuple[int, int]], bool]:
    """Return the (fold, member) fits not yet in `out`, all of them or those asked for, and whether it has any."""
    done = set()
    if out.exists():
        done = {(int(r["pliegue"]), int(r["miembro"])) for r in csv.DictReader(out.open(encoding="utf-8"))}
    pairs = [(int(a), int(b)) for a, b in (x.split(":") for x in asked)]
    return [j for j in (pairs or [(f, m) for m in range(pf.N_MLP) for f in range(18)]) if j not in done], bool(done)


def main(argv: list[str]) -> int:
    """Run the missing fits in parallel, appending one row each."""
    out, workers = Path(argv[0]), int(argv[1])
    jobs, started = missing(out, argv[2:])
    with out.open("a", newline="", encoding="utf-8") as fh, ProcessPoolExecutor(workers) as pool:
        writer = csv.DictWriter(fh, FIELDS)
        if not started:
            writer.writeheader()
        for f in as_completed([pool.submit(refit, j) for j in jobs]):
            writer.writerow(f.result())
            fh.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
