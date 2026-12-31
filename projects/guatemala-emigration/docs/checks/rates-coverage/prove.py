"""Compare the shortcut with refits linearised again in every resample, and with the published intervals.

Usage, from the project root: .venv/bin/python docs/checks/rates-coverage/prove.py <cells.npz> [processes]
Writes proof.csv: the real data and 6 made-up datasets of the arm `closest` (800000 to 800005, not used elsewhere).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402 - engine sets the thread limits before numpy is imported

from concurrent.futures import ProcessPoolExecutor

sys.path[:0] = [str(Path(__file__).parent)]
from engine import FAULTY_SD, HERE, NT, Array, Design, Work, draws, refit  # noqa: I001 - thread limits first
from fitter import Fit

import numpy as np
import pandas as pd

from cover import ARMS
from simulate import Simulator


def again(design: Design, ev: Array, work: Work, counts: Array, held: tuple[float | None, float | None]) -> Array:
    """Refit one resample until no coefficient moves by 0.001, linearising again each round (full PQL)."""
    c, none, old = design.cells, np.zeros(design.nd), None
    for _ in range(12):
        sd, beta = refit(work, counts[None], *held)
        sds = np.array([sd[0], held[0], 0.0]) if held[1] is None else np.array([held[1], sd[0], 0.0])
        if old is not None and np.abs(beta[0] - old).max() < 1e-3:  # noqa: PLR2004 - far below an interval's width
            return beta[0]
        old = beta[0]
        extra, _ = work.effects(Fit(sds, old, none, 0.0))
        work = c.work(ev, old[1 : 1 + NT], old[0] + c.x @ old[1 + NT :] + extra, none)
    raise RuntimeError("a refit did not settle in 12 rounds")


def job(args: tuple[str, int]) -> pd.DataFrame:
    """Compare both ways on one dataset; -1 is the real data."""
    path, number = args
    d = Design(Path(path))
    sim = Simulator(d, ARMS["closest"])
    ev = d.cells.ev if number < 0 else sim.dataset(number)[0]
    work, full, faulty = d.fit(ev, (sim.beta[1 : 1 + NT], sim.beta[0] + d.cells.x @ sim.beta[1 + NT :]))
    counts, rows = draws(d.nd), []
    for name, beta, held in (
        ("spread searched", full.beta, (float(full.sds[1]), None)),
        ("spread lost", faulty.beta, (None, FAULTY_SD)),
    ):
        quick = d.publish(ev, work, beta, held, counts)
        a, b = (np.full(len(counts), v) for v in quick.ab)
        slow = d.rates(np.array([again(d, ev, work, k, held) for k in counts]), a, b)
        pairs = {"full refits": np.percentile(slow, [2.5, 97.5], axis=1)}
        point = {"full refits": quick.point}
        if number < 0:
            t = pd.concat([pd.read_csv(d.tables / f"cruce_{n}.csv").query("mostrado") for n in range(1, 9)])
            pairs["published (R)"], point["published (R)"] = (
                t[["ic_inf", "ic_sup"]].to_numpy().T,
                t["p_modelo"].to_numpy(),
            )
            if name == "spread searched":
                t = pd.read_csv(HERE.parent / "part4-variance/intervalos_sexo_edad.csv")
                pairs["corrected (R), crossing 1"] = t[["ic_inf", "ic_sup"]].to_numpy().T
                point["corrected (R), crossing 1"] = t["p_modelo"].to_numpy()
        lo, hi = np.percentile(quick.refits, [2.5, 97.5], axis=1)
        for other, (low, high) in pairs.items():
            n = len(low)
            row: dict[str, object] = {
                "dataset": "real" if number < 0 else number,
                "shortcut": name,
                "against": other,
                "groups": n,
            }
            for what, v in (("point", quick.point[:n] / point[other]), ("lower end", lo[:n] / low),
                            ("upper end", hi[:n] / high),
                            ("log width", np.log(hi[:n] / lo[:n]) / np.log(high / low))):  # fmt: skip
                row |= {
                    f"{what}, ratio, {k}": round(float(f(v)), 3)
                    for k, f in (("lowest", np.min), ("median", np.median), ("highest", np.max))
                }
            rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 7) as pool:  # noqa: PLR2004
        done = pool.map(job, [(sys.argv[1], n) for n in (-1, *range(800_000, 800_006))])
        pd.concat(done).to_csv(HERE / "proof.csv", index=False)
