"""The census of 2018 and the US survey (ACS) on the same people: same ages in 2018, same years. Rule: RULE.md.

Exploratory, computed on 2027-01-01, after the study's results. Totals of the 18 development departments, none under 20.
Methods: ratio of odds; delete-one jackknife over departments (t, 17 degrees of freedom) and percentile bootstrap
(10,000 draws, seed 20270101); survey error from the margins of B05008 scaled by the root of the population, as in
validate.py, or from a design effect.

Run from the project folder: .venv/bin/python docs/checks/matched-cohort/matched.py [folder of INE's 2018 files]
With the folder, census.csv is counted again from INE's files. Without it, the other tables are made from census.csv.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import importlib.util
from math import exp, hypot, log, sqrt

import numpy as np
import pandas as pd
import plain_errors

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("whole_households", HERE.parent / "whole-households/account.py")
account = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(account)
ext = account.ext

DEVELOPMENT = [d for d in range(1, 23) if d not in ext.SET_ASIDE]
GROUPS = {"26-59": (26, 59), "10-59": (10, 59)}
ENTRY = range(2008, 2018)
WINDOWS = {  # name: first year, last year, years added to both ages
    "main": (2008, 2017, 0),
    "left 2007-2016": (2007, 2016, 0),
    "left 2009-2018": (2009, 2018, 0),
    "without 2008": (2009, 2017, 0),
    "ages one year lower": (2008, 2017, -1),
    "ages one year higher": (2008, 2017, 1),
}
SEED, DRAWS, T17, SMALLEST = 20270101, 10_000, 2.109816, 20
MISSED = (0.10, 0.01)  # men and women the survey misses: Van Hook et al. 2021, in sources.csv
NATIONAL = 0.225  # women among emigrants listed, 22 departments (sources.csv, census_22)
RETURNED = (75_595, 8_614)  # returned from the United States in 2017-2018 (sources.csv)
READINGS = ("as counted", "average undercount", "newcomers missed most", "newcomers missed most, 10% on average")
DESIGN_EFFECTS = (1.5, 2.0, 2.5)


# ------------------------------------------------------------------------------------------------ INE's files
def count(raw: Path) -> pd.DataFrame:
    """Count census.csv from INE's files: totals of the 18 departments, and how they vary between departments."""
    import duckdb

    names = {"m": raw / "MIGRACION_BDP.csv", "p": raw / "PERSONA - BDP.csv"}
    plain_errors.need(*names.values())
    con = duckdb.connect()
    con.execute("SET threads = 2")
    how = "all_varchar=true, header=true, quote='\"', escape='\"', delim=','"
    kept = f"trim(DEPARTAMENTO)::INT NOT IN {tuple(sorted(ext.SET_ASIDE))}"
    con.execute(f"""CREATE TABLE m AS SELECT trim(DEPARTAMENTO)::INT dep, trim(PEI3)::INT sex, trim(PEI4)::INT age,
        trim(PEI5)::INT yr FROM read_csv('{names["m"]}', {how}) WHERE {kept}""")
    con.execute(f"""CREATE TABLE p AS SELECT trim(DEPARTAMENTO)::INT dep, trim(PCP6)::INT sex, trim(PCP7)::INT age,
        count(*) n FROM read_csv('{names["p"]}', {how}) WHERE trim(PCP5) <> '15' AND {kept} GROUP BY ALL""")
    refuse({r[0] for r in con.execute("SELECT DISTINCT dep FROM m UNION SELECT DISTINCT dep FROM p").fetchall()})

    def by_department(query: str) -> np.ndarray:
        out = np.zeros((len(DEVELOPMENT), 2))
        for dep, sex, n in con.execute(query).fetchall():
            out[DEVELOPMENT.index(dep), sex - 1] = n
        return out

    rows = []
    for group, (low, high) in GROUPS.items():
        people = by_department(f"SELECT dep, sex, sum(n) FROM p WHERE age BETWEEN {low} AND {high} GROUP BY ALL")
        for what, (first, last, shift) in WINDOWS.items():
            listed = by_department(f"""SELECT dep, sex, count(*) FROM m WHERE yr BETWEEN {first} AND {last}
                AND age + 2018 - yr BETWEEN {low + shift} AND {high + shift} GROUP BY ALL""")
            error, lo, hi = spread(listed)
            rows.append((group, f"listed, {what}", *listed.sum(0), error, lo, hi))
        rows.append((group, "residents", *people.sum(0), *spread(people)))
    for what, where in (
        ("at departure, 2008-2017", "yr BETWEEN 2008 AND 2017 AND age BETWEEN 10 AND 59"),
        ("no year", "yr = 9999 AND age BETWEEN 10 AND 59"),
    ):
        n = by_department(f"SELECT dep, sex, count(*) FROM m WHERE {where} GROUP BY ALL").sum(0)
        rows.append(("10-59", f"listed, {what}", *n, *[np.nan] * 3))
    out = pd.DataFrame(rows, columns=["age_2018", "what", "men", "women", "log_error", "boot_lo", "boot_hi"])
    if out[["men", "women"]].min().min() < SMALLEST:
        raise ValueError(f"a count under {SMALLEST}: nothing is written")
    return out.astype({"men": int, "women": int}).round(4)


def refuse(departments: set[int]) -> None:
    """Stop unless the departments are the 18 of development."""
    if departments != set(DEVELOPMENT):
        raise ValueError("the departments are not the 18 of development: nothing is counted")


def spread(n: np.ndarray) -> tuple[float, float, float]:
    """Jackknife error of the log of women per man over departments, and the bootstrap's ends of women per man."""
    k = len(n)
    left = np.array([log(w / m) for m, w in (n.sum(0) - n)])
    pick = np.random.default_rng(SEED).integers(0, k, (DRAWS, k))
    drawn = n[pick].sum(1)
    lo, hi = np.percentile(drawn[:, 1] / drawn[:, 0], [2.5, 97.5])
    return sqrt((k - 1) / k * ((left - left.mean()) ** 2).sum()), float(lo), float(hi)


# ------------------------------------------------------------------------------------------------ the comparison
def census() -> pd.DataFrame:
    """Return census.csv, by age group and row."""
    return pd.read_csv(HERE / "census.csv").set_index(["age_2018", "what"])


def survey(s: pd.DataFrame, group: str, years: range = ENTRY) -> np.ndarray:
    """Men and women of the survey of 2018, by age group and year of entry."""
    return np.array(ext.by_sex(s, f"acs2018_{group.replace('-', '_')}", years))


def log_error(s: pd.DataFrame, people: float) -> float:
    """Return the standard error of the log odds of a woman among this many weighted people of the survey."""
    men, women = ext.by_sex(s, "b05008", measure="persons, weighted")
    w = ext.share(men, women)
    return ext.share_error(s, people) / (w * (1 - w))


def missed_less(rate: float, entered: tuple[float, float], longer: float) -> float:
    """Rate after 10 years at which `rate` of all are missed: one, two and three times it by years in the country."""
    low, high = 0.0, rate
    for _ in range(80):
        k = (low + high) / 2
        true = longer / (1 - k) + entered[0] / (1 - 2 * k) + entered[1] / (1 - 3 * k)
        low, high = (k, high) if 1 - (longer + sum(entered)) / true < rate else (low, k)
    return k


def true_numbers(s: pd.DataFrame, group: str, years: range = ENTRY) -> dict[str, np.ndarray]:
    """Men and women in the United States under each reading of the survey."""
    early, late = (survey(s, group, range(max(y.start, years.start), min(y.stop, years.stop))) for y in ext.YEARS_HERE)
    everyone = np.array(ext.by_sex(s, "acs2018_stock"))
    entered = [np.array(ext.by_sex(s, "acs2018_all", y)) for y in ext.YEARS_HERE]
    full = np.array(MISSED)
    less = np.array(
        [missed_less(MISSED[i], (entered[0][i], entered[1][i]), (everyone - sum(entered))[i]) for i in (0, 1)]
    )
    counted = early + late
    by_time = [early / (1 - 2 * k) + late / (1 - 3 * k) for k in (full, less)]
    return dict(zip(READINGS, (counted, counted / (1 - full), *by_time), strict=True))


def around(value: float, *errors: float) -> tuple[float, float]:
    """95% ends on the log scale; each error is already multiplied by its own quantile."""
    half = hypot(*errors)
    return value * exp(-half), value * exp(half)


def everyone_reported() -> float:
    """Return people reported, with or without a year or details, per person listed with a year, as account.py does."""
    return (account.LISTED + account.NOT_DESCRIBED) / (account.LISTED - account.NO_YEAR)


def to_22() -> float:
    """Return dated departures of 2008-2017 in 22 departments per one in the 18, from the published table."""
    t = pd.read_csv(ext.PROJECT / "reports/emigrantes/emigrantes_departamento_anio.csv")
    t = t[t["anio"].isin([str(y) for y in ENTRY])]
    return float(t["emigrantes"].sum() / t.loc[~t["departamento"].isin(ext.SET_ASIDE), "emigrantes"].sum())


def comparison(s: pd.DataFrame, c: pd.DataFrame) -> pd.DataFrame:
    """One row per age group and reading: both shares of women, both odds ratios, and what the census misses."""
    out, all_reported, scale = [], everyone_reported(), to_22()
    for group in GROUPS:
        here, home = (c.loc[(group, x)] for x in ("listed, main", "residents"))
        n, counted = here[["men", "women"]].to_numpy(float), survey(s, group)
        per_woman = home["men"] / home["women"]
        sampling = ext.Z95 * log_error(s, counted.sum())
        for reading, people in true_numbers(s, group).items():
            r = ext.recording_ratio(ext.share(*n), ext.share(*people))
            implied = people[1] / people[0] * per_woman
            lo, hi = around(implied, sampling, T17 * home["log_error"])
            r_lo, r_hi = around(r, sampling, T17 * here["log_error"])
            row = dict(age_2018=group, reading=reading, census_women=ext.share(*n), survey_women=ext.share(*people),
                       missed_men=1 - counted[0] / people[0], missed_women=1 - counted[1] / people[1],
                       census_or=n[1] / n[0] * per_woman, implied_or=implied, or_lo=lo, or_hi=hi, ratio=r,
                       ratio_lo=r_lo, ratio_hi=r_hi, implied_from_model=ext.OR / r)  # fmt: skip
            silent = n.sum() * account.NOT_DESCRIBED / (account.LISTED - account.NO_YEAR)  # sex not asked of them
            row["women_needed"] = (ext.share(*people) * (n.sum() + silent) - n[1]) / silent
            for base, k in (("dated", 1.0), ("reported", all_reported)):
                for end, abroad in zip(("lo", "hi"), reversed(account.US_SHARE), strict=True):
                    gone = 1 - n * scale * k * abroad / people
                    row |= {f"{base}_men_{end}": gone[0], f"{base}_women_{end}": gone[1]}
            out.append(row)
    return pd.DataFrame(out)


def intervals(s: pd.DataFrame, c: pd.DataFrame) -> pd.DataFrame:
    """Return the survey's odds ratio, as counted, and the ratio of both under other errors of the survey."""
    out, t = [], comparison(s, c).set_index(["age_2018", "reading"])
    for group in GROUPS:
        row, counted, w = t.loc[(group, READINGS[0])], survey(s, group), ext.share(*survey(s, group))
        asked = sum(ext.by_sex(s, "acs2018_n", ENTRY)) * counted.sum() / sum(ext.by_sex(s, "acs2018_all", ENTRY))
        errors = {"published margins": log_error(s, counted.sum())}
        errors["published margins, 1.25 times"] = 1.25 * errors["published margins"]
        errors |= {f"design effect {d}": sqrt(d / (asked * w * (1 - w))) for d in DESIGN_EFFECTS}
        between = {x: T17 * c.loc[(group, x), "log_error"] for x in ("listed, main", "residents")}
        for name, e in errors.items():
            lo, hi = around(row["implied_or"], ext.Z95 * e, between["residents"])
            r_lo, r_hi = around(row["ratio"], ext.Z95 * e, between["listed, main"])
            out.append(
                dict(age_2018=group, survey_error=name, interviews=asked, log_error=e, implied_or=row["implied_or"],
                     or_lo=lo, or_hi=hi, ratio=row["ratio"], ratio_lo=r_lo, ratio_hi=r_hi)
            )  # fmt: skip
    return pd.DataFrame(out)


def bounds(s: pd.DataFrame, c: pd.DataFrame) -> pd.DataFrame:
    """Return the census's odds of a woman over the survey's, moved by each thing that cannot be matched."""
    out = []
    pooled = ext.sensitivity(s).set_index(["group", "survey"]).loc["everyone", "women_share"]
    level = ext.odds(pooled["2016-2019 pooled"]) / ext.odds(pooled["2018"])
    men, women = ext.census_sex()["undated too"]  # all ages, left 2008-2018 or with no year, from published tables
    for group in GROUPS:
        n = {w: c.loc[(group, f"listed, {w}"), ["men", "women"]].to_numpy(float) for w in WINDOWS}
        m, f = n["main"]
        there, us = survey(s, group), ext.odds(ext.share(*survey(s, group)))
        undated = c.loc[("10-59", "listed, no year"), ["men", "women"]].to_numpy(float)
        most = true_numbers(s, group)[READINGS[2]]
        rows = {"main": f / m / us}
        for share in account.US_SHARE:
            other = (1 - share) * (m + f)
            rows[f"{1 - share:.0%} went elsewhere, all men"] = f / (m - other) / us
            rows[f"{1 - share:.0%} went elsewhere, all women"] = (f - other) / m / us
        rows["22 departments"] = f / m / us * ext.odds(NATIONAL) / (women / men)
        rows["people with no year added"] = (f + undated[1]) / (m + undated[0]) / us
        rows["only the women with no year added"] = (f + undated[1]) / m / us
        for w in list(WINDOWS)[1:]:
            a = survey(s, group, range(2009, 2018)) if w == "without 2008" else there
            rows[f"{w}{', both' if w == 'without 2008' else ', census'}"] = n[w][1] / n[w][0] / (a[1] / a[0])
        rows["survey at the level of its four years"] = f / m / us / level
        both = np.array([m, f]) * to_22() + RETURNED, there + RETURNED
        rows["returns of 2017-2018 added to both"] = both[0][1] / both[0][0] / (both[1][1] / both[1][0])
        other = (1 - account.US_SHARE[0]) * (m + f)
        rows["all at once: newcomers missed most, 11% elsewhere all men, women with no year, four years"] = (
            (f + undated[1]) / (m - other) / (most[1] / most[0] * level)
        )
        out += [dict(age_2018=group, bound=k, ratio=v) for k, v in rows.items()]
    return pd.DataFrame(out)


def marriage(s: pd.DataFrame, w: pd.DataFrame) -> pd.DataFrame:
    """Women's share without the wives who were married by entry; over all men, and over men with no wife there."""
    spouse = {k: account.pick(w, "wives", k, "spouse present, total")["value"].sum() for k in account.SEXES}
    after = {k: account.pick(w, "married_since_2008", k, "after entry")["value"].sum() for k in account.SEXES}
    numbers, out = true_numbers(s, "10-59", range(2008, 2019)), []
    counted = numbers[READINGS[0]]
    for reading, people in numbers.items():
        scale = people / counted
        women = counted[1] - (spouse["women"] - after["women"])
        men = {"no husband left out": counted[0], "all husbands left out": counted[0] - spouse["men"],
               "husbands married by entry left out": counted[0] - (spouse["men"] - after["men"])}  # fmt: skip
        for end, m in men.items():
            out.append(dict(reading=reading, men=end, women_share=ext.share(m * scale[0], women * scale[1])))
    return pd.DataFrame(out)


def main() -> None:
    """Write the tables."""
    if len(sys.argv) > 1:
        count(Path(sys.argv[1]).expanduser()).to_csv(HERE / "census.csv", index=False, lineterminator="\n")
    w, s = account.read()
    c = census()
    made = (comparison(s, c), intervals(s, c), bounds(s, c), marriage(s, w))
    for name, t in zip(("comparison", "intervals", "bounds", "marriage"), made, strict=True):
        t.round(4).to_csv(HERE / f"{name}.csv", index=False, lineterminator="\n")
        sys.stdout.write(f"{name}\n{t.round(3).to_string()}\n")


if __name__ == "__main__":
    main()
