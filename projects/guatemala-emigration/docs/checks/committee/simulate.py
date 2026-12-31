"""Part c, second half: what the spatial term says when the urban slope is 0 and an unmeasured condition makes the gap.

Run from the project root: .venv/bin/python docs/checks/committee/simulate.py run|report
Datasets come in blocks of 25, each saved to ~/gtm-work/tmp-committee, so a stopped run goes on where it was.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import cache

import common as c
import numpy as np
import pandas as pd

BLOCK, BLOCKS, WORKERS = 25, 16, 3
WORLDS = {
    1: "slope 0, nothing missing",
    2: "slope 0, missing condition as patchy as the urban share, r 0.5, makes the whole gap",
    3: "slope 0, missing condition as patchy as the urban share, r 0.3, makes the whole gap",
    4: "slope 0, missing condition as patchy as the urban share, r 0.5, makes a third of the gap",
    5: "slope 0, missing condition as smooth as the border distance, r 0.3, makes the whole gap",
    6: "true slope of the published size, nothing missing",
    7: "border distance: true slope of the published size, nothing missing",
    8: "earlier emigration: true slope of the published size, nothing missing",
}
MISSING = {2: (0.5, 1.0, "patchy"), 3: (0.3, 1.0, "patchy"), 4: (0.5, 1 / 3, "patchy"), 5: (0.3, 1.0, "smooth")}
THEME = {7: ("Geography", c.BORDER), 8: ("Earlier", c.EARLIER)}
TUNE = 400  # draws used to set the patchiness of the missing condition


@dataclass
class World:
    """Everything needed to draw a dataset: fixed part, SDs, and how the missing condition is made."""

    terms: list[str]
    fixed: np.ndarray
    n: np.ndarray
    g: np.ndarray
    sd: np.ndarray  # department, municipality, neighbour-smoothed
    root: np.ndarray  # square root of the neighbour-smoothed covariance
    u: np.ndarray  # urban share inside departments, SD 1
    r: float
    size: float  # effect of the missing condition per SD inside departments
    shrink: float  # factor on the municipality effect, so the total spread stays the same
    kind: str
    tune: float
    links: np.ndarray


def unit(v: np.ndarray) -> np.ndarray:
    """Return each column over its SD (its mean is 0)."""
    return v / np.sqrt(np.mean(v * v, axis=0))


def missing(w: World, rng: np.random.Generator, draws: int) -> np.ndarray:
    """Draw the missing condition: mean 0 and SD 1 inside departments, correlation r with the urban share."""
    m = len(w.u)
    if w.kind == "patchy":
        rough, even = unit(w.root @ rng.standard_normal((m, draws))), rng.standard_normal((m, draws))
        e, lead, mix = np.sqrt(w.tune) * rough + np.sqrt(1 - w.tune) * even, w.u, w.r
    else:
        lap = np.diag(w.links.sum(axis=1)) - w.links
        soften = np.linalg.inv(np.eye(m) + w.tune * lap)
        e, lead = soften @ rng.standard_normal((m, draws)), unit(c.within(soften @ w.u, w.g))
        mix = min(w.r / float(np.mean(lead * w.u)), 1.0)
    e = c.within(e, w.g)
    for v in (w.u, lead):  # e has no link with either
        e = e - np.outer(v, v @ e) / (v @ v)
    e = unit(e - np.outer(w.u, w.u @ e) / (w.u @ w.u))
    return unit(mix * lead[:, None] + np.sqrt(1 - mix**2) * e)


def tuned(w: World, target: float) -> World:
    """Set the patchiness so that the missing condition's average Moran's I is the target, or as near as it gets."""
    low, high = (0.0, 1.0) if w.kind == "patchy" else (0.0, 50.0)
    for _ in range(25):
        w.tune = (low + high) / 2
        got = c.moran(missing(w, np.random.default_rng([20261228, 7]), TUNE), w.links).mean()
        low, high = (w.tune, high) if got < target else (low, w.tune)
    return w


@cache
def base() -> tuple[pd.DataFrame, dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Return the study's table, the graphs and their covariances."""
    f = c.frame()
    a = {k: c.graph(f, k) for k in c.GRAPHS}
    return f, a, {k: c.fitter.neighbour(v) for k, v in a.items()}


def world(f: pd.DataFrame, k: int) -> World:
    """Build world k from the real fits."""
    _, a, smooth = base()
    theme, first = THEME.get(k, ("Urban", c.URBAN))
    terms = [first, *(t for t in c.theme_terms(theme, []) if t != first)]
    b = c.settled(c.plain(f, terms)).b.copy()
    gap = b[1]
    if k <= 5:
        b[1] = 0
    g = f["departamento"].to_numpy()
    sd = c.settled(c.spatial(f, terms, smooth["delaunay"])).sd
    val, vec = np.linalg.eigh(smooth["delaunay"])
    u = c.within(f[c.URBAN].to_numpy(), g)
    r, part, kind = MISSING.get(k, (0.0, 0.0, ""))
    w = World(
        terms,
        c.design(f, terms) @ b,
        f["n"].to_numpy(),
        g,
        sd,
        vec * np.sqrt(np.maximum(val, 0)),
        unit(u),
        r,
        0.0,
        1.0,
        kind,
        0.0,
        a["delaunay"],
    )
    if kind:
        w = tuned(
            w, float(c.moran(c.within(f[c.URBAN if kind == "patchy" else c.BORDER].to_numpy(), g)[:, None], w.links)[0])
        )
        w.size = part * gap * np.sqrt(np.mean(u * u)) / r
        centre = np.eye(len(g)) - c.fitter.same(g) / c.fitter.same(g).sum(axis=1)
        spread = np.trace(centre @ (sd[1] ** 2 * np.eye(len(g)) + sd[2] ** 2 * smooth["delaunay"]) @ centre) / len(g)
        w.shrink = np.sqrt(max(0.0, 1 - w.size**2 * (1 - r**2) / spread))
    return w


def draw(w: World, rng: np.random.Generator) -> np.ndarray:
    """Draw one dataset's emigrant households."""
    m = len(w.n)
    dep = rng.standard_normal(w.g.max() + 1)[w.g] * w.sd[0]
    muni = w.sd[1] * rng.standard_normal(m) + w.sd[2] * w.root @ rng.standard_normal(m)
    eta = w.fixed + dep + w.shrink * muni + (w.size * missing(w, rng, 1)[:, 0] if w.kind else 0)
    return rng.binomial(w.n.astype(int), 1 / (1 + np.exp(-eta))).astype(float)


def block(job: tuple[int, int]) -> None:
    """Draw and fit one block, unless its file is there."""
    k, i = job
    path = c.PARTS / f"world{k}_{i:02d}.csv"
    if path.exists():
        return
    f, _, smooth = base()
    w = world(f, k)
    rng = np.random.default_rng([20261228, k, i])
    rows = []
    for _ in range(BLOCK):
        y = draw(w, rng)
        fits = {"plain": c.plain(f, w.terms, y), **{s: c.spatial(f, w.terms, v, y) for s, v in smooth.items()}}
        rows.append({f"{s}_{x}": v for s, r in fits.items() for x, v in (("b", r.b[1]), ("se", r.se[1]), ("ok", r.ok))})
    pd.DataFrame(rows).to_csv(path.with_suffix(".tmp"), index=False)
    path.with_suffix(".tmp").rename(path)
    print(path.name, flush=True)


def wilson(k: int, n: int) -> tuple[float, float]:
    """Return the 95% Wilson interval of k out of n."""
    p, z = k / n, c.Z
    mid, half = p + z * z / (2 * n), z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (mid - half) / (1 + z * z / n), (mid + half) / (1 + z * z / n)


def report() -> None:
    """Write simulation.csv from the saved blocks."""
    f, a, _ = base()
    rows = []
    for k, name in WORLDS.items():
        t = pd.concat([pd.read_csv(c.PARTS / f"world{k}_{i:02d}.csv") for i in range(BLOCKS)])
        w = world(f, k)
        sign = 1 if k == 8 else -1  # earlier emigration is the one with a positive slope
        holds = {s: (sign * t[f"{s}_b"] - c.Z * t[f"{s}_se"]) > 0 for s in ("plain", *a)}
        first = holds["plain"]
        row = {
            "world": k,
            "what": name,
            "datasets": len(t),
            "not_settled": int((~t[["plain_ok", "delaunay_ok", "knn5_ok"]]).any(axis=1).sum()),
            "plain_excludes_0": first.mean(),
            "passed_plain": int(first.sum()),
        }
        for s, both in (("delaunay", holds["delaunay"]), ("both", holds["delaunay"] & holds["knn5"])):
            n = int(first.sum())
            hit = int((first & both).sum())
            row |= {f"holds_{s}": hit / n, **dict(zip((f"lo_{s}", f"hi_{s}"), wilson(hit, n), strict=True))}
        row |= {f"mean_{s}": t[f"{s}_b"].mean() for s in ("plain", *a)}
        if w.kind:
            z = missing(w, np.random.default_rng([20261228, 8]), TUNE)
            row |= {
                "moran_of_missing": c.moran(z, w.links).mean(),
                "r": float(np.mean(w.u @ z / len(z))),
                "effect_per_sd": w.size,
                "own_spread_left": w.shrink**2,
            }
        rows.append(row)
    c.save("simulation.csv", pd.DataFrame(rows))


def main() -> None:
    """Run the blocks that are missing, or write the table."""
    c.PARTS.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "report":
        report()
        return
    with ProcessPoolExecutor(WORKERS) as pool:
        list(pool.map(block, [(k, i) for i in range(BLOCKS) for k in WORLDS]))


if __name__ == "__main__":
    main()
