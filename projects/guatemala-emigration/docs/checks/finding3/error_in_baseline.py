"""Error in the 1992-2002 rate: add more of it, then extrapolate back to none (RULE.md, test 6: SIMEX).

H keeps the three SDs that each fold estimated without added error; only its coefficients are refitted (a shortcut,
said in the README). Run from the project root after hier.py: .venv/bin/python docs/checks/finding3/error_in_baseline.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

sys.path.insert(0, "docs/checks/finding3")
import common as c
import hier
import numpy as np
import pandas as pd

import fits
from src import predict_base as pb

ADDED, DRAWS = [0.1, 0.2, 0.3, 0.5], 200


def main() -> None:
    """Simulate the added error, print the averages, and extrapolate."""
    depts = sorted(int(d) for d in fits.tables()[0]["departamento"].unique())
    frames = {g: fits.frames("main", (g,)) for g in depts}
    sds = pd.read_csv(c.WORK / "h_sds.csv").query("model == 'H'").set_index("dept")[hier.PARTS]
    rng = np.random.default_rng([c.MASTER, 13])

    def errors(factor: dict[int, float]) -> np.ndarray:
        out = []
        for g, (tr, te) in frames.items():
            tr = tr.assign(**{pb.EARLIER: tr[pb.EARLIER] * tr["departamento"].map(factor)})
            te = te.assign(**{pb.EARLIER: te[pb.EARLIER] * factor[g]})
            obs = te["y"] / te["n"]
            h = hier.predict(hier.design(tr, te, True), sds.loc[g].to_numpy())
            out.append(
                np.column_stack(
                    [
                        100 * np.abs(p - obs)
                        for p in (pb.model_a(tr, te)["pred"].to_numpy(), pb.model_b(tr, te)["pred"].to_numpy(), h)
                    ]
                )
            )
        return np.concatenate(out).mean(axis=0)

    rows = [{"added_sd": 0.0, "a": (e := errors(dict.fromkeys(depts, 1.0)))[0], "b": e[1], "H": e[2]}]
    for sd in ADDED:
        e = np.array(
            [errors(dict(zip(depts, np.exp(rng.normal(0, sd, len(depts))), strict=True))) for _ in range(DRAWS)]
        )
        rows.append(
            {
                "added_sd": sd,
                "a": e[:, 0].mean(),
                "b": e[:, 1].mean(),
                "H": e[:, 2].mean(),
                "b_over_a_low": np.quantile(e[:, 0] - e[:, 1], 0.025),
                "b_over_a_high": np.quantile(e[:, 0] - e[:, 1], 0.975),
                "H_over_b_low": np.quantile(e[:, 1] - e[:, 2], 0.025),
                "H_over_b_high": np.quantile(e[:, 1] - e[:, 2], 0.975),
            }
        )
        print(sd, flush=True)
    t = pd.DataFrame(rows)
    t["b_over_a"], t["H_over_b"] = t["a"] - t["b"], t["b"] - t["H"]
    c.write(t, "error_added.csv", 1)
    out = []
    for now in (0.1, 0.2, 0.3):
        fit = {k: np.polyfit(t["added_sd"] ** 2, t[k], 2) for k in ("b", "b_over_a", "H_over_b")}
        out.append({"error_now": now, **{k: float(np.polyval(f, -(now**2))) for k, f in fit.items()}})
    c.write(out, "error_removed.csv", 1)


if __name__ == "__main__":
    main()
