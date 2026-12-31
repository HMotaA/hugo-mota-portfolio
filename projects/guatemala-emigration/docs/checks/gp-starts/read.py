"""Score the searched fits as finding3 does and write the summaries (RULE.md, sections 5 to 8).

Run from the project root after run.py full and run.py pairs: .venv/bin/python docs/checks/gp-starts/read.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402

import json

sys.path[:0] = [".", "docs/checks/finding3", "docs/checks/gp-starts"]
import common as c

OLD = c.HERE
c.HERE = Path("docs/checks/gp-starts")  # finding3's helpers now write their tables here
import fixed
import numpy as np
import pandas as pd
import refits
import run

SEARCHES = ("study", "best", "half_1", "half_2")
FIRST_READ = refits.read
FULL, PAIRS = 18, 153


def use(search: str) -> None:
    """Make finding3's code read the two Gaussian processes at the answers of one search."""

    def read(target: str, model: str, held: tuple[int, ...]) -> pd.Series | None:
        if model not in run.VERSIONS or target != "main":
            return FIRST_READ(target, model, held)
        path = run.WORK / "fits" / f"{model}_{'_'.join(f'{h:02d}' for h in held)}.csv"
        return pd.read_csv(path).set_index("muni_2002")[search]

    refits.read = read


def summaries() -> pd.DataFrame:
    """Return one row a fit: settings are left out, likelihoods and counts kept. Stop if a fit is missing or off."""
    got = [json.loads(p.read_text(encoding="utf-8")) for p in plain_errors.files(run.WORK / "fits", "*.json")]
    out = pd.DataFrame(
        [
            {
                "model": r["version"],
                "set": "all 18 departments" if len(r["held"]) == 1 else "without one department",
                "lead": r["lml"]["best"] - r["lml"]["study"],
                "half_gap": r["lml"]["best"] - min(r["lml"]["half_1"], r["lml"]["half_2"]),
                "starts": r["starts"],
                "reach": r["reach"],
                "off": max(r["unlike_sklearn"], r["unlike_saved"], r["unlike_model_e"]),
            }
            for r in got
        ]
    )
    if len(out) != 2 * (FULL + PAIRS) or out["off"].max() > run.EXACT:
        raise ValueError("a fit is missing or does not come back")
    print("worst difference from the fits on record:", out["off"].max())
    return out


def search_table(t: pd.DataFrame) -> None:
    """Write how many fits had stopped short, over all the fits of a kind."""
    rows = []
    for (m, kind), g in t.groupby(["model", "set"]):
        short = g[g["lead"] > run.CLOSE]
        rows.append(
            {
                "model": m,
                "set": kind,
                "fits": len(g),
                "stopped_short": len(short),
                "more_starts": int((g["starts"] > run.STARTS).sum()),
                "not_sure": int((g["reach"] < run.RARE).sum()),
                "a_half_missed_it": int((g["half_gap"] > run.CLOSE).sum()),
            }
        )
    c.write(rows, "search.csv", 1)


def deletions(x: pd.DataFrame, depts: list[int], search: str) -> pd.DataFrame:
    """Return the gain of both models in each world without one department, at the answers of one search."""
    use(search)
    w17, rows = c.weights(17), []
    for i, w in enumerate(refits.pair_table(x, depts, ["b", *run.VERSIONS]).values()):
        for m in run.VERSIONS:
            s, k = c.sums(w, m)
            rows.append({"model": m, "dept": i, **c.gain(s, k, w17), "smallest": c.smallest_gain(s, k)})
    out = pd.DataFrame(rows).assign(search=search)
    out["passes"] = (out["gain"] >= c.BAR) & (out["lo"] > 0)
    out["weak"] = out["passes"] & (out["jack_lo"] <= 0)
    return out


def full_table(published: pd.DataFrame, depts: list[int], search: str) -> pd.DataFrame:
    """Return the full comparison with the two Gaussian processes at the answers of one search."""
    use(search)
    x = published.copy()
    for m in run.VERSIONS:
        x[m] = x["muni_2002"].map(pd.concat([refits.read("main", m, (g,)) for g in depts]))
    return x


def as_published(t: pd.DataFrame, full: dict[str, dict[str, float]]) -> None:
    """Stop unless finding3's rows come back from its own answers, repeated here."""
    fixed.summary(t, full, "summary.csv")  # finding3's own form, removed once compared
    row = pd.read_csv(c.HERE / "summary.csv")
    (c.HERE / "summary.csv").unlink()
    old = pd.read_csv(OLD / "influence_whole.csv").set_index("model").loc[list(run.VERSIONS)]
    new = row.set_index("model").loc[list(run.VERSIONS), old.columns]
    pd.testing.assert_frame_equal(new, old, check_dtype=False, check_exact=False, atol=1e-9)
    print("finding3's rows come back")


def challengers(x: pd.DataFrame, depts: list[int], search: str) -> list[dict]:
    """Score finding3's M and S again (what they hold of the Gaussian processes comes from one search)."""
    use(search)
    x = x.copy()
    x["H"] = x["muni_2002"].map(pd.concat([refits.read("main", "H", (g,)) for g in depts]))
    x["M"] = refits.expit(0.5 * refits.logit(x["b"]) + 0.5 * refits.logit(x[c.RICH]).mean(axis=1))
    x["S"], _ = refits.super_learner(x, refits.pair_table(x, depts, refits.LIBRARY))
    out = []
    for m in ("M", "S"):
        g = c.gain(*c.sums(x, m), c.weights(18))
        out.append({"search": search, "model": m, **g, "passes": c.beats(g)})
    return out


def main() -> None:
    """Check that the published numbers come back, then write the tables."""
    search_table(summaries())
    published = c.wide(pd.read_csv(fixed.PUBLISHED + "predicciones.csv"))
    depts, w18 = sorted(int(d) for d in published["departamento"].unique()), c.weights(18)
    fixed.comes_back(published, w18)  # stops if an error, gain or interval of the page does not come back
    (c.HERE / "published.csv").unlink()  # the same table is in docs/checks/finding3
    every, rows, extra = [], [], []
    for search in SEARCHES:
        x, t = full_table(published, depts, search), deletions(published, depts, search)
        full = {m: c.gain(*c.sums(x, m), w18) for m in run.VERSIONS}
        if search == "study":
            as_published(t, full)
        rows += [
            {"search": search, "model": m, "gain_all": full[m]["gain"], "beats_all": c.beats(full[m])}
            | {f"{k}_in": int(g[k].sum()) for k in ("passes", "weak")}
            for m, g in t.groupby("model")
        ]
        every.append(t)
        if search in ("study", "best"):
            extra += challengers(x, depts, search)
    c.write(rows, "verdicts.csv", 1)
    c.write(pd.DataFrame(extra).drop(columns="p"), "challengers.csv", 1)
    t = pd.concat(every)
    t.to_csv(run.WORK / "deletions.csv", index=False)
    same = {s: np.array_equal(*(t.loc[t["search"] == k, "passes"] for k in ("best", s))) for s in SEARCHES}
    print("the same deletions pass as at the best fits:", same)


if __name__ == "__main__":
    main()
