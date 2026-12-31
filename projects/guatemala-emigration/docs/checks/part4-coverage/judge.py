"""Apply RULE.md to coverage.csv: which interval stands for each term, and which one to quote.

Usage, from the project root: .venv/bin/python docs/checks/part4-coverage/judge.py
Writes stands.csv (every term and interval, with its worst arm) and recommended_intervals.csv (what to quote).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import pandas as pd

HERE = Path(__file__).parent
MATCHING = ["a", "b_low", "b_high", "c", "c_two", "d", "c_match", "g_tied"]
MAIN = ["model, normal", "model, t17", "departments left out, t17", "slope may differ, t17"]
RESERVE = "reserve: model, t5"
FLOOR, WIDE = 93.0, 97.0


def stands(cover: pd.DataFrame) -> pd.DataFrame:
    """Return the worst coverage of each interval for each term over the matching arms, and whether it stands."""
    inside = cover[cover["arm"].isin(MATCHING)]
    worst = inside.loc[inside.groupby(["term", "interval"], sort=False)["coverage"].idxmin()]
    out = worst[["term", "interval", "arm", "datasets", "coverage", "mc_low", "mc_high"]].rename(
        columns={"arm": "worst_arm", "coverage": "worst_coverage"}
    )
    out["stands"] = out["worst_coverage"] >= FLOOR
    out["near_thing"] = (out["mc_low"] < FLOOR) & (out["mc_high"] >= FLOOR)
    keys = ["term", "interval"]
    best = inside.groupby(keys)["coverage"].max().rename("highest_coverage").reset_index()
    width = inside[inside["arm"] == "c"][[*keys, "median_half_width"]].rename(
        columns={"median_half_width": "half_width_in_c"}
    )
    out = out.merge(best, on=keys).merge(width, on=keys)
    out["wide"] = out["highest_coverage"] > WIDE
    return out


def choose(rows: pd.DataFrame) -> str:
    """Return the interval to quote for one term, by the order of RULE.md."""
    main = rows[rows["interval"].isin(MAIN)]
    if main["stands"].any():
        return str(main[main["stands"]].sort_values("half_width_in_c").iloc[0]["interval"])
    if rows.loc[rows["interval"] == RESERVE, "stands"].item():
        return RESERVE
    return str(rows[rows["interval"].isin([*MAIN, RESERVE])].sort_values("worst_coverage").iloc[-1]["interval"])


def main() -> None:
    """Write both tables and print the choice."""
    cover = pd.read_csv(HERE / "coverage.csv")
    if missing := set(MATCHING) - set(cover["arm"]):
        raise SystemExit(f"arms still to run: {sorted(missing)}")
    table = stands(cover)
    table.to_csv(HERE / "stands.csv", index=False)
    everywhere = [k for k in MAIN if table.loc[table["interval"] == k, "stands"].all()]
    # the second addendum: g_tied changes the choice only for a term that fails there
    first = stands(cover[cover["arm"] != "g_tied"])
    twelve = first[first["term"] != "sex2"]
    whole = [k for k in MAIN if twelve.loc[twelve["interval"] == k, "stands"].all()]
    pick = pd.DataFrame([{"term": t, "narrowest_that_stands": choose(g)} for t, g in table.groupby("term", sort=False)])
    # RULE.md: one interval that stands for all 12 conditions is recommended for the whole table
    pick["interval"] = pick["narrowest_that_stands"]
    if whole:
        holds = set(table.loc[(table["interval"] == whole[0]) & table["stands"], "term"])
        pick.loc[(pick["term"] != "sex2") & pick["term"].isin(holds), "interval"] = whole[0]
    shown = pd.read_csv(HERE / "real_intervals.csv").merge(pick, on=["term", "interval"])
    shown = shown.merge(table[["term", "interval", "worst_coverage", "worst_arm"]], on=["term", "interval"])
    shown.to_csv(HERE / "recommended_intervals.csv", index=False)
    sys.stdout.write(f"stand for all 13 terms: {everywhere}\nstand for all 12 conditions, before g_tied: {whole}\n")
    columns = ["term", "interval", "odds_ratio", "low", "high", "p", "holm", "worst_coverage", "narrowest_that_stands"]
    sys.stdout.write(shown[columns].to_string(index=False) + "\n")


if __name__ == "__main__":
    main()
