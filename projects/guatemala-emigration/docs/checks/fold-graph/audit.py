"""What a cold audit asked for (RULE.md, amendment 3): intervals, counts and yes or no, never a figure for one fold.

From the project folder, after `graph_fits.py tables WORK`, with the same WORK:
    python docs/checks/fold-graph/audit.py WORK    writes audit.json and audit_intervals.csv
"""

import json
import sys
from pathlib import Path
from typing import Any

import graph_fits as gf
import numpy as np
import pandas as pd
import plain_errors
from scipy.special import logit

from src import compare
from src import predict_base as pb

SLOPE = "dist_capital_km"  # the slope that the rule speaks of
EXACT = 1e-6  # logit units: the predictions must be a straight line in the inputs


def slope_interval(c: pd.DataFrame) -> tuple[float, float, float]:
    """Return the calibration slope of (c) and its 95% interval, with the draws of departments of src/compare.py."""
    c = c.sort_values(["departamento", "muni_2002"]).reset_index(drop=True)
    x, y = logit(c["pred"].to_numpy()), np.asarray(pb.emp_logit(c["y"], c["n"]))
    groups = c.groupby("departamento").indices
    depts = np.array(sorted(groups))
    rng = np.random.default_rng(np.random.SeedSequence(pb.SEED).spawn(2)[1])
    draws = [
        np.concatenate([groups[d] for d in rng.choice(depts, len(depts), replace=True)]) for _ in range(compare.N_BOOT)
    ]
    slopes = np.array([np.polyfit(x[i], y[i], 1)[0] for i in draws])
    low, high = np.quantile(slopes, [0.025, 0.975])
    return float(np.polyfit(x, y, 1)[0]), float(low), float(high)


def recovered(x: np.ndarray, pred: np.ndarray) -> np.ndarray | None:
    """Return the model's slopes from the predictions of one fold, or None where the inputs can't separate them.

    A held-out prediction is the fixed part only, so its logit is a straight line in the inputs. An input that is
    constant inside the department goes into the intercept; its slope comes back as missing.
    """
    moves = np.ptp(x, axis=0) > EXACT
    design = np.column_stack([np.ones(len(x)), x[:, moves]])
    if np.linalg.matrix_rank(design) < design.shape[1]:
        return None
    beta = np.linalg.lstsq(design, logit(pred), rcond=None)[0]
    if np.abs(design @ beta - logit(pred)).max() > EXACT:
        raise ValueError("the predictions of a fold are not a straight line in the inputs")
    out = np.full(x.shape[1], np.nan)
    out[moves] = beta[1:]
    return out


def slopes_fall(old: pd.Series, new: pd.Series) -> dict[str, int]:
    """Count the folds whose slopes can be recovered, and those where SLOPE is lower with the new graph."""
    at, seen, lower = pb.INPUTS.index(SLOPE), 0, 0
    for dept in sorted(gf.data_of("base")["departamento"].unique()):
        tr, te = gf.frames("base", dept)
        x = pb.standardise(tr, te, pb.INPUTS)[1]
        a, b = (recovered(x, p.loc[te["muni_2002"]].to_numpy()) for p in (old, new))
        if a is not None and b is not None and not np.isnan(a[at]):
            seen += 1
            lower += int(b[at] < a[at])
    return {"folds_recovered": seen, "folds_where_it_is_lower": lower}


def one_fold(gain: pd.Series, dept: pd.Series) -> dict[str, bool]:
    """Say whether one fold holds more than all of the net gain, and the sign over the others."""
    by_fold = gain.groupby(dept).sum()
    rest = by_fold.sum() - by_fold.max()
    return {"one_fold_holds_more_than_all": bool(by_fold.max() > by_fold.sum() > 0), "others_are_worse": bool(rest < 0)}


def degree(edges: pd.DataFrame, ids: list[int]) -> pd.Series:
    """Count the neighbours of each municipality within the distance limit."""
    e = edges[edges["km"] <= gf.CAP_KM]
    return pd.concat([e["muni_a"], e["muni_b"]]).value_counts().reindex(ids, fill_value=0)


def loss(dev: pd.DataFrame, shift: pd.Series) -> dict[str, Any]:
    """Split the loss of neighbours: the departments set aside, common to all folds, and the one held out."""
    ids = sorted(dev["muni_2002"])
    full, common = degree(gf.study_graph(), ids), degree(gf.dropped(set(ids)), ids)
    adds = {}
    for dept, g in dev.groupby("departamento"):
        train = sorted(set(ids) - set(g["muni_2002"]))
        adds[dept] = 100 * float((degree(gf.dropped(set(train)), train) < common[train]).mean())
    own = pd.Series(adds)
    return {
        "set_aside_percent": round(100 * float((common < full).mean()), 1),
        "held_out_adds_percent": [round(own.min()), round(own.max())],
        "spearman_held_out_and_change": round(float(own.corr(shift, method="spearman")), 2),
    }


def main(work: Path) -> None:
    """Write audit.json and audit_intervals.csv."""
    dev = gf.data_of("base")
    depts = sorted(int(d) for d in dev["departamento"].unique())
    plain_errors.need(*(work / f"{p}{r}_{d}.csv" for p in ("", "far_") for r in gf.RUNS for d in depts))
    new = {
        r: gf.second_start(r, pd.concat([pd.read_csv(work / f"{r}_{d}.csv") for d in depts], ignore_index=True), work)[
            0
        ]
        for r in gf.RUNS
    }
    old, again = (t.sort_values("muni_2002").reset_index(drop=True) for t in (gf.published_c(), new["base"]))
    # the published fit stands where src/compare.py puts the baseline: its "gain" is then published minus new
    paired = gf.score(again, old.assign(modelo="b"))
    share = old["y"] / old["n"]
    gain = 100 * ((old["pred"] - share).abs() - (again["pred"] - share).abs())
    shift = (100 * (old["pred"] - again["pred"])).abs().groupby(old["departamento"]).mean()
    everyone = set(dev["muni_2002"])
    rows = [("calibration slope, triangulated again", r, *slope_interval(new[r])) for r in gf.RUNS]
    rows.append(
        ("error in points, published minus new", "base", *(paired[k] for k in ("mejora_vs_b", "ic_inf", "ic_sup")))
    )
    table = pd.DataFrame(rows, columns=["figure", "run", "estimate", "low", "high"])
    table.round(2).to_csv(gf.HERE / "audit_intervals.csv", index=False)
    out = {
        "folds": one_fold(gain, old["departamento"]),
        "slope_between_graphs": slopes_fall(*(t.set_index("muni_2002")["pred"] for t in (old, again))),
        "edges_before_the_limit": {"dropped": len(gf.dropped(everyone)), "again": len(gf.again(everyone))},
        "loss_of_neighbours": loss(dev, shift),
    }
    (gf.HERE / "audit.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
