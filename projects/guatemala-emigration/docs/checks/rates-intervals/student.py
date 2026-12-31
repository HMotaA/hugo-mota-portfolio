"""The studentised bootstrap of RULE.md: in every resample, the log rate with its own map and its own jackknife error.

The refits, held-out fits and maps are those of `../map-refit/nested.py`. What is new is each resample's error: every
distinct department left out with all its copies, and the map fitted again without its held-out cells.
"""

# ruff: noqa: E402 - nested sets the thread limits before numpy is imported

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parents[1] / "map-refit"), str(Path(__file__).parent)]
from nested import BINS, LOW, NT, WIDE, Array, Design, Inner, careful, newton  # noqa: I001 - thread limits first
from fitter import Work

import numpy as np
from numba import njit


@njit(cache=True)
def pile_by(combo, py, first, dep, trait, place, counts):  # type: ignore[no-untyped-def]  # noqa: ANN001, ANN201, PLR0913
    """Sum person-years, and person-years times logit p, by department and bin. Cells are sorted by municipality."""
    out = np.zeros((len(counts), 2, BINS))
    for m in range(len(dep)):
        d = dep[m]
        if counts[d] == 0:
            continue
        for i in range(first[m], first[m + 1]):
            x = trait[d, combo[i]] + place[m]
            k = min(max(int((x - LOW) / WIDE), 0), BINS - 1)
            y = counts[d] * py[i]
            out[d, 0, k] += y
            out[d, 1, k] += y * x
    return out


class Curve:
    """Each group's log rate as a second-order curve in the mapped coefficients, around one fit.

    A rate depends on (coefficients, map) only through a + b x intercept and b x every other coefficient. Chances are
    small, so the rate is close to a sum of exponentials, whose log has the mean and covariance of the columns, weighted
    by each cell's expected departures, as its first and second derivatives.
    """

    def __init__(self, design: Design, middle: Array, groups: Array) -> None:
        """Expand at the mapped coefficients `middle`, for the groups marked."""
        d, c = design, design.cells
        trait = np.zeros(len(d.combos))
        flags = np.zeros((len(d.combos), 1 + NT), dtype=np.float32)
        flags[:, 0] = 1
        for j in range(d.combos.shape[1]):
            at = np.flatnonzero(d.combos[:, j] >= 0)
            trait[at] += middle[1 + d.combos[at, j]]
            flags[at, 1 + d.combos[at, j]] = 1
        place = np.exp(middle[0] + c.x @ middle[1 + NT :])
        n = c.x.shape[1]
        i, j = np.triu_indices(n)
        parts = np.column_stack([np.ones(len(place)), c.x, c.x[:, i] * c.x[:, j]]) * place[:, None]
        by = np.asarray(d.m @ parts) * np.exp(trait)[:, None]  # combinations x (weight, 12 sums, 78 products)
        g = d.g[np.flatnonzero(groups)].astype(float)
        total = np.asarray(g @ by)
        w = total[:, 0]
        size = 1 + NT + n
        first, second = np.zeros((len(w), size)), np.zeros((len(w), size, size))
        first[:, : 1 + NT] = np.asarray(g @ (flags * by[:, :1])) / w[:, None]
        first[:, 1 + NT :] = total[:, 1 : 1 + n] / w[:, None]
        for a in range(1 + NT):
            part = flags[:, a : a + 1]
            second[:, a, : 1 + NT] = np.asarray(g @ (part * flags * by[:, :1])) / w[:, None]
            cross = np.asarray(g @ (part * by[:, 1 : 1 + n])) / w[:, None]
            second[:, a, 1 + NT :], second[:, 1 + NT :, a] = cross, cross
        square = total[:, 1 + n :] / w[:, None]
        second[:, 1 + NT + i, 1 + NT + j], second[:, 1 + NT + j, 1 + NT + i] = square, square
        self.middle, self.first = middle, first
        self.second = second - first[:, :, None] * first[:, None, :]

    def gap(self, at: Array, to: Array) -> Array:
        """Return how far each group's log rate moves from coefficients `at` to each row of `to` (rows x groups)."""
        step, off = to - at, at - self.middle
        bend = np.einsum("gij,ri->rgj", self.second, off[None] + step / 2)
        out: Array = step @ self.first.T + np.einsum("rgj,rj->rg", bend, step)
        return out


def mapped(beta: Array, a: Array, b: Array) -> Array:
    """Return the coefficients after the map logit rate = a + b logit p."""
    out: Array = beta * b[:, None]
    out[:, 0] += a
    return out


class Student(Inner):
    """Refits of one design, with each resample's own error."""

    def tables(self, beta: Array, r: int) -> tuple[Array, Array]:
        """Return the departments drawn in resample r, and their held-out cells by bin."""
        d, c = self.design, self.cells
        at = np.flatnonzero(self.which == r)
        full = np.zeros((d.nd, beta.shape[1]))
        full[self.dep[at]] = beta[at]
        trait = np.zeros((d.nd, len(d.combos)))
        for j in range(d.combos.shape[1]):
            ok = d.combos[:, j] >= 0
            trait[:, ok] += full[:, 1 + d.combos[ok, j]]
        place = full[c.dep, 0] + (c.x * full[c.dep, 1 + NT :]).sum(axis=1)
        return at, pile_by(self.combo, self.py, self.first, c.dep, trait, place, self.counts[r])[self.dep[at]]

    def maps_without(self, ev: Array, beta: Array) -> tuple[Array, Array]:
        """Fit each resample's map with all its departments (row 0) and without each: resamples x (1 + pairs)."""
        total, score = self.scores(ev)
        n, k = len(self.counts), len(self.dep)
        a, b, a_out, b_out = (np.full(size, np.nan) for size in (n, n, k, k))
        many = self.counts[self.which, self.dep]
        e, ex = many * total[self.dep], many * (score[self.dep] * beta).sum(axis=1)
        for r in range(n):
            at = np.flatnonzero(self.which == r)
            if not np.isfinite(beta[at]).all():
                continue
            at, t = self.tables(beta, r)
            used = np.flatnonzero(t[:, 0].any(axis=0))
            t = t[:, :, used]
            keep = np.vstack([np.ones(len(at)), 1 - np.eye(len(at))])
            py, sums = np.tensordot(keep, t[:, 0], 1), np.tensordot(keep, t[:, 1], 1)
            py = np.where(py > 1e-6, py, 0)  # noqa: PLR2004 - what is left of a subtraction
            mean = np.divide(sums, py, out=np.zeros_like(py), where=py > 0)
            one, two = newton(py, mean, keep @ e[at], keep @ ex[at])
            a[r], b[r], a_out[at], b_out[at] = one[0], two[0], one[1:], two[1:]
        return np.r_[a, a_out], np.r_[b, b_out]

    def errors(self, gaps: Array) -> Array:
        """Return each resample's jackknife error of the log rate, from its gaps without each department."""
        n, m = self.design.nd, self.counts[self.which, self.dep]
        part = ((n - m) ** 2 / (m * n * (n - 1)))[:, None] * gaps**2
        out = np.zeros((len(self.counts), gaps.shape[1]))
        np.add.at(out, self.which, part)
        return np.sqrt(out)

    def pivots(self, ev: Array, work: Work, sd_muni: float, groups: Array, exact: bool = False) -> tuple[Array, Array]:
        """Return each resample's log rate (all groups) and its own error (the groups marked), one row per group.

        exact: every rate of a fit without one department is computed cell by cell; otherwise by `Curve`.
        """
        beta, beta_out = careful(work, self.counts, sd_muni)[1], careful(work, self.without, sd_muni)[1]
        a, b = self.maps_without(ev, beta_out)
        n, d = len(beta), self.design
        blocks = [slice(i, min(i + 40, n)) for i in range(0, n, 40)]
        rates = np.hstack([d.rates(beta[k], a[k], b[k]) for k in blocks])
        if exact:
            parts = [slice(i, i + 40) for i in range(0, len(self.dep), 40)]
            out = np.hstack([d.rates(beta_out[k], a[n:][k], b[n:][k]) for k in parts])
            gaps = (np.log(out) - np.log(rates)[:, self.which])[groups].T
        else:
            here, there = mapped(beta, a[:n], b[:n]), mapped(beta_out, a[n:], b[n:])
            curve = Curve(d, np.nanmedian(here, axis=0), groups)
            gaps = np.vstack([curve.gap(here[r], there[self.which == r]) for r in range(n)])
        return np.log(rates), self.errors(gaps).T
