"""Household types with each department left out, with whole departments resampled, and without the add-back (RULE.md).

Run from the project root, after build.py: .venv/bin/python docs/checks/part3-lean/homes.py SCRATCH PROCESSES
Every refit is saved in SCRATCH/homes and skipped when it is there. report.py makes the tables.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import os
from concurrent.futures import ProcessPoolExecutor

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd

sys.path[:0] = [".", str(Path(__file__).parent)]
from lean import matched

from src import gmm_types as gt
from src import household_types as ht
from src import lca
from src.themes import build_indices, load_config

SEED = 20_261_228
K, P = 3, len(ht.X)
STARTS, RESAMPLES, DRAWS = 20, 200, 2000
GOODS = ["piso_tierra", "cocina_lena", "refrigeradora", "internet", "remesas"]
SUMS = ["n", "e", "u", "people", "emigrants", "sec", *GOODS, *[f"{g}_base" for g in GOODS]]
SECONDARY = 3
BIG = 3  # the type with the largest households, as numbered on the page


class Homes:
    """One version of the households ("reb" or "stay"): sums by department and pattern, and households by place."""

    def __init__(self, table: pd.DataFrame, version: str) -> None:
        """Add up the rows of build.py."""
        g = table[table["version"] == version]
        g = g.assign(
            p=ht.pattern_index(g), e=g["n"] * g["any08"], u=g["n"] * g["upper"], sec=g["n"] * (g["school"] == SECONDARY)
        )
        self.codes = np.sort(g["dep"].unique())
        d = np.searchsorted(self.codes, g["dep"])
        self.sums = {c: self.grid(d, g["p"], g[c], len(self.codes)) for c in SUMS}
        self.places = np.sort(g["muni_2002"].unique())
        self.by_place = self.grid(np.searchsorted(self.places, g["muni_2002"]), g["p"], g["n"], len(self.places))
        self.place_dep = np.searchsorted(self.codes, self.places // 100)

    @staticmethod
    def grid(row: np.ndarray, col: pd.Series, value: pd.Series, rows: int) -> np.ndarray:
        """Sum the values in a rows x patterns array."""
        out = np.zeros((rows, P))
        np.add.at(out, (row, col.to_numpy()), value.to_numpy(float))
        return out

    def counts(self, w: np.ndarray) -> np.ndarray:
        """Return households by pattern, each department counted w times."""
        return w @ self.sums["n"]


def education(data: pd.DataFrame, places: np.ndarray, out: int | None) -> np.ndarray:
    """Return the 2002 Education index of each place, fitted without department `out` (0 for its places)."""
    kept = data[data["departamento"] != out].reset_index(drop=True)
    idx, _ = build_indices(kept, load_config(Path("config/themes.json")), pd.Series(True, index=kept.index))
    got = idx.set_index("muni_2002")["Education"].reindex(places)
    if got.isna().sum() != int((data["departamento"] == out).sum()):
        raise ValueError("a place without an Education index")
    return got.fillna(0.0).to_numpy()


def published_types() -> np.ndarray:
    """Return the published type (0, 1, 2) of each of the 192 patterns, in the order of household_types.X."""
    t = pd.read_csv("reports/tipos_hogares/patrones.csv", dtype={"size_b": str, "kids_b": str, "old_b": str})
    out = np.empty(P, dtype=int)
    out[ht.pattern_index(t)] = t["tipo"].to_numpy() - 1
    return out


def fit(counts: np.ndarray, reference: np.ndarray, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, float]:
    """Fit three types; return their labels and probabilities in the order of the reference types, and the ARI."""
    best = lca.fit(ht.X, counts, ht.LEVELS, K, rng, STARTS, lca.LONG_STOP)
    post = lca.posterior(ht.X, best["pi"], best["theta"])
    raw = post.argmax(axis=1)
    names = matched(np.arange(K).repeat(P), np.tile(reference, K), cross(raw, counts), K)[::P]
    ordered = np.zeros_like(post)
    ordered[:, names] = post
    labels = ordered.argmax(axis=1)
    return labels, ordered, lca.weighted_ari(reference, labels, counts.astype(int))


def main_probabilities(scratch: Path, reference: np.ndarray) -> np.ndarray:
    """Return each pattern's probabilities of the three types in the full main run, emigrants put back."""
    path = scratch / "homes" / "main_probabilities.npy"
    if not path.exists():
        h = Homes(pd.read_parquet(scratch / "homes.parquet"), "reb")
        np.save(path, fit(h.counts(np.ones(len(h.codes))), reference, np.random.default_rng([SEED, 1, 0]))[1])
    out: np.ndarray = np.load(path)
    return out


def cross(raw: np.ndarray, counts: np.ndarray) -> np.ndarray:
    """Return, for each raw class and pattern, the households the class holds there (flat, class by class)."""
    return np.concatenate([np.where(raw == c, counts, 0.0) for c in range(K)])


def measures(
    h: Homes, w: np.ndarray, labels: np.ndarray, post: np.ndarray, edu: np.ndarray, places: np.ndarray
) -> dict[str, float]:
    """Return every number the sentences use, each department counted w times (`places`: households by place)."""
    member = np.eye(K)[labels]
    s = {c: (w @ v) @ member for c, v in h.sums.items()}  # by type
    a = {c: v.sum() for c, v in s.items()}  # all types
    t = BIG - 1
    share, n = s["e"] / s["n"], w @ h.sums["n"]
    others = (a["e"] - s["e"][t]) / (a["n"] - s["n"][t])
    person = (s["emigrants"][t] / s["people"][t]) / (
        (a["emigrants"] - s["emigrants"][t]) / (a["people"] - s["people"][t])
    )
    rural = ht.X[:, 0] == 1
    of_big = places @ member[:, t]
    with np.errstate(invalid="ignore", divide="ignore"):
        inside = ((h.sums["e"] @ member[:, t]) / (h.sums["n"] @ member[:, t])) > (
            h.sums["e"].sum(axis=1) / h.sums["n"].sum(axis=1)
        )
    out = {
        **{f"share_{i + 1}": share[i] for i in range(K)},
        "share_all": a["e"] / a["n"],
        "log_big_all": np.log(share[t] / (a["e"] / a["n"])),
        "log_big_others": np.log(share[t] / others),
        "log_big_next": np.log(share[t] / share[:t].max()),
        "log_second_next": np.log(share[1] / max(share[0], share[2])),
        "log_person": np.log(person),
        "log_size_part": np.log(person) - np.log(share[t] / others),
        "rural_gap": n[rural] @ member[rural, t] / s["n"][t] - n[rural].sum() / a["n"],
        "education_gap": (of_big @ edu) / of_big.sum() - (places.sum(axis=1) @ edu) / places.sum(),
        "secondary_gap": s["sec"][t] / s["n"][t] - (s["sec"] / s["n"])[:t].min(),
        "lookalikes_per_100": 100 * ((w @ (h.sums["n"] - h.sums["u"])) @ post[:, t]) / a["n"],
        "without_emigrant": 1 - s["u"][t] / s["n"][t],
        "departments_above": float((inside & (w > 0)).sum()),
        "households": a["n"],
        "households_big": s["n"][t],
    }
    for g in GOODS:
        rate = s[g] / s[f"{g}_base"]
        low = g in ("refrigeradora", "internet")
        out[f"{g}_gap"] = rate[t] - (rate[:t].min() if low else rate[:t].max())
    return {k: float(v) for k, v in out.items()}


def rule(counts: np.ndarray, stream: int) -> dict[str, object]:
    """Apply the plan's rule for the number of types, fitting only the numbers it needs to reach its choice."""
    bic: dict[int, float] = {}

    def get(k: int) -> tuple[float, np.ndarray]:
        f = lca.fit(ht.X, counts, ht.LEVELS, k, np.random.default_rng([SEED, stream, k]), STARTS, lca.LONG_STOP)
        bic[k] = lca.bic(f["ll"], k, ht.LEVELS, counts.sum())
        return bic[k], lca.posterior(ht.X, f["pi"], f["theta"]).argmax(axis=1)

    labels = {k: get(k)[1] for k in (1, 2)}
    trail = []
    for k in gt.CANDIDATES:
        labels[k + 1] = get(k + 1)[1]
        gain = (bic[k] - bic[k + 1]) / (bic[1] - bic[2])
        size = float(np.bincount(labels[k], weights=counts, minlength=k).min())
        ok = gain < gt.GAIN_SHARE and size >= ht.MIN_HOUSEHOLDS
        ari = ht.stability(counts, k, labels[k]) if ok else None
        trail.append({"k": k, "gain_share": gain, "smallest": size, "ari": ari})
        if ari is not None and ari >= gt.ARI_MIN:
            return {"k": k, "stable": True, "trail": trail}
    return {"k": 2, "stable": False, "trail": trail}


def job(args: tuple[str, str, int]) -> None:
    """Run one refit and save it: kind "rule" or "refit", version, and the department left out (-1: none)."""
    kind, version, i = args
    path = Path(sys.argv[1]).expanduser() / "homes" / f"{kind}-{version}-{i + 1:03d}.json"
    if path.exists():
        return
    h, reference = Homes(pd.read_parquet(path.parents[1] / "homes.parquet"), version), published_types()
    w = np.ones(len(h.codes))
    if kind == "bootstrap":
        w = np.bincount(np.random.default_rng([SEED, 7, i]).integers(0, len(w), len(w)), minlength=len(w)).astype(float)
    elif i >= 0:
        w[i] = 0
    counts = h.counts(w)
    if kind == "rule":
        out: dict[str, object] = rule(counts, i + 1)
    else:
        labels, post, ari = fit(counts, reference, np.random.default_rng([SEED, 1, i + 1]))
        out = {"ari": ari, "changed": int((labels != reference)[counts > 0].sum())}
        if kind == "refit":
            data = pd.read_csv("data/derived/dataset_dev.csv")
            edu = education(data, h.places, int(h.codes[i]) if i >= 0 else None)
            places = h.by_place * w[h.place_dep][:, None]
            out |= {
                "refitted": measures(h, w, labels, post, edu, places),
                "kept": measures(h, w, reference, main_probabilities(path.parents[1], reference), edu, places),
            }
    part = path.with_suffix(".part")
    part.write_text(json.dumps(out), encoding="utf-8")
    part.rename(path)


def draws(scratch: Path) -> None:
    """Resample whole departments with the types kept: 2,000 draws of every measure, both versions."""
    data = pd.read_csv("data/derived/dataset_dev.csv")
    reference = published_types()
    for version in ("reb", "stay"):
        path = scratch / "homes" / f"draws-{version}.parquet"
        if path.exists():
            continue
        h = Homes(pd.read_parquet(scratch / "homes.parquet"), version)
        post = main_probabilities(scratch, reference)
        edu, rng, rows = education(data, h.places, None), np.random.default_rng([SEED, 8]), []
        for _ in range(DRAWS):
            w = np.bincount(rng.integers(0, len(h.codes), len(h.codes)), minlength=len(h.codes)).astype(float)
            rows.append(measures(h, w, reference, post, edu, h.by_place * w[h.place_dep][:, None]))
        pd.DataFrame(rows).to_parquet(path, index=False)


def main() -> None:
    """Run every refit."""
    scratch, processes = Path(sys.argv[1]).expanduser(), int(sys.argv[2])
    (scratch / "homes").mkdir(exist_ok=True)
    main_probabilities(scratch, published_types())
    jobs = [("refit", v, i) for v in ("reb", "stay") for i in range(-1, 18)]
    jobs += [("rule", "reb", i) for i in range(-1, 18)] + [("rule", "stay", -1)]
    jobs += [("bootstrap", "reb", b) for b in range(RESAMPLES)]
    with ProcessPoolExecutor(processes) as pool:
        for n, _ in enumerate(pool.map(job, jobs), 1):
            if n % 20 == 0:
                sys.stdout.write(f"{n} of {len(jobs)}\n")
                sys.stdout.flush()
    draws(scratch)


if __name__ == "__main__":
    main()
