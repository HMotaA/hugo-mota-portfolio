"""How far the gap between women and men moves with the group, the period, the age and the place. Exploratory.

Computed on 2027-01-01, after every result, with no rule set first. Only tables the study already publishes.
Methods: ratio of odds; error propagation on the log scale, with the survey's published margins of B05008 per person, as
in account.py; crude odds ratio of women against men per person-year.

Run from the project folder: .venv/bin/python docs/checks/whole-households/finer.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import importlib.util
from math import exp, log, sqrt

import pandas as pd
import plain_errors  # noqa: F401 - a missing file or argument is told in one line

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("whole_households", HERE / "account.py")
account = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(account)
ext = account.ext

NONE = "no spouse, partner, parent or child"
BEFORE = "no family that can predate leaving"
GROUP_QUARTERS = ("institution", "other group quarters")
AGES, AREAS = "age at leaving", "home"


def per_person(e: pd.DataFrame) -> dict[str, float]:
    """Give the variance per person of a published count, by sex."""
    b = e[e["id"] == "b05008"].set_index(["sex", "measure"])["value"]
    return {x: (b[x, "90% margin"] / ext.Z90) ** 2 / b[x, "persons, weighted"] for x in account.SEXES}


def groups(s: pd.DataFrame, e: pd.DataFrame) -> pd.DataFrame:
    """Women's share and the implied odds ratio in the survey of 2018, for smaller and smaller groups."""
    t = account.families(s, e)
    f = t.pivot(index="sex", columns="lives", values="most")
    quarters = {x: sum(account.pick(s, "relation", x, k)["value"].sum() for k in GROUP_QUARTERS) for x in account.SEXES}
    everyone = f.sum(axis=1)
    before = t.pivot(index="sex", columns="lives", values="middle").sum(axis=1)
    people = {
        "everyone": everyone,
        "no spouse": everyone - f["lives with a spouse"],
        BEFORE: everyone - before,
        NONE: f["none of these"],
        f"{NONE}, and not in group quarters": f["none of these"] - pd.Series(quarters),
    }
    census = ext.share(*ext.census_sex()["10-59"])
    (average, recent), v = ext.undercount_factors(e), per_person(e)
    study = (log(ext.OR_HI) - log(ext.OR_LO)) / (2 * ext.Z95)
    out = []
    for name, n in people.items():
        w, m = float(n["women"]), float(n["men"])
        r = ext.recording_ratio(census, ext.share(m, w))
        survey = sqrt(v["women"] / w + v["men"] / m)
        one, both = ext.Z95 * survey, ext.Z95 * sqrt(survey**2 + study**2)
        lo, hi = (w / m * exp(k * one) for k in (-1, 1))
        x = ext.OR / r
        out.append(
            dict(group=name, women=w, men=m, women_share=ext.share(m, w), share_lo=lo / (1 + lo),
                 share_hi=hi / (1 + hi), recording_ratio=r, implied_or=x, survey_lo=x * exp(-one),
                 survey_hi=x * exp(one), both_lo=x * exp(-both), both_hi=x * exp(both),
                 undercount_average=x * average, undercount_recent=x * recent)
        )  # fmt: skip
    return pd.DataFrame(out)


def crude(t: pd.DataFrame) -> float:
    """Odds of leaving in a year, women against men, from counts and person-years."""
    g = t.groupby("sex")[["eventos", "persona_anios"]].sum()
    o = g["eventos"] / (g["persona_anios"] - g["eventos"])
    return float(o[2] / o[1])


def patterns(e: pd.DataFrame) -> pd.DataFrame:
    """Arrests by period, arrests less returns, and the census's crude ratio by age, home and year."""
    census, rows = ext.census_sex(), []
    for name, years in (("2008-2012", range(2008, 2013)), ("2013-2018", range(2013, 2019))):
        w = ext.share(*ext.by_sex(e, "trac_year", years))
        rows.append(("arrests by fiscal years", name, w, ext.OR / ext.recording_ratio(ext.share(*census[name]), w)))
    arrested = ext.by_sex(e, "trac_year", range(2017, 2019))
    back = ext.by_sex(e, "iom_returns_sex", measure="returned from United States")
    for name, part in (("as counted", 0), ("less half of the returns", 0.5), ("less all returns", 1)):
        w = ext.share(*(a - part * b for a, b in zip(arrested, back, strict=True)))
        rows.append(("arrests of 2017-2018", name, w, float("nan")))
    rates = account.PROJECT / "reports/probabilidades"
    by_age, by_home, by_year = (pd.read_csv(rates / f"cruce_{k}.csv") for k in (1, 2, 7))
    for t in (by_age, by_home, by_year):
        if not t["mostrado"].all():
            raise ValueError("a published rate is hidden, so a crude ratio would leave people out")
    rows.append(("census, crude", "all", float("nan"), crude(by_age)))
    rows += [(AGES, f"{k}-{k + 4}", float("nan"), crude(t)) for k, t in by_age.groupby("age_b")]
    rows += [(AREAS, {1: "urban", 2: "rural"}[k], float("nan"), crude(t)) for k, t in by_home.groupby("area")]
    rows += [("year", str(k), float("nan"), crude(t)) for k, t in by_year.groupby("t")]
    return pd.DataFrame(rows, columns=["what", "part", "women_share", "odds_ratio"])


def main() -> None:
    """Write the two tables and print them."""
    s, e = account.read()
    for name, t in (("finer", groups(s, e)), ("patterns", patterns(e))):
        t.round(4).to_csv(HERE / f"{name}.csv", index=False, lineterminator="\n")
        sys.stdout.write(f"{t.round(3).to_string()}\n\n")


if __name__ == "__main__":
    main()
