"""Search every Gaussian process of finding 1 from many starts (RULE.md, sections 3 to 5).

One file a fit in ~/gtm-work/gp-starts/fits, resumable. Nothing about a place is printed: counts, worst differences.
Run from the project root: .venv/bin/python docs/checks/gp-starts/run.py full|pairs [workers]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402

import json
import os
import warnings
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from typing import Any

for _name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd
from sklearn.gaussian_process import GaussianProcessRegressor

sys.path[:0] = [".", "docs/checks/finding3", "docs/checks/gp-starts"]
from fast import Likelihood

import fits
from src import predict_base as pb
from src import predict_ml

WORK = Path.home() / "gtm-work" / "gp-starts"
VERSIONS = ("e", "e_lineal")
STARTS, MORE, ROUNDS = 200, 400, 2  # random starts; extra ones when the best is rare; how often at most
CLOSE, RARE, SAME, EXACT = 0.1, 5, 1e-6, 1e-6
NEAR = ((0.05, 0.2, 0.001), (20.0, 300.0, 2.0))  # the range of docs/checks/fit-audit/gp.py


class Kept(GaussianProcessRegressor):  # type: ignore[misc]
    """The study's regressor, kept after its fit."""

    last: "Kept"

    def fit(self, x: np.ndarray, y: np.ndarray) -> "Kept":
        """Fit and keep."""
        super().fit(x, y)
        self.x, self.r = x, y
        Kept.last = self
        return self


def seed_of(held: tuple[int, ...], depts: list[int]) -> int:
    """Return the seed of the published fold, or of finding3's pair."""
    if len(held) == 1:
        spawned = np.random.SeedSequence(pb.SEED).spawn(4)[3].spawn(len(depts))
        return int(spawned[depts.index(held[0])].generate_state(1)[0])
    return int(np.random.SeedSequence([pb.SEED, 3, *held]).generate_state(1)[0])


def random_starts(like: Likelihood, rng: np.random.Generator, count: int) -> np.ndarray:
    """Return starts on the log scale: rows 0, 2, 4... in the near range, the others over all that the study allows."""
    p = like.x.shape[1]
    low, high = (np.log([b[0], *[b[1]] * p, b[2]]) for b in NEAR)
    out = rng.uniform(like.low, like.high, (count, p + 2))
    out[::2] = rng.uniform(low, high, (len(out[::2]), p + 2))
    return out


def best_of(found: list[tuple[float, np.ndarray]], study: tuple[float, np.ndarray]) -> tuple[float, np.ndarray]:
    """Return the answer of highest training likelihood; the study's own when nothing leads it by more than SAME."""
    top = max(found, key=lambda f: f[0])
    return top if top[0] > study[0] + SAME else study


def search(like: Likelihood, theta: np.ndarray, rng: np.random.Generator) -> dict[str, Any]:
    """Climb from the study's answer and from random starts; more of them while the best answer is rare."""
    study = (-like.value(theta)[0], theta)
    up = like.climb(theta)
    found = [like.climb(s) for s in random_starts(like, rng, STARTS)]
    # halves of the first 200: starts 0 and 1, 4 and 5... against 2 and 3, 6 and 7..., so each half has 50 of each range
    halves = [best_of([up, *(f for i, f in enumerate(found) if i // 2 % 2 == h)], study) for h in (0, 1)]
    for _ in range(ROUNDS):
        if reach(found, best_of([up, *found], study)[0]) >= RARE:
            break
        found += [like.climb(s) for s in random_starts(like, rng, MORE)]
    best = best_of([up, *found], study)
    return {"study": study, "best": best, "half_1": halves[0], "half_2": halves[1],
            "starts": len(found), "reach": reach(found, best[0]), "polish": up[0] - study[0]}  # fmt: skip


def reach(found: list[tuple[float, np.ndarray]], best: float) -> int:
    """Return how many random starts come within the limit of the best answer."""
    return sum(f[0] > best - CLOSE for f in found)


def predict(gp: Kept, theta: np.ndarray, base: np.ndarray, new: np.ndarray) -> tuple[np.ndarray, float]:
    """Return scikit-learn's shares for new rows at some settings, and its log likelihood there."""
    kernel = gp.kernel_.clone_with_theta(theta)
    again = GaussianProcessRegressor(kernel, alpha=gp.alpha, normalize_y=True, optimizer=None)
    again.fit(gp.x, gp.r)
    return pb.interval(base + again.predict(new), 0.0)["pred"].to_numpy(), float(again.log_marginal_likelihood_value_)


def linear_part(tr: pd.DataFrame, te: pd.DataFrame, linear: bool) -> np.ndarray:
    """Return the straight-line part of (e-linear) for the held-out rows, 0 for (e)."""
    if not linear:
        return np.zeros(len(te))
    a, b = (np.column_stack([np.ones(len(f)), f[pb.EARLIER]]) for f in (tr, te))
    out: np.ndarray = b @ np.linalg.lstsq(a, pb.emp_logit(tr["y"].to_numpy(), tr["n"].to_numpy()), rcond=None)[0]
    return out


def saved(version: str, held: tuple[int, ...]) -> pd.Series:
    """Return the shares already on record: the published fold, or finding3's pair."""
    if len(held) == 1:
        t = pd.read_csv("reports/prediccion/predicciones.csv")
        return t[t["modelo"] == version].set_index("muni_2002")["pred"]
    path = fits.WORK / "folds" / f"main_{version}_{'_'.join(f'{h:02d}' for h in held)}.csv"
    return pd.read_csv(path).set_index("muni_2002")["pred"]


def job(args: tuple[str, tuple[int, ...], int]) -> dict[str, Any]:
    """Do one fit unless its file exists; return its summary."""
    version, held, seed = args
    path = WORK / "fits" / f"{version}_{'_'.join(f'{h:02d}' for h in held)}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    warnings.filterwarnings("ignore")  # the bound warnings of scikit-learn, disclosed in docs/results-prediction.md
    linear = version == "e_lineal"
    tr, te = fits.frames("main", held)
    predict_ml.GaussianProcessRegressor = Kept
    shown = predict_ml.model_e(tr, te, seed, linear)[0]["pred"].to_numpy()
    gp = Kept.last
    like = Likelihood(gp.x, gp.r, np.asarray(gp.alpha))
    got = search(like, gp.kernel_.theta, np.random.default_rng([20261228, VERSIONS.index(version), *held]))
    cols = [c for c in pb.INPUTS if not (linear and c == pb.EARLIER)]
    new, base = pb.standardise(tr, te, cols)[1], linear_part(tr, te, linear)
    out, unlike = pd.DataFrame({"muni_2002": te["muni_2002"].to_numpy()}), 0.0
    for name in ("study", "best", "half_1", "half_2"):
        out[name], sk = predict(gp, got[name][1], base, new)
        unlike = max(unlike, abs(sk - got[name][0]))
    r = {
        "version": version,
        "held": list(held),
        "lml": {k: got[k][0] for k in ("study", "best", "half_1", "half_2")},
        "theta": {k: got[k][1].tolist() for k in ("study", "best")},
        "starts": got["starts"],
        "reach": got["reach"],
        "polish": got["polish"],
        "unlike_sklearn": unlike,
        "unlike_saved": float(np.abs(shown - saved(version, held)[te["muni_2002"]].to_numpy()).max()),
        "unlike_model_e": float(np.abs(shown - out["study"]).max()),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path.with_suffix(".csv"), index=False)
    path.with_suffix(".part").write_text(json.dumps(r) + "\n", encoding="utf-8")
    path.with_suffix(".part").rename(path)
    return r


def main() -> None:
    """Run the folds of the full comparison or the pairs; stop if the study's fits do not come back."""
    what, workers = sys.argv[1], int(sys.argv[2])
    depts = sorted(int(d) for d in fits.tables()[0]["departamento"].unique())
    every = [(d,) for d in depts] if what == "full" else list(combinations(depts, 2))
    jobs = [(v, h, seed_of(h, depts)) for h in every for v in VERSIONS]
    worst = dict.fromkeys(("unlike_sklearn", "unlike_saved", "unlike_model_e"), 0.0)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i, r in enumerate(pool.map(job, jobs), 1):
            worst = {k: max(v, r[k]) for k, v in worst.items()}
            if i % 12 == 0 or i == len(jobs):
                print(i, "of", len(jobs), {k: f"{v:.1e}" for k, v in worst.items()}, flush=True)
    if max(worst.values()) > EXACT:
        raise SystemExit("a fit does not come back (RULE.md, section 5)")


if __name__ == "__main__":
    main()
