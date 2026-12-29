"""Part 4's published rates and their intervals, made again fast enough to repeat a thousand times.

One dataset goes through the published steps: the logistic mixed model on the 18 departments, 18 fits that leave a
department out, the recalibration map from those held-out predictions, the rate of each published group with the place
effects at 0, and 200 refits on resamples of departments that keep the map. A department drawn twice counts as two.

Every fit uses the weighted cross-products by department of `../part4-coverage/fitter.py`, linearised once at the full
fit. A resample only counts each department's products as often as it was drawn. `prove.py` compares this shortcut with
refits linearised again, and with the published intervals.
"""

# ruff: noqa: E402 - fitter sets the thread limits before numpy is imported

import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parent / "part4-coverage"), str(Path(__file__).parents[3])]
from fitter import Array, Cells, Fit, Work, totals  # noqa: I001 - fitter sets the thread limits before numpy is imported

import numpy as np
import pandas as pd
from numba import njit
from scipy import sparse

from src import part4_final as fn
from src import part4_tables as tb

NT = 29  # trait columns of the model; column 0 is the intercept, 30 to 41 are the 12 conditions
INPUTS = (
    "Services", "Housing", "Education", "Farm", "Labour", "Age", "Urban__urbana", "Identity__maya",
    "Identity__idioma_maya", "emig_previa_1992_2002_pct", "dist_capital_km", "dist_frontera_mx_km",
)  # fmt: skip
FIRST = {"sex": "1", "age_b": "10", "t": "2008"}  # the reference levels that the tables need by name
FAULTY_SD = 0.02  # the department SD that the published fit stopped at
DEP_GRID = np.log(np.geomspace(0.05, 2.0, 24))  # the bounds of the corrected search, `../part4-variance/search.R`
MUNI_GRID = np.log(np.geomspace(0.2, 3.0, 24))
REFITS = 200


@njit(cache=True)
def muni_out(w, c, q, dep, p_d, h_d, s):  # type: ignore[no-untyped-def]  # noqa: ANN001, ANN201, PLR0913
    """Integrate the municipality effects out: products, right sides and criterion of each department."""
    nd, n = len(p_d), q.shape[1]
    a, h, rest = p_d.copy(), h_d.copy(), np.zeros(nd)
    for m in range(len(w)):
        d = dep[m]
        t = s * s / (1 + w[m] * s * s)
        rest[d] += np.log(1 + w[m] * s * s) - t * c[m] ** 2
        for i in range(n):
            f = t * q[m, i]
            h[d, i] -= f * c[m]
            for j in range(n):
                a[d, i, j] -= f * q[m, j]
    return a, h, rest


def dep_out(a: Array, h: Array, rest: Array, s: float) -> tuple[Array, Array, Array]:
    """Integrate each department's effect out of what `muni_out` gives."""
    k = 1 + s * s * a[:, 0, 0]
    t = s * s / k
    q = a[:, 0, :]
    return (a - t[:, None, None] * q[:, :, None] * q[:, None, :], h - (t * h[:, 0])[:, None] * q,
            rest + np.log(k) - t * h[:, 0] ** 2)  # fmt: skip


def solve(parts: tuple[Array, Array, Array], counts: Array) -> tuple[Array, Array]:
    """Return the criterion (minus twice the restricted log-likelihood) and the coefficients of each row of counts."""
    a, h, rest = parts
    n = a.shape[1]
    m = (counts @ a.reshape(len(a), -1)).reshape(-1, n, n)
    g = counts @ h
    beta = np.linalg.solve(m, g[:, :, None])[:, :, 0]
    logdet = np.linalg.slogdet(m)[1]
    return counts @ rest + logdet - (g * beta).sum(axis=1), beta


def lowest(grid: Array, value: Array) -> Array:
    """Return each column's minimum: the best grid point, moved by the parabola through its two neighbours."""
    at = value.argmin(axis=0)
    mid = np.clip(at, 1, len(grid) - 2)
    cols = np.arange(value.shape[1])
    lo, me, hi = value[mid - 1, cols], value[mid, cols], value[mid + 1, cols]
    bend = lo - 2 * me + hi
    step = np.where(bend > 0, (lo - hi) / (2 * np.where(bend > 0, bend, 1.0)), 0.0)
    out: Array = np.where(at == mid, grid[mid] + np.clip(step, -1, 1) * (grid[1] - grid[0]), grid[at])
    return out


def refit(work: Work, counts: Array, sd_muni: float | None, sd_dep: float | None) -> tuple[Array, Array]:
    """Fit every row of counts (times each department enters), searching the SD that is None: SDs and coefficients."""
    args = (work.w, work.c, work.q, work.dep, work.p_d, work.h_d)
    counts = np.asarray(counts, dtype=float)
    out = np.empty((len(counts), work.q.shape[1]))
    if sd_dep is None:
        if sd_muni is None:
            raise ValueError("one of the two SDs must be held")
        inner = muni_out(*args, sd_muni)
        found = lowest(DEP_GRID, np.array([solve(dep_out(*inner, np.exp(x)), counts)[0] for x in DEP_GRID]))
        for i, x in enumerate(found):
            out[i] = solve(dep_out(*inner, np.exp(x)), counts[[i]])[1][0]
    else:
        value = [solve(dep_out(*muni_out(*args, np.exp(x)), sd_dep), counts)[0] for x in MUNI_GRID]
        found = lowest(MUNI_GRID, np.array(value))
        for i, x in enumerate(found):
            out[i] = solve(dep_out(*muni_out(*args, np.exp(x)), sd_dep), counts[[i]])[1][0]
    return np.exp(found), out


def draws(n_dep: int, count: int = REFITS) -> Array:
    """Return how often each department enters each published resample (`src/part4_final.draw`)."""
    return np.array([np.bincount(fn.draw(b, n_dep), minlength=n_dep) for b in range(count)])


@njit(cache=True)
def held_out(codes, muni, dep, py, ev, trait, place, low, wide, bins):  # type: ignore[no-untyped-def]  # noqa: ANN001, ANN201, PLR0913
    """Sum person-years, departures and py times logit p by department and narrow bin of the held-out logit p."""
    out = np.zeros((len(trait), bins, 3))
    for i in range(len(muni)):
        d = dep[muni[i]]
        x = place[muni[i]]
        for c in codes[i]:
            if c >= 0:
                x += trait[d, c]
        k = min(max(int((x - low) / wide), 0), bins - 1)
        out[d, k, 0] += py[i]
        out[d, k, 1] += ev[i]
        out[d, k, 2] += py[i] * x
    return out


@dataclass
class Rates:
    """What one procedure gives on one dataset."""

    point: Array  # the rate of each published group
    refits: Array  # groups x 200
    jack: Array  # groups x departments: the rate without each department, with the map without it
    ab: tuple[float, float]


class Design:
    """The cells, plus the published groups as sums over trait combinations and municipalities."""

    def __init__(self, path: Path, tables: Path = Path("reports/probabilidades")) -> None:
        """Read the cells that `../fit-audit/part4.py load` makes and the shown rows of the published tables."""
        c = self.cells = Cells(path)
        self.nd, self.nm = len(c.labels), len(c.dep)
        self.names = ["(Intercept)", *c.names, *INPUTS]
        self.tables = tables
        self.index()

    def index(self) -> None:
        """Build the combinations of the window, their person-years by municipality and the groups."""
        c = self.cells
        base = np.int64(NT + 2)
        key = np.zeros(len(c.muni), dtype=np.int64)
        for j in range(c.codes.shape[1]):
            key = key * base + c.codes[:, j] + 1
        _, first, combo = np.unique(key, return_index=True, return_inverse=True)
        self.combos = c.codes[first]
        level = self.levels(self.combos)
        ok = level["t"].astype(int).between(*tb.YEARS).to_numpy()
        self.window = ok[combo]
        self.combo = combo
        shape = (len(first), self.nm)
        self.m = sparse.csr_matrix(
            (c.py[self.window].astype(np.float32), (combo[self.window], c.muni[self.window])), shape=shape
        )
        self.mt = self.m.T.tocsr()
        self.men = (level["sex"] == "1").to_numpy()
        self.groups(level.assign(age_b=level["age_b"].astype(int), age_g=level["age_b"].astype(int).map(tb.AGE_GROUP)))
        self.py_g = self.collect(c.py)

    def levels(self, codes: Array) -> pd.DataFrame:
        """Return the level of every key of rows of trait codes, as text ('' for an unnamed reference)."""
        keys = ("sex", "age_b", "t", "area", "ident", "size_b", "kids_b")
        out = {}
        for j, k in enumerate(keys):
            names = np.array([FIRST.get(k, "reference"), *[n.removeprefix(k) for n in self.cells.names]])
            out[k] = names[codes[:, j] + 1]
        return pd.DataFrame(out)

    def groups(self, level: pd.DataFrame) -> None:
        """Read the shown rows of crossings 1 to 8 and point each to its combinations, or to a department and sex."""
        rows, which, cols, dep, labels = [], [], [], [], []
        for n in range(1, 9):
            by = [k for part in tb.CROSSINGS[n] for k in part]
            t = pd.read_csv(self.tables / f"cruce_{n}.csv", dtype=str)
            t = t[t["mostrado"] == "True"].reset_index(drop=True)
            for i, r in t.iterrows():
                g = len(rows)
                rows.append((n, int(str(i))))
                labels.append(r)
                if n == 8:  # noqa: PLR2004 - sex by department
                    dep.append((g, int(r["sex"]) - 1, int(np.flatnonzero(self.cells.labels == int(r["dep"]))[0])))
                    continue
                hit = np.ones(len(level), dtype=bool)
                for k in by:
                    known = set(level[k].astype(str))
                    want = r[k]
                    hit &= (level[k].astype(str) == (want if want in known else "reference")).to_numpy()
                    if want not in known and "reference" not in known:
                        raise ValueError(f"crossing {n}: no level {want} of {k}")
                at = np.flatnonzero(hit)
                which.append(np.full(len(at), g))
                cols.append(at)
        self.rows = pd.DataFrame(rows, columns=["crossing", "row"])
        self.labels = pd.DataFrame(labels).reset_index(drop=True)
        i, j = np.concatenate(which), np.concatenate(cols)
        self.g = sparse.csr_matrix((np.ones(len(i), dtype=np.float32), (i, j)), shape=(len(rows), len(level)))
        self.g_dep = np.array(dep, dtype=int).reshape(-1, 3)
        self.own = np.zeros((self.nm, self.nd), dtype=np.float32)
        self.own[np.arange(self.nm), self.cells.dep] = 1

    def collect(self, value: Array) -> Array:
        """Sum one number per cell over each published group."""
        c, w = self.cells, self.window
        by = np.bincount(self.combo[w], weights=value[w], minlength=len(self.combos))
        out: Array = self.g @ by
        man = self.men[self.combo[w]]
        for s, at in ((0, man), (1, ~man)):
            d = np.bincount(c.dep[c.muni[w][at]], weights=value[w][at], minlength=self.nd)
            pick = self.g_dep[self.g_dep[:, 1] == s]
            out[pick[:, 0]] = d[pick[:, 2]]
        return out

    def rates(self, beta: Array, a: Array, b: Array) -> Array:
        """Return the mapped rate of each group for each row of coefficients, place effects at 0.

        expit(z) is taken as e^z - e^2z + e^3z, which splits into a municipality part and a trait part.
        """
        trait = np.zeros((len(self.combos), len(beta)))
        for j in range(self.combos.shape[1]):
            c = self.combos[:, j]
            trait[c >= 0] += beta[:, 1 : 1 + NT].T[c[c >= 0]]
        place = a + b * (beta[:, 0] + self.cells.x @ beta[:, 1 + NT :].T)
        total = np.zeros((self.g.shape[0], len(beta)))
        for power, sign in ((1, 1.0), (2, -1.0), (3, 1.0)):
            t, p = np.exp(power * b * trait).astype(np.float32), np.exp(power * place).astype(np.float32)
            total += sign * (self.g @ (t * (self.m @ p)))
            for s, at in ((0, self.men), (1, ~self.men)):
                d = self.own.T @ (p * (self.mt @ (t * at[:, None].astype(np.float32))))
                pick = self.g_dep[self.g_dep[:, 1] == s]
                total[pick[:, 0]] += sign * d[pick[:, 2]]
        out: Array = total / self.py_g[:, None]
        return out

    def maps(self, ev: Array, left_out: Array) -> tuple[Array, Array]:
        """Fit the map on the held-out predictions: over all departments, then without each one in turn."""
        c = self.cells
        place = left_out[c.dep, 0] + (c.x * left_out[c.dep, 1 + NT :]).sum(axis=1)
        trait = left_out[:, 1 : 1 + NT]
        wide, bins = 0.005, 8000  # logit p from -25 to 15
        t = held_out(c.codes, c.muni, c.dep, c.py, ev, trait, place, -25.0, wide, bins)
        keep = np.vstack([np.ones(self.nd), 1 - np.eye(self.nd)])
        py, e, x = (np.tensordot(keep, t[:, :, i], 1) for i in range(3))
        x = np.divide(x, py, out=np.zeros_like(x), where=py > 0)
        middle = (py * x).sum(axis=1, keepdims=True) / py.sum(axis=1, keepdims=True)
        x = x - middle  # centred, and started at the right total, so that Newton's steps stay short
        b = np.ones((len(keep), 1))
        a = middle + np.log(e.sum(axis=1, keepdims=True) / (py * np.exp(middle + x)).sum(axis=1, keepdims=True))
        for _ in range(50):
            p = 1 / (1 + np.exp(-(a + b * x)))
            r, w = e - py * p, py * p * (1 - p)
            g0, g1, s0, s1, s2 = (v.sum(axis=1, keepdims=True) for v in (r, r * x, w, w * x, w * x * x))
            det = s0 * s2 - s1**2
            da, db = (s2 * g0 - s1 * g1) / det, (s0 * g1 - s1 * g0) / det
            a, b = a + np.clip(da, -1, 1), b + np.clip(db, -0.3, 0.3)
            if max(np.abs(da).max(), np.abs(db).max()) < 1e-8:  # noqa: PLR2004 - far below any printed digit
                return (a - b * middle)[:, 0], b[:, 0]
        raise RuntimeError("the recalibration map did not converge")

    def publish(
        self, ev: Array, work: Work, full: Array, sds: tuple[float | None, float | None], counts: Array
    ) -> Rates:
        """Do the published steps after the full fit. `sds`: municipality and department SD held (None: searched)."""
        left_out = refit(work, 1 - np.eye(self.nd), *sds)[1]
        a, b = self.maps(ev, left_out)
        both = np.vstack([full, left_out, refit(work, counts, *sds)[1]])
        n = 1 + self.nd
        r = self.rates(both, np.r_[a, np.full(len(counts), a[0])], np.r_[b, np.full(len(counts), b[0])])
        return Rates(r[:, 0], r[:, n:], r[:, 1:n], (float(a[0]), float(b[0])))

    def fit(self, ev: Array, at: tuple[Array, Array]) -> tuple[Work, Fit, Fit]:
        """Return the linearised model, the corrected full fit and the published one with its lost department SD.

        `at`: trait and place effects to start from. Each place first moves to its own observed over expected ones:
        without that, the fitter's full steps overshoot where a municipality is far from the average.
        """
        c, none = self.cells, np.zeros(self.nd)
        seen, place = np.bincount(c.muni, weights=ev), at[1]
        for _ in range(2):
            gap = totals(c.codes, c.muni, c.dep, c.py, ev, at[0], place, none)[1]
            place = place + np.log((seen + 0.5) / (seen - gap + 0.5))
        work, full, _ = c.fit_pql(ev, at[0], place, none, np.array([0.6, 0.8, 0.0]))
        return work, full, work.search(full.sds, fixed_dep=FAULTY_SD)

    def both(self, ev: Array, at: tuple[Array, Array], counts: Array) -> tuple[Rates, Rates, Fit]:
        """Return the rates as published (department SD lost) and corrected (searched in every resample)."""
        work, full, faulty = self.fit(ev, at)
        old = self.publish(ev, work, faulty.beta, (None, FAULTY_SD), counts)
        new = self.publish(ev, work, full.beta, (float(full.sds[1]), None), counts)
        return old, new, full
