"""The four candidate intervals of RULE.md, beside the published and the recommended ones, on one dataset.

The published and recommended fits come from ../holm-spread (Laplace REML). The spatial models are fitted here by exact
REML on the working values of the published fit, with dense 266 x 266 covariances.
"""

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import lapack
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "holm-spread"))
from multilevel import START_SD, Fit, Model, Vector
from study import CONDITIONS, EARLIER, SD_MUNICIPALITY, Tests, neighbour_root, one_hot

METHODS = ("published", "recommended", "spatial_slope", "spatial_jackknife", "cr2", "between_df", "planted_1_18")
NORMAL = 1e9  # degrees of freedom that stand for the normal distribution
SD_LOW, SD_HIGH = 0.01, 5.0
FLAT = 0.01  # largest slope of the criterion, in the log SDs, at a finished fit
STEPS, LONGEST = 30, 1.5
TINY = 1e-10


def inverse(v: Vector) -> tuple[Vector, float]:
    """Return the inverse and the log determinant of a positive definite matrix."""
    low, bad = lapack.dpotrf(v, lower=1)
    if bad:
        raise np.linalg.LinAlgError
    out, _ = lapack.dpotri(low, lower=1)
    out = np.tril(out)
    return out + np.tril(out, -1).T, 2 * float(np.log(np.diag(low)).sum())


@dataclass
class Gls:
    """A fitted linear mixed model: estimates, their covariance, and what the errors need."""

    beta: Vector
    cov: Vector
    sd: Vector
    pull: Vector  # inverse covariance times X times cov
    p: Vector  # the projection that gives the residuals
    left: Vector  # p times the data
    value: float  # minus twice the log restricted likelihood, up to a constant
    ok: bool


class Reml:
    """Linear mixed model with known sampling variances and one variance per factor, each factor a matrix of columns."""

    def __init__(self, x: Vector, factors: list[Vector]) -> None:
        """Keep the fixed columns and each factor times its transpose."""
        self.x = x
        self.kernels = [f @ f.T for f in factors]

    def at(self, z: Vector, own: Vector, sd: Vector) -> Gls:
        """Solve the model at given SDs."""
        v = np.diag(own)
        for s, k in zip(sd, self.kernels, strict=True):
            v += s**2 * k
        inv, logdet = inverse(v)
        vx = inv @ self.x
        cov, more = inverse(self.x.T @ vx)
        pull = vx @ cov
        p = inv - pull @ vx.T
        left = p @ z
        return Gls(pull.T @ z, cov, np.array(sd), pull, p, left, logdet + more + float(z @ left), True)

    def fit(self, z: Vector, own: Vector, start: tuple[float, ...]) -> Gls:
        """Find the best SDs by restricted likelihood: average-information Newton steps, L-BFGS-B if they stop."""
        low, high = np.log(SD_LOW), np.log(SD_HIGH)
        t = np.clip(np.log(np.maximum(start, 0.05)), low, high)
        g = self.at(z, own, np.exp(t))
        for _ in range(STEPS):
            slope, bend = self.slopes(g, t)
            free = ~(((t <= low) & (slope > 0)) | ((t >= high) & (slope < 0)))
            if not free.any() or np.abs(slope[free]).max() < FLAT:
                return g
            h = bend[np.ix_(free, free)] + np.diag(np.maximum(2 * slope[free], 0) + 1e-6)
            step = np.zeros(len(t))
            step[free] = -np.linalg.solve(h, slope[free])
            step *= min(1.0, LONGEST / float(np.abs(step).max()))
            for _ in range(8):
                new = np.clip(t + step, low, high)
                tried = self.at(z, own, np.exp(new))
                if tried.value <= g.value + 1e-9:
                    break
                step /= 2
            else:
                break
            t, g = new, tried
        return self.search(z, own, t)

    def slopes(self, g: Gls, t: Vector) -> tuple[Vector, Vector]:
        """Return the gradient of the value in the log SDs, and its average-information curvature."""
        scale = 2 * np.exp(2 * t)
        moved = np.array([k @ g.left for k in self.kernels])
        slope = scale * (np.array([float(np.vdot(g.p, k)) for k in self.kernels]) - moved @ g.left)
        return slope, np.outer(scale, scale) * (moved @ g.p @ moved.T)

    def search(self, z: Vector, own: Vector, first: Vector) -> Gls:
        """Do the same with a general optimiser, for the few fits on which the Newton steps stop."""

        def target(t: Vector) -> tuple[float, Vector]:
            g = self.at(z, own, np.exp(t))
            return g.value, self.slopes(g, t)[0]

        low, high = np.log(SD_LOW), np.log(SD_HIGH)
        got = minimize(
            target,
            first,
            jac=True,
            method="L-BFGS-B",
            bounds=[(low, high)] * len(first),
            options={"gtol": FLAT / 2, "ftol": 1e-12, "maxiter": 200},
        )
        out = self.at(z, own, np.exp(got.x))
        edge = np.isclose(got.x, low) | np.isclose(got.x, high)
        out.ok = bool(np.all((np.abs(target(got.x)[1]) < FLAT) | edge))
        return out

    def satterthwaite(self, g: Gls, place: int) -> float:
        """Return the degrees of freedom of one coefficient's variance, from the expected REML information."""
        use = [i for i, s in enumerate(g.sd) if s > 2 * SD_LOW]
        if not use:
            return NORMAL
        moved = [g.p @ self.kernels[i] for i in use]
        info = np.array([[0.5 * float(np.vdot(a, b.T)) for b in moved] for a in moved])
        a = g.pull[:, place]
        slope = np.array([float(a @ self.kernels[i] @ a) for i in use])
        spread = float(slope @ np.linalg.solve(info, slope))
        return 2 * float(g.cov[place, place]) ** 2 / spread


def left_out(g: Gls, groups: list[Vector]) -> Vector:
    """Return the estimates without each group, the variances held: one row per group."""
    return np.array(
        [g.beta - g.pull[rows].T @ np.linalg.solve(g.p[np.ix_(rows, rows)], g.left[rows]) for rows in groups]
    )


def cr2(x: Vector, z: Vector, blocks: list[Vector], groups: list[Vector]) -> tuple[Vector, Vector, Vector]:
    """Bell-McCaffrey CR2 by group, with these blocks as the covariance: estimates, errors, Satterthwaite df."""
    whole_x, whole_z = np.empty_like(x), np.empty_like(z)
    for rows, v in zip(groups, blocks, strict=True):
        low = np.linalg.cholesky(v)
        whole_x[rows], whole_z[rows] = np.linalg.solve(low, x[rows]), np.linalg.solve(low, z[rows])
    value, vector = np.linalg.eigh(whole_x.T @ whole_x)
    root = (vector / np.sqrt(value)) @ vector.T
    hat = whole_x @ root
    beta = root @ (hat.T @ whole_z)
    e = whole_z - hat @ (hat.T @ whole_z)
    size = x.shape[1]
    total, square, cross = np.zeros(size), np.zeros((len(groups), size)), np.zeros((len(groups), size, size))
    for i, rows in enumerate(groups):
        h = hat[rows]
        lam, turn = np.linalg.eigh(np.eye(len(rows)) - h @ h.T)
        half = np.where(lam > 1e-8, 1 / np.sqrt(np.maximum(lam, TINY)), 0)  # noqa: PLR2004 - a direction with nothing left
        s = turn @ (half[:, None] * (turn.T @ (h @ root)))
        total += (s.T @ e[rows]) ** 2
        square[i] = (s**2).sum(axis=0)
        cross[i] = h.T @ s
    df = np.empty(size)
    for c in range(size):
        gram = np.diag(square[:, c]) - cross[:, :, c] @ cross[:, :, c].T
        df[c] = np.trace(gram) ** 2 / float((gram * gram).sum())
    return beta, np.sqrt(total), df


def distance_root(frame: pd.DataFrame, places: pd.DataFrame, reach_km: float = 50) -> Vector:
    """Return a matrix for effects whose correlation falls as exp(-distance / reach), scaled like neighbour_root."""
    spot = np.radians(places.set_index("muni_2002").loc[frame["muni_2002"], ["lat", "lon"]].to_numpy(dtype=float))
    lat, lon = spot[:, :1], spot[:, 1:]
    part = np.sin((lat - lat.T) / 2) ** 2 + np.cos(lat) * np.cos(lat.T) * np.sin((lon - lon.T) / 2) ** 2
    km = 2 * 6371 * np.arcsin(np.sqrt(np.clip(part, 0, 1)))
    root = np.linalg.cholesky(np.exp(-km / reach_km) + 1e-9 * np.eye(len(frame)))
    hot = one_hot(frame)
    count = hot.sum(axis=0)
    inside = root - hot @ ((hot.T @ root) / count[:, None])
    spread = (hot.T @ (inside**2).sum(axis=1)) / (count - 1)
    return root * SD_MUNICIPALITY / np.sqrt(spread @ count / count.sum())


class Candidates:
    """Every model of the 12 conditions, built once; only the counts change."""

    def __init__(self, frame: pd.DataFrame, edges: pd.DataFrame) -> None:
        """Build the models of ../holm-spread and the spatial ones."""
        self.tests = Tests(frame)
        self.hot = one_hot(frame)
        self.groups = [np.flatnonzero(self.hot[:, g]) for g in range(self.hot.shape[1])]
        near = neighbour_root(frame, edges) / SD_MUNICIPALITY
        base = [np.eye(len(frame)), self.hot, near]
        self.x = {t: m.a[:, : m.p] for t, m in self.tests.plain.items()}
        self.spatial = {t: Reml(x, base) for t, x in self.x.items()}
        self.slope = {
            c: Reml(self.x[t], [*base, self.hot * frame[c].to_numpy(dtype=float)[:, None]])
            for t, c in CONDITIONS
            if c != EARLIER
        }
        self.between = {}
        for t, x in self.x.items():
            flat = [max(float(np.ptp(x[rows, j])) for rows in self.groups) < TINY for j in range(x.shape[1])]
            self.between[t] = len(self.groups) - sum(flat)  # the intercept is one of the flat columns

    def bare(self, condition: str, theme: str, frame: pd.DataFrame) -> Reml:
        """Return the linearised random-slope model without the neighbours, to compare with the full fit."""
        slopes = self.hot * frame[condition].to_numpy(dtype=float)[:, None]
        return Reml(self.x[theme], [np.eye(len(frame)), self.hot, slopes])

    def working(self, model: Model, fit: Fit, y: Vector) -> tuple[Vector, Vector, bool]:
        """Return the working values at the published fit, their sampling variances, and whether the step converged."""
        near, plain = np.zeros(model.a.shape[1]), np.zeros(model.a.shape[1])
        near[: model.p] = fit.beta
        share = (y.sum() + 0.5) / (self.tests.n.sum() + 1)
        plain[0] = np.log(share / (1 - share))
        for first in (near, plain):
            g, u, _, w, mu, _, done = model.mode(y, self.tests.n, fit.sd**-2.0, (first, np.zeros(len(y))))
            if done:
                break
        return model.a @ g + u + (y - self.tests.n * mu) / w, 1 / w, done

    def run(self, y: Vector, only: tuple[str, ...] | None = None, *, base: bool = False) -> dict[str, Vector]:
        """Return est, se and df (method by condition), the spatial SDs and which fits failed.

        only: conditions to test; base: the published and recommended columns alone.
        """
        size = len(METHODS), len(CONDITIONS)
        out = {k: np.full(size, np.nan) for k in ("est", "se", "df")} | {"failed": np.zeros(size, dtype=bool)}
        out["sd"] = np.full((len(CONDITIONS), 4), np.nan)
        done: dict = {}
        for i, (theme, c) in enumerate(CONDITIONS):
            if only is not None and c not in only:
                continue
            if theme not in done:
                done[theme] = self.shared(theme, y, base=base)
            self.one(i, y, done[theme], out, base=base)
        return out

    def shared(self, theme: str, y: Vector, *, base: bool) -> dict:
        """Fit what all conditions of a theme share."""
        model, x = self.tests.plain[theme], self.x[theme]
        full = model.fit(y, self.tests.n, (START_SD[0], START_SD[2]))
        if base:
            return {"full": full}
        z, own, done = self.working(model, full, y)
        near = self.spatial[theme].fit(z, own, (full.sd[1] * 0.7, full.sd[0], full.sd[1] * 0.7))
        blocks = [np.diag(own[r] + full.sd[1] ** 2) + full.sd[0] ** 2 for r in self.groups]
        return {
            "full": full,
            "done": done,
            "z": z,
            "own": own,
            "near": near,
            "left": left_out(near, self.groups),
            "cr2": cr2(x, z, blocks, self.groups),
        }

    def one(self, i: int, y: Vector, got: dict, out: dict, *, base: bool) -> None:
        """Fill the row of one condition."""
        theme, c = CONDITIONS[i]
        place = 1 + self.tests.terms[theme].index(c)
        full, between, count = got["full"], self.between[theme], len(self.groups)

        def put(name: str, est: float, se: float, df: float, ok: bool) -> None:
            j = METHODS.index(name)
            out["est"][j, i], out["se"][j, i], out["df"][j, i], out["failed"][j, i] = est, se, df, not ok

        put("published", full.beta[place], full.se[place], NORMAL, full.ok)
        if c == EARLIER:
            se, ok = self.tests.jackknife(y, full, place)
            known = full.beta[place], se, ok
        else:
            f = self.tests.slope[c].fit(y, self.tests.n, (float(full.sd[0]), START_SD[1], float(full.sd[1])))
            known = f.beta[place], f.se[place], f.ok
        put("recommended", known[0], known[1], count - 1, known[2])
        put("between_df", known[0], known[1], between, known[2])
        if base:
            return
        near, done = got["near"], got["done"]
        off = got["left"][:, place] - near.beta[place]
        total = float(off @ off)
        put("spatial_jackknife", near.beta[place], np.sqrt(total * (count - 1) / count), count - 1, near.ok and done)
        put("planted_1_18", near.beta[place], np.sqrt(total / count), count - 1, near.ok and done)
        beta, se, df = got["cr2"]
        put("cr2", beta[place], se[place], df[place], full.ok and done)
        model, g = self.spatial[theme], near
        if c != EARLIER:
            model = self.slope[c]
            g = model.fit(got["z"], got["own"], (*near.sd, 0.2))
        out["sd"][i, : len(g.sd)] = g.sd
        put(
            "spatial_slope",
            g.beta[place],
            np.sqrt(g.cov[place, place]),
            min(between, model.satterthwaite(g, place)),
            g.ok and done,
        )
