"""Types of municipality with each department left out, by the study's search and by a longer one (RULE.md).

Run from the project root: .venv/bin/python docs/checks/part3-lean/munis.py SCRATCH PROCESSES
Every deletion is saved in SCRATCH/munis, in small parts, and skipped when it is there. report.py makes the tables.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import os
import warnings
from concurrent.futures import ProcessPoolExecutor

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd

sys.path[:0] = [".", str(Path(__file__).parent)]
from lean import matched
from sklearn.metrics import adjusted_rand_score
from sklearn.mixture import GaussianMixture

from src import gmm_types as gt
from src.part4_data import municipal_inputs
from src.predict_base import EARLIER, INPUTS
from src.themes import load_config

SEED = 20_261_228
FLOOR, STARTS, REFIT_STARTS = 0.001, 300, 50
FULL_STARTS = 2000  # 300 left 4 of 19 fits short (confirm.py): README, changes from the rule
SMALLEST_TYPE, DRAWS = 15, 2000
COLUMNS = [c for c in INPUTS if c != EARLIER]
MAYA = COLUMNS.index("Identity__maya")
SEARCHES = ("published", "longer")


def table(out: int | None) -> tuple[np.ndarray, pd.DataFrame]:
    """Return the 11 inputs, standardised again without department `out`, and the outcome beside them."""
    data, geo = pd.read_csv("data/derived/dataset_dev.csv"), pd.read_csv("data/derived/geo_2002.csv")
    data = data[data["departamento"] != out].reset_index(drop=True)
    x = municipal_inputs(data, geo, load_config(Path("config/themes.json")), pd.Series(True, index=data.index))
    f = data[["muni_2002", "departamento", EARLIER]].assign(y=data["hogares_emig_2008_2018"], n=data["hogares"])
    return x[COLUMNS].to_numpy(), f


def fit(x: np.ndarray, k: int, search: str, seed: int, starts: int) -> GaussianMixture:
    """Fit k types by the study's search or by the longer one."""
    if search == "published":
        return gt.fit_gmm(x, k, seed, starts)
    return gt.search_gmm(x, k, seed, gt.Search(starts, FLOOR))


def one_start(x: np.ndarray, kind: str, init: str, seed: int, *, max_iter: int, tol: float) -> GaussianMixture:
    """Fit two types from one start."""
    return GaussianMixture(
        2, covariance_type=kind, reg_covar=1e-6, max_iter=max_iter, tol=tol, init_params=init, random_state=seed
    ).fit(x)


def full_covariance(x: np.ndarray, seed: int) -> GaussianMixture:
    """Return the best fit of two types with full covariance matrices, no direction narrower than the floor."""
    best, top = None, -np.inf
    for i, s in enumerate(np.random.SeedSequence(seed).generate_state(FULL_STARTS)):
        m = one_start(x, "full", ("kmeans", "random_from_data")[i % 2], int(s), max_iter=1000, tol=1e-6)
        if m.score(x) > top and min(np.linalg.eigvalsh(c)[0] for c in m.covariances_) >= FLOOR:
            best, top = m, float(m.score(x))
    if best is None:
        raise gt.NoSoundFitError("no sound fit with full covariance")
    return best


def by_maya(labels: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Renumber two types 0 and 1 so that 1 is the one with the higher mean Maya share."""
    return labels if x[labels == 1, MAYA].mean() > x[labels == 0, MAYA].mean() else 1 - labels


def stability(x: np.ndarray, k: int, search: str, labels: np.ndarray) -> list[float]:
    """Return the agreement of 200 refits on resampled rows with the given types (0 if no fit is sound)."""
    out = []
    for b in range(gt.N_BOOT):
        seed = gt.child_seed(1, b, gt.N_BOOT)
        rows = np.random.default_rng(seed).integers(0, len(x), len(x))
        try:
            refit = fit(x[rows], k, search, seed, gt.N_INIT_BOOT if search == "published" else REFIT_STARTS)
        except gt.NoSoundFitError:
            out.append(0.0)
            continue
        out.append(float(adjusted_rand_score(labels, refit.predict(x))))
    return out


def two_types(x: np.ndarray, f: pd.DataFrame, labels: np.ndarray) -> dict[str, object]:
    """Return what the sentences use: sizes, ratio of shares and its department interval, earlier emigration."""
    y, n = f["y"].to_numpy(float), f["n"].to_numpy(float)
    codes = f["departamento"].to_numpy()
    of = np.searchsorted(np.unique(codes), codes)
    sums = np.zeros((of.max() + 1, 2, 2))
    np.add.at(sums, (of, labels), np.column_stack([y, n]))
    draws = np.random.default_rng([SEED, 3]).integers(0, len(sums), (DRAWS, len(sums)))
    s = sums[draws].sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = (s[:, 1, 0] / s[:, 1, 1]) / (s[:, 0, 0] / s[:, 0, 1])
    share = sums.sum(axis=0)[:, 0] / sums.sum(axis=0)[:, 1]
    before = f[EARLIER].to_numpy(float)
    return {
        "sizes": np.bincount(labels, minlength=2).tolist(),
        "shares": share.tolist(),
        "ratio": float(share[1] / share[0]),
        "bootstrap": np.nanquantile(ratio, [0.025, 0.975]).tolist(),
        "earlier": [float(before[labels == t].mean()) for t in (0, 1)],
    }


def part(args: tuple[int, str, int]) -> None:
    """Fit one number of types in one deletion (-1: none): likelihood, sizes, agreement of 200 refits, labels."""
    i, search, k = args
    path = Path(sys.argv[1]).expanduser() / "munis" / f"{search}-{i + 1:02d}-k{k}.json"
    if path.exists():
        return
    departments = np.sort(pd.read_csv("data/derived/dataset_dev.csv")["departamento"].unique())
    x, f = table(int(departments[i]) if i >= 0 else None)
    seed = gt.child_seed(0, k - 1, len(gt.KS))
    out: dict[str, object] = {"k": k}
    try:
        m = fit(x, k, search, seed, gt.N_INIT if search == "published" else STARTS)
    except gt.NoSoundFitError:
        out |= {"bic": None, "smallest": 0, "ari": 0.0}
    else:
        labels = m.predict(x)
        out |= {
            "bic": float(m.bic(x)),
            "smallest": int(np.bincount(labels, minlength=k).min()),
            "ari": float(np.median(stability(x, k, search, labels))) if k in gt.CANDIDATES else None,
        }
        if k == 2:  # noqa: PLR2004 - the two types of the page
            labels = by_maya(labels, x)
            out |= {"labels": labels.tolist(), "munis": f["muni_2002"].tolist(), **two_types(x, f, labels)}
    text = path.with_suffix(".part")
    text.write_text(json.dumps(out), encoding="utf-8")
    text.rename(path)


def compare(i: int) -> None:
    """Save the agreement of the better diagonal split with the best full-covariance one, in one deletion."""
    folder = Path(sys.argv[1]).expanduser() / "munis"
    path = folder / f"full-{i + 1:02d}.json"
    if path.exists():
        return
    departments = np.sort(pd.read_csv("data/derived/dataset_dev.csv")["departamento"].unique())
    x, _ = table(int(departments[i]) if i >= 0 else None)
    labels = json.loads((folder / f"longer-{i + 1:02d}-k2.json").read_text())["labels"]
    other = full_covariance(x, gt.child_seed(0, 1, len(gt.KS))).predict(x)
    path.write_text(json.dumps(float(adjusted_rand_score(labels, other))), encoding="utf-8")


def collect(scratch: Path, search: str, i: int) -> dict[str, object]:
    """Put a deletion's parts together: the plan's rule, two types, and their agreement with the full data's types."""
    get = [json.loads((scratch / "munis" / f"{search}-{i + 1:02d}-k{k}.json").read_text()) for k in gt.KS]
    bic = {g["k"]: np.nan if g["bic"] is None else g["bic"] for g in get}
    fitted = [g for g in get if g["k"] in gt.CANDIDATES]
    ari, sizes = {g["k"]: g["ari"] for g in fitted}, {g["k"]: g["smallest"] for g in fitted}
    choice = gt.choose_k(bic, ari, sizes, SMALLEST_TYPE)
    two = get[1]
    full = json.loads((scratch / "munis" / f"{search}-00-k2.json").read_text())
    where = {m: t for m, t in zip(full["munis"], full["labels"], strict=True)}
    old = np.array([where[m] for m in two["munis"]])
    new = np.array(two["labels"])
    same = bool((matched(new, old, np.ones(len(new)), 2) == new).all())
    extra = {}
    if search == "longer":
        extra["full_covariance_ari"] = json.loads((scratch / "munis" / f"full-{i + 1:02d}.json").read_text())
    return (
        two
        | extra
        | {
            "stable": choice["estable"],
            "chosen": choice["k"],
            "ari_two": ari[2],
            "agreement": float(adjusted_rand_score(old, new)),
            "same_names": same,
        }
    )


def main() -> None:
    """Run every part: 19 data sets, two searches, one to nine types."""
    scratch, processes = Path(sys.argv[1]).expanduser(), int(sys.argv[2])
    (scratch / "munis").mkdir(exist_ok=True, parents=True)
    warnings.simplefilter("default")
    jobs = [(i, s, k) for s in SEARCHES for i in range(-1, 18) for k in gt.KS]
    with ProcessPoolExecutor(processes) as pool:
        for n, _ in enumerate(pool.map(part, jobs), 1):
            if n % 20 == 0:
                sys.stdout.write(f"{n} of {len(jobs)}\n")
                sys.stdout.flush()
        list(pool.map(compare, range(-1, 18)))


if __name__ == "__main__":
    main()
