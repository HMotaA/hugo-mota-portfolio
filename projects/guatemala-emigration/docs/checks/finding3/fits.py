"""Refit the published models without pairs of departments, and on the two new targets (RULE.md, tests 1 and 3).

One fit without departments i and j serves "j held out in a world without i" and the reverse. Predictions go to
~/gtm-work/finding3/folds; nothing municipal is written here. Resumable: a finished file is skipped.
Run from the project root: .venv/bin/python docs/checks/finding3/fits.py pairs|targets|deletions [workers] [i,j]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import os
import warnings
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

os.environ.update(
    dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"], "1")
)
import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from src import predict_base as pb
from src.predict_glmm import model_c
from src.predict_ml import model_d, model_e
from src.themes import load_config

WORK = Path.home() / "gtm-work" / "finding3"
TARGET = "hogares_emig_2008_2018"
TARGETS = {"main": TARGET, "any_date": "hogares_pei1", "people": "emigrantes_2008_2018"}


def tables() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Return the development table, the distances and the theme configuration."""
    return (
        pd.read_csv("data/derived/dataset_dev.csv"),
        pd.read_csv("data/derived/geo_2002.csv"),
        load_config(Path("config/themes.json")),
    )


def frames(target: str, held: tuple[int, ...]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the training and held-out frames, with every department of `held` outside the training set."""
    data, geo, config = tables()
    out = data["departamento"].isin(held)
    data = data.assign(**{TARGET: data[TARGETS[target]]}, departamento=data["departamento"].where(~out, held[0]))
    return pb.fold_frames(data, geo, config, held[0])


def job(args: tuple[str, str, tuple[int, ...]]) -> str:
    """Fit one model without the departments of `held`, predict them, and save the predictions."""
    model, target, held = args
    path = WORK / "folds" / f"{target}_{model}_{'_'.join(f'{h:02d}' for h in held)}.csv"
    if path.exists():
        return path.name
    warnings.filterwarnings("ignore")  # the GP's bound warnings, disclosed in docs/results-prediction.md
    tr, te = frames(target, held)
    seed = int(np.random.SeedSequence([pb.SEED, 3, *held]).generate_state(1)[0])
    if model == "c":
        out = model_c(tr, te, Path("src/glmm_pred.R"), Path("data/derived/vecinos_2002.csv"))
    elif model == "d":
        out = model_d(tr, te)[0]
    else:
        out = model_e(tr, te, seed, model == "e_lineal")[0]
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    out.assign(muni_2002=te["muni_2002"].to_numpy()).to_csv(part, index=False)
    part.rename(path)
    return path.name


def main() -> None:
    """Run the fits that were asked for."""
    what, workers = sys.argv[1], int(sys.argv[2])
    depts = sorted(int(d) for d in tables()[0]["departamento"].unique())
    pairs = list(combinations(depts, 2))
    if what == "pairs":
        jobs = [(m, "main", p) for m in ("e_lineal", "d", "e") for p in pairs]
    elif what == "targets":
        jobs = [(m, t, (d,)) for m in ("e_lineal", "e", "d", "c") for t in ("any_date", "people") for d in depts]
    else:
        drop = [int(x) for x in sys.argv[3].split(",")]
        jobs = [("c", "main", p) for i in drop for p in pairs if i in p]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i, name in enumerate(pool.map(job, jobs)):
            if (i + 1) % 25 == 0 or i + 1 == len(jobs):
                print(i + 1, "of", len(jobs), name.split("_")[0], flush=True)


if __name__ == "__main__":
    main()
