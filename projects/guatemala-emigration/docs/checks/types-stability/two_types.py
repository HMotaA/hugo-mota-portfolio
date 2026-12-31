"""How often does the two-type split come back? 1,500 bootstrap refits with the study's own fitter, fresh draws.

Descriptive, computed after (2026-12-26): a blind replication found that the median of 200 refits, the pre-registered
test, depends on the draw. Run from the project root: .venv/bin/python docs/checks/types-stability/two_types.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score

sys.path.insert(0, ".")
from src import gmm_types as g
from src.part4_data import municipal_inputs
from src.predict_base import EARLIER, INPUTS
from src.themes import load_config

REFITS, SEED, TEST_REFITS, PASS = 1500, 4242, 200, 0.8


def inputs() -> np.ndarray:
    """Return the 11 standardised 2002 inputs of the 266 development municipalities."""
    data, geo = pd.read_csv("data/derived/dataset_dev.csv"), pd.read_csv("data/derived/geo_2002.csv")
    every = pd.Series(True, index=data.index)
    x = municipal_inputs(data, geo, load_config(Path("config/themes.json")), every)
    return x[[c for c in INPUTS if c != EARLIER]].to_numpy()


X = inputs()
LABELS = g.fit_gmm(X, 2, g.child_seed(0, 1, 9), 20).predict(X)


def one(b: int) -> float:
    """Return the agreement of one bootstrap refit with the published two types."""
    rng = np.random.default_rng([SEED, b])
    rows = rng.integers(0, len(X), len(X))
    refit = g.fit_gmm(X[rows], 2, int(rng.integers(2**31)), 5)
    return float(adjusted_rand_score(LABELS, refit.predict(X)))


def main() -> None:
    """Write two_types.json: the spread of the agreement and how often the 200-refit test would pass."""
    with ProcessPoolExecutor(3) as pool:
        v = np.array(list(pool.map(one, range(REFITS), chunksize=25)))
    draws = np.random.default_rng(1).choice(v, (5000, TEST_REFITS))
    medians = np.median(draws, axis=1)
    out = {
        "refits": REFITS,
        "median": round(float(np.median(v)), 3),
        "quartiles": [round(float(q), 2) for q in np.quantile(v, [0.25, 0.75])],
        "share_at_least_0.8": round(float((v >= PASS).mean()), 3),
        "median_of_200_range_95": [round(float(q), 2) for q in np.quantile(medians, [0.025, 0.975])],
        "test_pass_rate": round(float((medians >= PASS).mean()), 3),
    }
    Path(__file__).with_name("two_types.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
