"""The 200 refits of Part 4's rates, each with its own recalibration map (RULE.md).

Inside a resample, each distinct department is left out with all its copies, its cells are predicted by the fit on the
rest, and the map is fitted on those held-out predictions, counted as often as the department was drawn. All fits use
the linearised products of `../rates-coverage/engine.py`.
"""

# ruff: noqa: E402 - engine sets the thread limits before numpy is imported

import sys
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parent / "rates-coverage")]
from engine import DEP_GRID, NT, Array, Design, refit  # noqa: I001 - thread limits first
from fitter import Work

import numpy as np
from numba import njit

LOW, WIDE, BINS = -25.0, 0.005, 8000  # narrow bins of logit p, from -25 to 15


@njit(cache=True)
def pile(combo, py, first, dep, trait, place, counts):  # type: ignore[no-untyped-def]  # noqa: ANN001, ANN201, PLR0913
    """Sum person-years, and person-years times logit p, by bin. Cells are sorted by municipality."""
    out = np.zeros((BINS, 2))
    for m in range(len(dep)):
        d = dep[m]
        if counts[d] == 0:
            continue
        for i in range(first[m], first[m + 1]):
            x = trait[d, combo[i]] + place[m]
            k = min(max(int((x - LOW) / WIDE), 0), BINS - 1)
            y = counts[d] * py[i]
            out[k, 0] += y
            out[k, 1] += y * x
    return out


def newton(py: Array, x: Array, e: Array, ex: Array) -> tuple[Array, Array]:
    """Fit logit rate = a + b x (binomial) for each row; a row that does not settle gives NaN.

    py, x: person-years and mean logit p by row and bin. e, ex: departures, and departures times logit p, by row.
    """
    total = py.sum(axis=1)
    middle = (py * x).sum(axis=1) / total
    x = np.where(py > 0, x - middle[:, None], 0.0)
    ex = ex - middle * e
    b = np.ones(len(py))
    a = np.log(e / (py * np.exp(np.minimum(middle[:, None] + x, 0.0))).sum(axis=1)) + middle
    done = np.zeros(len(py), dtype=bool)
    for _ in range(60):
        p = 1 / (1 + np.exp(-(a[:, None] + b[:, None] * x)))
        w = py * p * (1 - p)
        g0, g1 = e - (py * p).sum(axis=1), ex - (py * p * x).sum(axis=1)
        s0, s1, s2 = w.sum(axis=1), (w * x).sum(axis=1), (w * x * x).sum(axis=1)
        det = s0 * s2 - s1**2
        da, db = (s2 * g0 - s1 * g1) / det, (s0 * g1 - s1 * g0) / det
        a, b = a + np.clip(da, -1, 1), b + np.clip(db, -0.3, 0.3)
        done = np.maximum(np.abs(da), np.abs(db)) < 1e-8  # noqa: PLR2004 - far below any printed digit
        if done.all():
            break
    return np.where(done, a - b * middle, np.nan), np.where(done, b, np.nan)


def careful(work: Work, counts: Array, sd_muni: float) -> tuple[Array, Array]:
    """Refit every row of counts, searching the department spread; a row that cannot be solved gives NaN."""
    try:
        return refit(work, counts, sd_muni, None)
    except np.linalg.LinAlgError:
        sds, beta = np.full(len(counts), np.nan), np.full((len(counts), work.q.shape[1]), np.nan)
        for i, row in enumerate(counts):
            try:
                sds[i : i + 1], beta[i : i + 1] = refit(work, row[None], sd_muni, None)
            except np.linalg.LinAlgError:
                continue
        return sds, beta


@dataclass
class Nested:
    """The refits of one dataset."""

    fixed: Array  # groups x resamples, with the full data's map (the published procedure)
    moved: Array  # groups x resamples, each with its own map
    a: Array
    b: Array
    at_low: int  # fits whose department spread stopped at the low end of its grid (0.05)
    at_high: int  # and at the high end (2.0)


class Inner:
    """Refits the map inside resamples of one design."""

    def __init__(self, design: Design, counts: Array) -> None:
        """Sort the cells by municipality and list every held-out fit: (resample, department) and its counts."""
        c = self.cells = design.cells
        self.design, self.counts = design, counts
        order = np.argsort(c.muni, kind="stable")
        self.order, self.combo, self.py = order, design.combo[order].astype(np.int32), c.py[order].astype(float)
        self.first = np.r_[0, np.cumsum(np.bincount(c.muni, minlength=design.nm))]
        self.which, self.dep = np.nonzero(counts)
        self.without = counts[self.which].astype(float)
        self.without[np.arange(len(self.dep)), self.dep] = 0

    def scores(self, ev: Array) -> tuple[Array, Array]:
        """Return departures by department, and departures times each column of the model."""
        c, nd = self.cells, self.design.nd
        of = c.dep[c.muni]
        total = np.bincount(of, weights=ev, minlength=nd)
        out = np.zeros((nd, len(self.design.names)))
        out[:, 0] = total
        for j in range(c.codes.shape[1]):
            at = c.codes[:, j] >= 0
            np.add.at(out, (of[at], 1 + c.codes[at, j]), ev[at])
        town = np.bincount(c.muni, weights=ev, minlength=self.design.nm)
        np.add.at(out, (c.dep, slice(1 + NT, None)), town[:, None] * c.x)
        return total, out

    def maps(self, ev: Array, beta: Array) -> tuple[Array, Array]:
        """Fit each resample's map. `beta`: the coefficients of every held-out fit, in the order of `which`, `dep`."""
        d, c = self.design, self.cells
        total, score = self.scores(ev)
        n = len(self.counts)
        py, sums = np.zeros((n, BINS)), np.zeros((n, BINS))
        codes = d.combos
        for r in range(n):
            at = self.which == r
            full = np.zeros((d.nd, beta.shape[1]))
            full[self.dep[at]] = beta[at]
            if not np.isfinite(full).all():
                continue  # no map: `newton` gives NaN for an empty row
            trait = np.zeros((d.nd, len(codes)))
            for j in range(codes.shape[1]):
                ok = codes[:, j] >= 0
                trait[:, ok] += full[:, 1 + codes[ok, j]]
            place = full[c.dep, 0] + (c.x * full[c.dep, 1 + NT :]).sum(axis=1)
            t = pile(self.combo, self.py, self.first, c.dep, trait, place, self.counts[r])
            py[r], sums[r] = t[:, 0], t[:, 1]
        e = self.counts @ total
        ex = np.bincount(self.which, weights=self.counts[self.which, self.dep] * (score[self.dep] * beta).sum(axis=1),
                         minlength=n)  # fmt: skip
        a, b = np.full(n, np.nan), np.full(n, np.nan)
        good = (py.sum(axis=1) > 0) & np.isfinite(ex) & (e > 0)
        used = np.flatnonzero(py.any(axis=0))
        py, sums = py[:, used], sums[:, used]
        mean = np.divide(sums, py, out=np.zeros_like(py), where=py > 0)
        a[good], b[good] = newton(py[good], mean[good], e[good], ex[good])
        return a, b

    def run(self, ev: Array, work: Work, sd_muni: float, ab: tuple[float, float]) -> Nested:
        """Return the refitted rates with the full data's map `ab` and with each resample's own."""
        sds, beta = careful(work, self.counts, sd_muni)
        sds_out, beta_out = careful(work, self.without, sd_muni)
        a, b = self.maps(ev, beta_out)
        n = len(beta)
        all_beta, all_a, all_b = np.vstack([beta, beta]), np.r_[np.full(n, ab[0]), a], np.r_[np.full(n, ab[1]), b]
        parts = [slice(i, i + 40) for i in range(0, 2 * n, 40)]  # in parts, to need less memory
        both = np.hstack([self.design.rates(all_beta[k], all_a[k], all_b[k]) for k in parts])
        found = np.log(np.r_[sds, sds_out])
        low, high = (found <= DEP_GRID[0] + 1e-9).sum(), (found >= DEP_GRID[-1] - 1e-9).sum()
        return Nested(both[:, :n], both[:, n:], a, b, int(low), int(high))
