"""Made-up departures on the real Part 4 cells, with a known answer for every published rate.

An arm says how departments and municipalities differ: their levels, their own slopes for the traits and conditions,
whether levels go with size, and whether the traits interact in ways the model leaves out.
"""

# ruff: noqa: E402 - engine sets the thread limits before numpy is imported

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from engine import HERE, NT, Array, Design  # noqa: I001 - thread limits first
from numba import njit

TRUTH = Path("docs/checks/part4-replication/coefficients.csv")
SEED = (20261228, 4)
EXTRA = 1_000_000  # datasets from this number on are drawn only for the truth over departments like these


@dataclass(frozen=True)
class Arm:
    """What one arm changes."""

    code: int
    dep: float = 0.59
    muni: float = 0.82
    slopes: tuple[tuple[str, float], ...] = ()  # SD of departments' own slopes, by column name
    traits: str = ""  # key of slopes.json: SDs of the departments' own slopes for the 29 trait columns
    size_dep: float = 0.0  # correlation of a department's level with its log person-years
    size_muni: float = 0.0  # the same for municipalities, inside their department
    heavy: bool = False  # levels and slopes from a t with 3 degrees of freedom, same SD
    misfit: bool = False  # the true rates by sex, age and home area depart from the model as the real ones do
    same_size: bool = False  # every department gets the same number of person-years
    note: str = field(default="", compare=False)


@njit(cache=True)
def chances(codes, muni, dep, trait, place, combo, extra):  # type: ignore[no-untyped-def]  # noqa: ANN001, ANN201, PLR0913
    """Return each cell's yearly probability of leaving; `trait` has one row per department."""
    out = np.empty(len(muni))
    for i in range(len(muni)):
        m = muni[i]
        d = dep[m]
        eta = place[m] + extra[combo[i]]
        for c in codes[i]:
            if c >= 0:
                eta += trait[d, c]
        out[i] = 1 / (1 + np.exp(-eta))
    return out


def standard(v: Array) -> Array:
    """Return v with mean 0 and SD 1."""
    out: Array = (v - v.mean()) / v.std()
    return out


@dataclass
class World:
    """What was drawn: the linear predictor's parts, and each cell's true probability."""

    beta: Array
    trait: Array
    place: Array
    p: Array


class Simulator:
    """Draws datasets of one arm on a design."""

    def __init__(self, design: Design, arm: Arm) -> None:
        """Fix the truth, the size scores and, for `same_size`, the person-years."""
        self.design, self.arm = design, arm
        c = design.cells
        if arm.same_size:
            now = np.bincount(c.dep[c.muni], weights=c.py)
            c.py = np.round(c.py * (now.sum() / design.nd / now)[c.dep[c.muni]])
            design.index()
        self.beta = pd.read_csv(TRUTH, index_col=0).loc[design.names, "estimate"].to_numpy(float)
        by_muni = np.log(np.bincount(c.muni, weights=c.py))
        self.z_dep = standard(np.log(np.bincount(c.dep[c.muni], weights=c.py)))
        inside = by_muni - (np.bincount(c.dep, weights=by_muni) / np.bincount(c.dep))[c.dep]
        self.z_muni = inside / inside.std()
        self.sd = np.zeros(NT)
        if arm.traits:
            sds = json.loads((HERE / "slopes.json").read_text(encoding="utf-8"))[arm.traits]
            self.sd = np.array([sds[n] for n in design.names[1 : 1 + NT]])
        self.sd_x = np.zeros(len(design.names) - 1 - NT)
        for name, sd in arm.slopes:
            at = design.names.index(name) - 1
            if at < NT:
                self.sd[at] = sd
            else:
                self.sd_x[at - NT] = sd
        self.extra = misfit(design) if arm.misfit else np.zeros(len(design.combos))

    def rng(self, number: int) -> np.random.Generator:
        """Return the random numbers of one dataset."""
        return np.random.default_rng(np.random.SeedSequence([*SEED, self.arm.code, number]))

    def world(self, rng: np.random.Generator) -> World:
        """Draw how places differ, and each cell's probability."""
        a, c, nd = self.arm, self.design.cells, self.design.nd

        def draw(*shape: int) -> Array:
            return rng.standard_t(3, shape) / np.sqrt(3) if a.heavy else rng.standard_normal(shape)

        level = a.dep * (a.size_dep * self.z_dep + np.sqrt(1 - a.size_dep**2) * draw(nd))
        town = a.muni * (a.size_muni * self.z_muni + np.sqrt(1 - a.size_muni**2) * draw(len(c.dep)))
        trait = self.beta[1 : 1 + NT] + self.sd * draw(nd, NT)
        own = self.beta[1 + NT :] + self.sd_x * draw(nd, len(self.sd_x))
        place = self.beta[0] + (c.x * own[c.dep]).sum(axis=1) + level[c.dep] + town
        return World(
            self.beta, trait, place, chances(c.codes, c.muni, c.dep, trait, place, self.design.combo, self.extra)
        )

    def dataset(self, number: int) -> tuple[Array, World]:
        """Return one dataset's departures by cell and the world they came from."""
        rng = self.rng(number)
        w = self.world(rng)
        return rng.binomial(self.design.cells.py.astype(np.int64), w.p).astype(float), w

    def here(self, w: World) -> Array:
        """Truth 1: each group's rate in these 18 departments, as drawn."""
        return self.design.collect(self.design.cells.py * w.p) / self.design.py_g

    def typical(self) -> Array:
        """Truth 3: each group's rate in a typical department and municipality (every place effect at 0)."""
        c = self.design.cells
        trait = np.tile(self.beta[1 : 1 + NT], (self.design.nd, 1))
        p = chances(
            c.codes, c.muni, c.dep, trait, self.beta[0] + c.x @ self.beta[1 + NT :], self.design.combo, self.extra
        )
        return self.design.collect(c.py * p) / self.design.py_g


def misfit(design: Design) -> Array:
    """Return, for each trait combination, how far the observed rates depart from the model's on the log scale.

    From the published tables: observed over model by sex and 5-year age, times rural over urban inside sex and age.
    Centred on 0 over person-years, so the overall level stays.
    """
    level = design.levels(design.combos)
    out = np.zeros(len(level))
    one = pd.read_csv(design.tables / "cruce_1.csv")
    for r in one[one["mostrado"]].itertuples():
        at = (level["sex"] == str(r.sex)) & (level["age_b"] == str(r.age_b))
        out[at.to_numpy()] += np.log(r.tasa_observada / r.p_modelo)
    two = pd.read_csv(design.tables / "cruce_2.csv")
    two["gap"] = np.log(two["tasa_observada"] / two["p_modelo"])
    known = set(level["area"])
    from src.part4_tables import AGE_GROUP

    group = level["age_b"].astype(int).map(AGE_GROUP)
    for (sex, age), t in two[two["mostrado"]].groupby(["sex", "age_g"]):
        middle = np.average(t["gap"], weights=t["persona_anios"])
        for r in t.itertuples():
            name = str(r.area) if str(r.area) in known else "reference"
            at = (level["sex"] == str(sex)) & (group == age) & (level["area"] == name)
            out[at.to_numpy()] += r.gap - middle
    weight = np.asarray(design.m.sum(axis=1)).ravel()
    centred: Array = out - np.average(out, weights=weight)
    return centred
