"""Everything that needs no refit: published numbers, influence on the score, measures, households (tests 1, 2, 4).

Run from the project root: .venv/bin/python docs/checks/finding3/fixed.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

sys.path.insert(0, "docs/checks/finding3")
import common as c
import numpy as np
import pandas as pd
from scipy.special import xlogy

PUBLISHED = "reports/prediccion/"


def comes_back(x: pd.DataFrame, w18: np.ndarray) -> None:
    """Stop unless the published errors, gains, intervals and detectable gains come back from this folder's code."""
    score = pd.read_csv(PUBLISHED + "puntajes.csv").set_index("modelo")
    table = pd.read_csv(PUBLISHED + "comparacion.csv").set_index("modelo")
    mde = pd.read_json(PUBLISHED + "mde.json")["modelos"]
    rows = []
    for m in ["b", *c.OTHERS]:
        err = 100 * (x[m] - x["obs"]).abs()
        row = {
            "model": m,
            "error": err.mean(),
            "error_published": score.loc[m, "mae_municipio"],
            "error_households": np.average(err, weights=x["n"]),
            "households_published": score.loc[m, "mae_hogar"],
        }
        if m != "b":
            s, w = c.sums(x, m)
            other = [c.smallest_gain(s, w, 100 + i) for i in range(20)]  # how far the simulation itself moves it
            row |= c.gain(s, w, w18) | {
                "smallest": c.smallest_gain(s, w),
                "streams_min": min(other),
                "streams_max": max(other),
            }
            row |= {
                f"{k}_published": table.loc[m, v]
                for k, v in (("gain", "mejora_vs_b"), ("lo", "ic_inf"), ("hi", "ic_sup"))
            }
            row["smallest_published"] = mde[m]["mde"]
        rows.append(row)
    out = pd.DataFrame(rows)
    for mine, shown, limit in (
        ("error", "error_published", 0.0051),
        ("gain", "gain_published", 0.0051),
        ("lo", "lo_published", 0.0051),
        ("hi", "hi_published", 0.0051),
        ("error_households", "households_published", 0.0051),
        ("smallest", "smallest_published", 0.0011),
    ):
        if ((out[mine] - out[shown]).abs() > limit).any():
            raise ValueError(f"the published {mine} does not come back")
    out[["streams_min", "streams_max"]] = out[["streams_min", "streams_max"]].round(1)
    c.write(out.drop(columns=["jack_lo", "jack_hi", "p"]), "published.csv", 2)


def scoring(x: pd.DataFrame, w17: np.ndarray, w18: np.ndarray) -> None:
    """Leave each department out of the score, the published predictions kept."""
    rows = []
    for m in c.OTHERS:
        s, w = c.sums(x, m)
        for i in range(len(s)):
            s1, w1 = np.delete(s, i), np.delete(w, i)
            rows.append(
                {"model": m, "way": "scoring", "dept": i, **c.gain(s1, w1, w17), "smallest": c.smallest_gain(s1, w1)}
            )
    pd.DataFrame(rows).to_csv(c.WORK / "scoring.csv", index=False)
    passes = sum(c.beats(r) for r in rows)
    print("score-only deletions that make a published model pass:", passes)


def summary(rows: pd.DataFrame, full: dict[str, dict[str, float]], name: str) -> None:
    """Write, per model, the range over the deletions, and the verdicts that change."""
    out = []
    for m, g in rows.groupby("model", sort=False):
        now = [c.detectable(r) for r in g.to_dict("records")]
        jack = (g["jack_lo"] > 0).astype(int) - (g["jack_hi"] < 0).astype(int)
        top, low = g.loc[g["gain"].idxmax()], g.loc[g["gain"].idxmin()]
        out.append(
            {
                "model": m,
                "gain_all": full[m]["gain"],
                "beats_all": c.beats(full[m]),
                "detectable_all": c.detectable(full[m]),
                "lowest": low["gain"],
                "lowest_lo": low["lo"],
                "lowest_hi": low["hi"],
                "highest": top["gain"],
                "highest_lo": top["lo"],
                "highest_hi": top["hi"],
                "beats_in": sum(c.beats(r) for r in g.to_dict("records")),
                "above_0_in": now.count(1),
                "below_0_in": now.count(-1),
                "above_0_jack": int((jack == 1).sum()),
                "below_0_jack": int((jack == -1).sum()),
                **(
                    {"smallest_from": g["smallest"].min(), "smallest_to": g["smallest"].max()}
                    if "smallest" in g
                    else {}
                ),
            }
        )
    out = pd.DataFrame(out)
    boosting = out["model"] == "d"  # the pages quote its highest gain with two decimals
    quoted = out.loc[boosting, "highest"].round(2)
    out = out.round(1)
    out.loc[boosting, "highest"] = quoted
    c.write(out, name, 2)


def verdict(s: np.ndarray, w: np.ndarray, boot: np.ndarray) -> tuple[bool, bool]:
    """Tell whether department sums pass the published rule, and whether the interval excludes 0."""
    g = s.sum() / w.sum()
    lo, hi = np.quantile(boot @ s / (boot @ w), [0.025, 0.975])
    return bool(g >= c.BAR and lo > 0), bool(lo > 0 or hi < 0)


def flips(s: np.ndarray, w: np.ndarray, w17: np.ndarray, w18: np.ndarray) -> float:
    """Tell whether one deletion makes a set of departments pass the rule; not a number if it passes whole."""
    if verdict(s, w, w18)[0]:
        return float("nan")
    return float(any(verdict(np.delete(s, i), np.delete(w, i), w17)[0] for i in range(len(s))))


def yardstick(x: pd.DataFrame, w17: np.ndarray, w18: np.ndarray) -> None:
    """How often one deletion of 18 creates "beats" by chance, for two true gains, and whether a plant is caught."""
    rng, rows = np.random.default_rng([c.MASTER, 11]), []
    picks = rng.integers(0, 18, (c.N_SIM, 18))
    for truth in ("the observed gain", "no gain"):
        hits = {}
        for m in c.RICH:
            s, w = c.sums(x, m)
            s = s if truth == "the observed gain" else s - w * s.sum() / w.sum()
            hits[m] = np.array([flips(s[i], w[i], w17, w18) for i in picks])
        hits["any of the four"] = np.where(
            np.isnan(all4 := np.array(list(hits.values()))).any(axis=0), np.nan, all4.max(axis=0)
        )
        rows += [
            {"true_gain": truth, "case": m, "sets": c.N_SIM, "one_deletion_creates_beats": np.nanmean(h)}
            for m, h in hits.items()
        ]
    n = c.sums(x, "a")[1]
    noise, big = rng.normal(0, 0.3, 18), int(np.argmax(n))
    alone = (1 + noise) * n
    alone[big] = -(alone.sum() - alone[big]) + 0.3 * n.sum()  # one department hides the gain
    for name, s in (("one department hides 1 point", alone), ("the same mean gain, spread evenly", (0.3 + noise) * n)):
        rows.append(
            {
                "true_gain": "planted",
                "case": name,
                "sets": 1,
                "one_deletion_creates_beats": float(flips(s, n, w17, w18)),
            }
        )
    c.write(rows, "yardstick.csv", 2)


def measure(name: str, x: pd.DataFrame, m: str) -> float:
    """Return one score of one model, turned so that higher is better."""
    p, o, n = x[m].to_numpy(), x["obs"].to_numpy(), x["n"].to_numpy(float)
    err = 100 * np.abs(p - o)
    if name == "households":
        return -float(np.average(err, weights=n))
    if name == "root mean square":
        return -float(np.sqrt((err**2).mean()))
    if name == "log-odds":
        y = x["y"].to_numpy(float)
        return -float(np.abs(np.log(p / (1 - p)) - np.log((y + 0.5) / (n - y + 0.5))).mean())
    if name == "departments equal":
        return -float(np.mean([e.mean() for e in np.split(err, np.flatnonzero(np.diff(x["copy"])) + 1)]))
    if name == "deviance":
        return -float(1000 * 2 * (xlogy(o, o / p) + xlogy(1 - o, (1 - o) / (1 - p))).mean())
    if name == "rank":
        return c.spearman(p, o)
    cut = np.flatnonzero(np.diff(x["copy"])) + 1
    parts = [(len(a), c.spearman(a, b)) for a, b in zip(np.split(p, cut), np.split(o, cut), strict=True)]
    return float(np.average([r for _, r in parts], weights=[k for k, _ in parts]))


MEASURES = [
    "households",
    "root mean square",
    "log-odds",
    "departments equal",
    "deviance",
    "rank",
    "rank inside departments",
]


def decimals(q: str, model: str) -> int:
    """Return how many decimals a gain is printed with: by the suppression rule (docs/data-card.md)."""
    if q == "deviance":
        return -1
    return 2 if (q, model) == ("rank inside departments", "d") else 1


SHOWN = ["gain", "lo", "hi", "jack_lo", "jack_hi"]


def measures(x: pd.DataFrame, w18: np.ndarray) -> None:
    """Compare every model with (b) under seven measures, Holm over the 35."""
    groups = [g for _, g in x.sort_values("departamento").groupby("departamento")]
    names = ["b", *c.OTHERS]

    def scores(pick: list[int]) -> np.ndarray:
        t = pd.concat([groups[i].assign(copy=j) for j, i in enumerate(pick)], ignore_index=True)
        return np.array([[measure(q, t, m) for m in names] for q in MEASURES])

    full = scores(list(range(18)))
    leave = np.stack([scores([j for j in range(18) if j != i]) for i in range(18)])
    boot = np.stack([scores(np.repeat(np.arange(18), k).tolist()) for k in w18])
    rows = []
    for i, q in enumerate(MEASURES):
        for j, m in enumerate(c.OTHERS, start=1):
            est = float(full[i, j] - full[i, 0])
            lo, hi = np.quantile(boot[:, i, j] - boot[:, i, 0], [0.025, 0.975])
            jlo, jhi, p = c.jackknife(leave[:, i, j] - leave[:, i, 0], est)
            rows.append(
                {
                    "measure": q,
                    "model": m,
                    "score_b": abs(full[i, 0]),
                    "score": abs(full[i, j]) if "rank" not in q else full[i, j],
                    "gain": est,
                    "lo": lo,
                    "hi": hi,
                    "jack_lo": jlo,
                    "jack_hi": jhi,
                    "p": p,
                }
            )
    out = pd.DataFrame(rows)
    out["holm_35"] = c.holm(out["p"].to_numpy())
    out.to_csv(c.WORK / "measures_full.csv", index=False)
    out["holm_under_0.05"] = out.pop("holm_35") < 0.05  # the p-values themselves say too much about single counts
    for places in (-1, 1):
        rows_at = [decimals(q, m) == places for q, m in zip(out["measure"], out["model"], strict=True)]
        out.loc[rows_at, SHOWN] = out.loc[rows_at, SHOWN].round(places)
    out = out.drop(columns=["score_b", "score", "p"])
    c.write(out, "measures.csv", 2)


def households(x: pd.DataFrame) -> None:
    """Turn the errors into households, and score a use: reach the municipalities with the highest predicted share."""
    x, total = x.assign(perfect=x["obs"]), float(x["n"].sum())
    rows = []
    for m in ["a", "b", *c.RICH, "perfect"]:
        t = x.sample(frac=1, random_state=1).sort_values(m, ascending=False, kind="stable")
        take = (t["n"].cumsum() - t["n"]) < 0.2 * total
        rows.append(
            {
                "model": m,
                "misplaced_households": round(float(((x[m] - x["obs"]).abs() * x["n"]).sum()), -3),
                "typical_miss": round(float(((x[m] - x["obs"]).abs() * x["n"]).median()), -1),
                "top_fifth_holds": float(t.loc[take, "y"].sum() / x["y"].sum()),
            }
        )
    c.write(rows, "households.csv", 2)
    print(
        {
            "households": total,
            "with an emigrant": int(x["y"].sum()),
            "mean": total / len(x),
            "median": x["n"].median(),
            "0.5 points in the median municipality": 0.005 * x["n"].median(),
        }
    )


def main() -> None:
    """Run the tests that use the published predictions."""
    c.WORK.mkdir(parents=True, exist_ok=True)
    x = c.wide(pd.read_csv(PUBLISHED + "predicciones.csv"))
    w17, w18 = c.weights(17), c.weights(18)
    comes_back(x, w18)
    scoring(x, w17, w18)
    yardstick(x, w17, w18)
    households(x)
    measures(x, w18)


if __name__ == "__main__":
    main()
