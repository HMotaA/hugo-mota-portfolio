"""Try three intervals for Part 4's rates on made-up data with known answers (RULE.md).

Usage, from the project root: .venv/bin/python docs/checks/rates-intervals/trial.py <step> <cells.npz> <scratch> [...]
  truth <cells> <scratch> <earlier>                          the average rate in such places, and its check, truth.csv
  arm <cells> <scratch> <setting> <first> <datasets> <with bootstrap> <processes>   simulate and fit, resumable
  prove <cells> <scratch> <processes>                        the bootstrap's shortcut against every rate made in full
  real <cells> <scratch>                                     the real groups, only after the simulation
`<earlier>`: the scratch folder of `../rates-coverage/cover.py`. `read_trial.py` counts the coverage.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# ruff: noqa: E402 - student sets the thread limits before numpy is imported
import warnings
from concurrent.futures import ProcessPoolExecutor

import plain_errors  # noqa: F401 - a missing file or argument is told in one line

sys.path[:0] = [str(Path(__file__).parent)]
from student import NT, Array, Design, Student  # noqa: I001 - thread limits first
from engine import draws, refit
from fitter import Fit, Work

import cover
import numpy as np
import pandas as pd
import read as rd
import tails
from simulate import Arm, Simulator, World, chances

HERE = Path(__file__).parent
CHUNK, LOST_MOST = 20, 10
SETTINGS = (*cover.DECIDE, "rare")
ARMS = {**{n: cover.ARMS[n] for n in cover.DECIDE}, "rare": Arm(10)}
PROOF = (("closest", 250_000), ("closest", 250_001), ("heavy", 250_000), ("heavy", 250_001),
         ("low", 250_000), ("high", 250_000))  # fmt: skip


class Rare(Simulator):
    """The seventh setting: some departments and municipalities get an extra jump."""

    def world(self, rng: np.random.Generator) -> World:
        """Draw a world of `equal`, then the jumps."""
        w, c = super().world(rng), self.design.cells
        jump = tails.JUMP * (rng.random(self.design.nd) < tails.RARE)[c.dep]
        place = w.place + jump + tails.JUMP * (rng.random(len(c.dep)) < tails.RARE)
        p = chances(c.codes, c.muni, c.dep, w.trait, place, self.design.combo, self.extra)
        return World(w.beta, w.trait, place, p)


def simulator(cells: str, name: str) -> Simulator:
    """Return this process's simulator of a setting (one at a time)."""
    global _KEPT  # noqa: PLW0603 - one copy of the design per process
    if "_KEPT" not in globals() or _KEPT[0] != name:
        kind = Rare if name == "rare" else Simulator
        design = _KEPT[1].design if "_KEPT" in globals() else Design(Path(cells))
        _KEPT = (name, kind(design, ARMS[name]))
    out: Simulator = _KEPT[1]
    return out


def linear(design: Design, beta: Array) -> tuple[Array, Array]:
    """Return the linear predictor of each trait combination (without place) and of each municipality."""
    trait = np.zeros(len(design.combos))
    for j in range(design.combos.shape[1]):
        c = design.combos[:, j]
        trait[c >= 0] += beta[1 : 1 + NT][c[c >= 0]]
    return trait, beta[0] + design.cells.x @ beta[1 + NT :]


def over_places(design: Design, chance: Array) -> Array:
    """Average a chance, given for every stored cell of `design.m`, over each group. Crossing 8 stays empty."""
    m = design.m.tocoo()
    out: Array = design.g @ np.bincount(m.row, weights=m.data * chance, minlength=m.shape[0]) / design.py_g
    return np.where(design.rows["crossing"] == 8, np.nan, out)  # noqa: PLR2004 - single departments


def effect(arm: Arm, sd: float, name: str) -> Array:
    """Return the distribution of one place effect of a setting."""
    law = tails.shape(sd, 3.0 if arm.heavy else np.inf)
    return tails.rare(law) if name == "rare" else law


def truth(sim: Simulator, name: str) -> Array:
    """Return each group's average rate over new places of a setting, by numerical integration."""
    d, a, m = sim.design, sim.arm, sim.design.m.tocoo()
    trait, place = linear(d, sim.beta)
    eta = (trait + sim.extra)[m.row] + place[m.col]
    if not (sim.sd.any() or sim.sd_x.any()):
        return over_places(d, tails.look_up(tails.average(tails.together(effect(a, a.dep, name),
                                                                         effect(a, a.muni, name))), eta))  # fmt: skip
    of_trait = np.zeros(len(d.combos))
    for j in range(d.combos.shape[1]):
        c = d.combos[:, j]
        of_trait[c >= 0] += sim.sd[c[c >= 0]] ** 2
    of_place = a.dep**2 + a.muni**2 + (d.cells.x * sim.sd_x) ** 2 @ np.ones(d.cells.x.shape[1])
    v = of_trait[m.row] + of_place[m.col]
    grid = np.linspace(v.min(), v.max(), 41)
    tables = np.log([tails.average(tails.shape(float(np.sqrt(x)))) for x in grid])
    at = (v - grid[0]) / (grid[1] - grid[0])
    k = np.minimum(at.astype(int), len(grid) - 2)
    x = (eta - tails.ETA[0]) / tails.STEP
    i = np.clip(x.astype(int), 0, len(tails.ETA) - 2)
    p, q = at - k, x - i
    log = (1 - p) * ((1 - q) * tables[k, i] + q * tables[k, i + 1])
    log += p * ((1 - q) * tables[k + 1, i] + q * tables[k + 1, i + 1])
    return over_places(d, np.exp(log))


def lifts(design: Design, fit: Fit, nus: tuple[float, ...]) -> list[Array]:
    """Return A(nu) of RULE.md on the log scale: what a tail adds to each group's average rate, at the fit's SDs."""
    m = design.m.tocoo()
    trait, place = linear(design, fit.beta)
    eta = trait[m.row] + place[m.col]

    def rate(nu: float) -> Array:
        law = tails.together(*(tails.shape(float(s), nu) for s in fit.sds[:2]))
        return over_places(design, tails.look_up(tails.average(law), eta))

    base = rate(np.inf)
    return [np.maximum(np.log(rate(nu) / base), 0) if np.isfinite(nu) else np.zeros(len(base)) for nu in nus]


def towns(work: Work, fit: Fit) -> Array:
    """Return the predicted municipality effects alone, without their department's."""
    both = work.effects(fit)[0]
    ratio = (fit.sds[1] / fit.sds[0]) ** 2
    dev = np.bincount(work.dep, weights=both) / (np.bincount(work.dep) + ratio)
    out: Array = both - dev[work.dep]
    return out


def quick(d: Design, ev: Array, start: tuple[Array, Array]) -> tuple[dict[str, Array], Work, float]:
    """Return what every interval but the bootstrap's needs from one dataset."""
    work, full, _ = d.fit(ev, start)
    sd = float(full.sds[1])
    left = refit(work, 1 - np.eye(d.nd), sd, None)[1]
    a, b = d.maps(ev, left)
    r = d.rates(np.vstack([full.beta, left]), a, b)
    nu = tails.learned(towns(work, full))
    three, own = lifts(d, full, (3.0, nu))
    got = {"point": r[:, 0], "jack": rd.jackknife(r[:, 0], r[:, 1:]), "lift3": three, "lift": own, "nu": np.array(nu),
           "sds": full.sds[:2], "women": np.array([full.beta[1], full.se[1]])}  # fmt: skip
    return got, work, sd


def boot(  # noqa: PLR0913 - one dataset has four parts
    s: Student, ev: Array, work: Work, sd: float, point: Array, exact: bool = False
) -> dict[str, Array]:
    """Return the studentised bootstrap's pivots, and the ends and spread of map-refit's two intervals."""
    main = s.design.rows["crossing"].to_numpy() != 8  # noqa: PLR2004 - single departments
    logs, error = s.pivots(ev, work, sd, main, exact)
    lost = int(np.isnan(logs[0]).sum())
    q = np.full((2, len(point)), np.nan)
    q[:, main] = np.nanpercentile((logs[main] - np.log(point[main])[:, None]) / error, [2.5, 97.5], axis=1)
    lo, hi = np.exp(np.nanpercentile(logs, [2.5, 97.5], axis=1))
    out = {"q_low": q[0], "q_high": q[1], "lo": lo, "hi": hi, "sd": np.nanstd(logs, axis=1, ddof=1)}
    if lost > LOST_MOST:
        out = {k: np.full_like(v, np.nan) for k, v in out.items()}
    return out | {"lost": np.array(lost)}


def begin(sim: Simulator) -> tuple[Array, Array]:
    """Return where every fit starts, as in the earlier checks."""
    return sim.beta[1 : 1 + NT], sim.beta[0] + sim.design.cells.x @ sim.beta[1 + NT :]


def chunk(job: tuple[str, str, str, int, bool]) -> None:
    """Fit one chunk of datasets."""
    cells, folder, name, first, heavy_work = job
    path = Path(folder) / name / f"{'boot' if heavy_work else 'data'}_{first:06d}.npz"
    if path.exists():
        return
    sim, rows = simulator(cells, name), []
    d = sim.design
    student = Student(d, draws(d.nd)) if heavy_work else None
    for number in range(first, first + CHUNK):
        ev, world = sim.dataset(number)
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            got: dict[str, Array] | None
            try:
                got, work, sd = quick(d, ev, begin(sim))
                got |= boot(student, ev, work, sd, got["point"]) if student else {}
                got |= {"here": sim.here(world)}
            except (RuntimeError, np.linalg.LinAlgError) as error:
                sys.stdout.write(f"{name} {number}: FAILED: {error}\n")
                got = None
        for w in seen:
            sys.stdout.write(f"{name} {number}: {w.category.__name__}: {w.message}\n")
        rows.append(None if got is None else got | {"warnings": np.array(len(seen))})
    sys.stdout.flush()
    cover.save(path, rows)


def truths(cells: str, folder: Path, earlier: Path) -> None:
    """Save the average rate over new places, check it against the 4,000 draws, and compute bound 2 of RULE.md."""
    rows, out = [], {}
    for name in SETTINGS:
        sim = simulator(cells, name)
        main = (sim.design.rows["crossing"] != 8).to_numpy()  # noqa: PLR2004 - single departments
        out[name] = truth(sim, name)
        if name == "rare":
            far = np.array([sim.here(sim.world(sim.rng(cover.EXTRA + i))) for i in range(2000)])
        else:
            far = cover.load(earlier, name, "truth")["here"]
        out[f"{name}_drawn"] = far.mean(axis=0)
        error = far.std(axis=0, ddof=1) / np.sqrt(len(far))
        gap = (out[f"{name}_drawn"] - out[name])[main]
        rows.append({
            "setting": name, "draws": len(far),
            "groups_over_two_errors_percent": 100 * (np.abs(gap) > 2 * error[main]).mean(),
            "drawn_over_exact_median": np.median((out[f"{name}_drawn"] / out[name])[main]),
            "drawn_over_exact_lowest": (out[f"{name}_drawn"] / out[name])[main].min(),
            "drawn_over_exact_highest": (out[f"{name}_drawn"] / out[name])[main].max(),
        })  # fmt: skip
    pd.DataFrame(rows).round(3).to_csv(HERE / "truth.csv", index=False)
    folder.mkdir(parents=True, exist_ok=True)
    np.savez(folder / "truth.npz", **out)
    unseen(simulator(cells, "heavy")).to_csv(HERE / "bound_unseen.csv", index=False)


def unseen(sim: Simulator) -> pd.DataFrame:
    """Return bound 2: how far apart `heavy` and its copy without places beyond a cut are, when none is drawn."""
    d, a, m = sim.design, sim.arm, sim.design.m.tocoo()
    trait, place = linear(d, sim.beta)
    eta = trait[m.row] + place[m.col]
    dep, town = effect(a, a.dep, "heavy"), effect(a, a.muni, "heavy")
    full = over_places(d, tails.look_up(tails.average(tails.together(dep, town)), eta))
    rows = []
    for want in (0.5, 0.8):
        low, high = 0.5, 59.0
        for _ in range(60):  # the cut on both effects that leaves every drawn place in with this chance
            c = (low + high) / 2
            inside = tails.cut(dep, c)[1] ** d.nd * tails.cut(town, c)[1] ** d.nm
            low, high = (c, high) if inside < want else (low, c)
        both = tails.together(tails.cut(dep, c)[0], tails.cut(town, c)[0])
        gap = np.log(full / over_places(d, tails.look_up(tails.average(both), eta)))
        rows.append({
            "chance_that_no_place_passes": round(inside, 3), "cut_log_odds": round(c, 2),
            "share_of_those_datasets_percent": round(100 * (1 - 0.10 / inside), 1),
            "least_upper_over_lower_median_group": round(float(np.exp(np.nanmedian(gap))), 3),
            "least_upper_over_lower_most": round(float(np.exp(np.nanmax(gap))), 3),
        })  # fmt: skip
    return pd.DataFrame(rows)


def proof(job: tuple[str, str, int]) -> dict[str, float | str]:
    """Compare the bootstrap interval made with `Curve` and with every rate computed in full."""
    cells, name, number = job
    sim = simulator(cells, name)
    d, ev = sim.design, sim.dataset(number)[0]
    got, work, sd = quick(d, ev, begin(sim))
    s, wide = Student(d, draws(d.nd)), []
    for exact in (False, True):
        b = boot(s, ev, work, sd, got["point"], exact)
        wide.append(b["q_high"] - b["q_low"])
    ratio = (wide[0] / wide[1])[d.rows["crossing"] != 8]  # noqa: PLR2004 - single departments
    return {
        "setting": name, "dataset": number, "width_ratio_lowest": ratio.min(),
        "width_ratio_median": np.median(ratio), "width_ratio_highest": ratio.max(),
    }  # fmt: skip


def real(cells: str, folder: Path) -> None:
    """Fit the real cells once and keep what the intervals need."""
    d = Design(Path(cells))
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        got, work, sd = quick(d, d.cells.ev, begin(Simulator(d, Arm(0))))
        got |= boot(Student(d, draws(d.nd)), d.cells.ev, work, sd, got["point"])
    sys.stdout.write(f"real: {int(got['lost'])} resamples lost, {len(seen)} warnings\n")
    np.savez(folder / "real.npz", **got)


if __name__ == "__main__":
    step, where, scratch = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    if step == "truth":
        truths(where, scratch, Path(sys.argv[4]))
    elif step == "arm":
        setting, start, count, slow, processes = sys.argv[4], *map(int, sys.argv[5:9])
        jobs = [(where, str(scratch), setting, start + i, bool(slow)) for i in range(0, count, CHUNK)]
        with ProcessPoolExecutor(processes) as pool:
            list(pool.map(chunk, jobs))
    elif step == "prove":
        with ProcessPoolExecutor(int(sys.argv[4])) as pool:
            rows = list(pool.map(proof, [(where, *p) for p in PROOF]))
        pd.DataFrame(rows).round(3).to_csv(HERE / "proof.csv", index=False)
    else:
        real(where, scratch)
