"""Do outside sources agree with the study's two main findings? Rule: RULE.md. Every outside number comes from sources.csv.

Methods: recording ratio (ratio of odds) for women against men; Spearman's rank correlation with a percentile bootstrap over
departments and the Bonett-Wright interval on Fisher's z scale. Only the 18 development departments enter a new computation.

Run from the project folder: .venv/bin/python docs/checks/external-validation/validate.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import csv
from collections import defaultdict
from math import atanh, exp, log, sqrt, tanh

import numpy as np
import pandas as pd
from scipy.stats import rankdata

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
SET_ASIDE = {2, 10, 12, 15}  # El Progreso, Suchitepequez, San Marcos, Baja Verapaz: never in a new computation
OR, OR_LO, OR_HI = 0.23, 0.17, 0.31  # results-part4.md section 4: women against men, leaving departments out
SEED, DRAWS = 20261226, 10_000
Z90, Z95 = 1.645, 1.96
SURVEYS = (2016, 2017, 2018, 2019)
YEARS_HERE = (range(2008, 2014), range(2014, 2019))  # in the 2018 survey: 5 to 10 years in the US, and under 5


def read_sources(path: Path = HERE / "sources.csv") -> pd.DataFrame:
    """The hand-copied figures, one per row."""
    return pd.read_csv(path)


def odds(w: float) -> float:
    """Women per man, from the share of women."""
    return w / (1 - w)


def share(men: float, women: float) -> float:
    """Share of women."""
    return women / (men + women)


def recording_ratio(census_share: float, outside_share: float) -> float:
    """Women recorded per man recorded, of equal true numbers, if the outside mix were the true one."""
    return odds(census_share) / odds(outside_share)


def reading_sex(ratio: float) -> str:
    """The words fixed in RULE.md."""
    if OR_HI / ratio >= 1:
        return "does not support the size, and the direction is not safe"
    if ratio < 0.49:
        return "same direction; our gap is too wide, by more than any loss we had documented"
    if ratio < 0.70:
        return "same direction; our gap is too wide, by no more than the Mexican loss"
    return "agrees; no more uneven than the bias analysis assumed"


def by_sex(s: pd.DataFrame, source: str, years: range | None = None, measure: str | None = None) -> tuple[float, float]:
    """Men and women of one source, summed over years."""
    t = s[s["id"] == source]
    if years is not None:
        t = t[t["period"].astype(str).isin([str(y) for y in years])]
    if measure is not None:
        t = t[t["measure"] == measure]
    return tuple(float(t.loc[t["sex"] == k, "value"].sum()) for k in ("men", "women"))


def share_error(s: pd.DataFrame, people: float) -> float:
    """Standard error of an ACS share of women: the published margins of B05008, scaled by the root of the population."""
    t = s[s["id"] == "b05008"].set_index(["sex", "measure"])["value"]
    m, f = t["men", "persons, weighted"], t["women", "persons, weighted"]
    cv = sqrt((t["men", "90% margin"] / Z90 / m) ** 2 + (t["women", "90% margin"] / Z90 / f) ** 2)
    w = share(m, f)
    return w * (1 - w) * cv * sqrt((m + f) / people)


def census_sex() -> dict[str, tuple[float, float]]:
    """Men and women listed by the census, 18 departments, from published tables."""
    t = pd.read_csv(PROJECT / "reports/emigrantes/emigrantes_sexo_edad.csv")
    t["n"] = t["2008-2012"] + t["2013-2018"]
    adult = t["edad"].isin(["18-29", "30-44", "45+"])

    def pair(d: pd.DataFrame, c: str = "n") -> tuple[float, float]:
        men, women = (float(d.loc[d["sexo"] == k, c].sum()) for k in ("hombre", "mujer"))
        return men, women

    p = pd.read_csv(PROJECT / "reports/probabilidades/cruce_1.csv")
    ages = tuple(float(p.loc[p["sex"] == k, "eventos"].sum()) for k in (1, 2))
    return {
        "all": pair(t),
        "18+": pair(t[adult]),
        "10-59": ages,
        "2008-2012": pair(t, "2008-2012"),
        "2013-2018": pair(t, "2013-2018"),
        "undated too": tuple(a + b for a, b in zip(pair(t), pair(t, "no_declarado"), strict=True)),
    }


def sex_table(s: pd.DataFrame) -> pd.DataFrame:
    """One row per outside source: its share of women, the recording ratio it implies, and what it does to 0.23."""
    c, full = census_sex(), range(2008, 2019)
    spouse_all = by_sex(s, "acs2018_spouse", measure="persons aged 10-59, weighted")
    spouse = by_sex(s, "acs2018_spouse", measure="living with spouse")
    returns = {k: by_sex(s, "iom_returns_sex", measure=f"returned from {k}") for k in ("United States", "Mexico")}
    group = {
        k: by_sex(s, "trac_group", measure=f"arrests (events), {k}") for k in ("other", "family_adult", "child_alone")
    }
    rows = [
        (
            "ACS 2018, entered 2008-2018, aged 10-59 (chosen after it was read)",
            by_sex(s, "acs2018_10_59", full),
            "10-59",
            True,
        ),
        ("ACS 2018, the same, all ages", by_sex(s, "acs2018_all", full), "all", True),
        ("ACS 2018, the same, aged 26-59", by_sex(s, "acs2018_26_59", full), "18+", True),
        ("ACS 2018, aged 10-59, without those living with a spouse", tuple(a - b for a, b in zip(spouse_all, spouse, strict=True)), "10-59", True),
        ("ACS 2018, entered 2008-2012, all ages", by_sex(s, "acs2018_all", range(2008, 2013)), "2008-2012", True),
        ("ACS 2018, entered 2013-2018, all ages", by_sex(s, "acs2018_all", range(2013, 2019)), "2013-2018", True),
        ("ACS 2019, entered 2008-2018, all ages", by_sex(s, "acs2019_all", full), "all", True),
        ("ACS 2017, entered 2008-2017, all ages", by_sex(s, "acs2017_all", range(2008, 2018)), "all", True),
        ("ACS 2018, entered any year", by_sex(s, "acs2018_stock"), "all", True),
        ("Border Patrol arrests, fiscal years 2008-2018", by_sex(s, "trac_year", full), "all", False),
        ("Border Patrol arrests, adults in families, 2008-2022", group["family_adult"], "18+", False),
        ("Border Patrol arrests, children alone, 2008-2022", group["child_alone"], "all", False),
        ("Border Patrol arrests, neither family nor child alone, 2008-2022", group["other"], "18+", False),
        ("Returned from the United States, 2017-2018", returns["United States"], "all", False),
        ("Returned from Mexico, 2017-2018", returns["Mexico"], "all", False),
        ("IOM survey 2016, people who send remittances", by_sex(s, "iom2016_sex"), "all", False),
    ]  # fmt: skip
    out = []
    for name, (m, f), base, acs in rows:
        w, wc = share(m, f), share(*c[base])
        r = recording_ratio(wc, w)
        se = share_error(s, m + f) if acs else float("nan")
        out.append(
            dict(source=name, men=m, women=f, women_share=w, lo=w - Z95 * se, hi=w + Z95 * se, census_group=base,
                 census_share=wc, recording_ratio=r, implied_or=OR / r, or_lo=OR_LO / r, or_hi=OR_HI / r,
                 reading=reading_sex(r) if acs else "beside the verdict: other people or events")
        )  # fmt: skip
    return pd.DataFrame(out)


def undercount_factors(s: pd.DataFrame) -> tuple[float, float]:
    """Factors on the US odds of a woman if the survey misses men and women as it misses Mexicans (Van Hook et al. 2021).

    First: the published averages. Second: those averages taken as the rate after 10 years or more, three times as high
    under 5 years (the authors' assumption) and twice as high from 5 to 9 (ours), with the 2018 mix of arrival years.
    """
    v = s[s["id"] == "vanhook"].set_index("sex")["value"]
    missed, recent = {k: v[k] / 100 for k in ("men", "women")}, float(v["both"])
    men, women = (np.array(x) for x in zip(*(by_sex(s, "acs2018_10_59", y) for y in YEARS_HERE), strict=True))
    times = np.array([2.0, recent])
    heavy = (women / (1 - times * missed["women"])).sum() / (men / (1 - times * missed["men"])).sum()
    return (1 - missed["men"]) / (1 - missed["women"]), float(heavy / (women.sum() / men.sum()))


def sensitivity(s: pd.DataFrame) -> pd.DataFrame:
    """Implied odds ratio by survey year and group, ages 10 to 59, as counted and with two undercounts of men."""
    factor = OR / odds(share(*census_sex()["10-59"]))
    average, heavy = undercount_factors(s)
    cells: dict[tuple[str, str], np.ndarray] = {}
    for who in ("everyone", "noncitizens"):
        for year in SURVEYS:
            i, k = f"acs{year}_{who}", "persons aged 10-59, "
            total, spouse = (np.array(by_sex(s, i, measure=k + m)) for m in ("total", "living with spouse"))
            cells[who, str(year)] = total
            cells[f"{who}, no spouse at home", str(year)] = total - spouse
    for who in dict.fromkeys(w for w, _ in cells):
        cells[who, "2016-2019 pooled"] = np.sum([cells[who, str(y)] for y in SURVEYS], axis=0)
    out = []
    for (who, year), (m, f) in cells.items():
        x = factor * f / m
        row = dict(group=who, survey=year, men=m, women=f, women_share=share(m, f), implied_or=x)
        out.append(row | dict(undercount_average=x * average, undercount_recent=x * heavy))
    return pd.DataFrame(out).sort_values(["group", "survey"], ignore_index=True)


def total_interval(row: pd.Series) -> tuple[float, float]:
    """Interval of the implied odds ratio with the survey's sampling error added (independent errors, log scale)."""
    study = (log(OR_HI) - log(OR_LO)) / (2 * Z95)
    w = row["women_share"]
    survey = (row["hi"] - row["lo"]) / (2 * Z95) / (w * (1 - w))
    half = Z95 * sqrt(study**2 + survey**2)
    return row["implied_or"] * exp(-half), row["implied_or"] * exp(half)


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    """Spearman's rank correlation (Pearson's on mid-ranks)."""
    a, b = rankdata(x), rankdata(y)
    if a.std() == 0 or b.std() == 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


def intervals(x: np.ndarray, y: np.ndarray) -> dict[str, float]:
    """Rank correlation with its two intervals."""
    if not (np.isfinite(x).all() and np.isfinite(y).all()):
        raise ValueError("a department has a missing value")
    r, n = spearman(x, y), len(x)
    half = Z95 * sqrt((1 + r**2 / 2) / (n - 3))
    rng = np.random.default_rng(SEED)
    pick = rng.integers(0, n, (DRAWS, n))
    a, b = (rankdata(v[pick], axis=1) - (n + 1) / 2 for v in (x, y))  # mid-ranks always average (n + 1) / 2
    with np.errstate(invalid="ignore"):  # a resample of one department repeated has no correlation
        boot = (a * b).sum(axis=1) / np.sqrt((a**2).sum(axis=1) * (b**2).sum(axis=1))
    lo, hi = np.nanpercentile(boot, [2.5, 97.5])
    z = atanh(min(max(r, -0.999999), 0.999999))
    return dict(rho=r, boot_lo=float(lo), boot_hi=float(hi), bw_lo=tanh(z - half), bw_hi=tanh(z + half), n=n)


def reading_rank(r: dict[str, float]) -> str:
    """The words fixed in RULE.md."""
    if not np.isfinite([r["rho"], r["boot_lo"], r["bw_lo"]]).all():
        raise ValueError("no reading without a rank correlation and its intervals")
    if r["rho"] < 0:
        return "disagrees"
    if min(r["boot_lo"], r["bw_lo"]) <= 0:
        return "no agreement shown"
    return "ranks alike" if r["rho"] >= 0.6 else "ranks loosely alike"


def departments(s: pd.DataFrame) -> pd.DataFrame:
    """The study's outcome and every outside count, for the 18 development departments."""
    d = pd.read_csv(PROJECT / "data/derived/dataset_dev.csv")
    if set(d["departamento"]) & SET_ASIDE:
        raise ValueError("a department set aside is in the study's file")
    g = d.groupby("departamento")[
        ["hogares", "hogares_emig_2008_2018", "emigrantes_2008_2018", "a1__poblacion_total"]
    ].sum()
    g.columns = ["households", "emigrant_households", "emigrants", "people2002"]
    t = s[s["area"].str.match(r"^\d+ ")].copy()
    t["code"] = t["area"].str.split(" ").str[0].astype(int)
    wide = t.pivot(index="code", columns="id", values="value")
    out = g.join(wide.loc[~wide.index.isin(SET_ASIDE)], how="left", validate="one_to_one")
    if out.isna().any(axis=None):
        raise ValueError(f"a department is missing from: {', '.join(out.columns[out.isna().any()])}")
    return out


SOURCES = {
    "returns_us_2017": "Returned from the United States, 2017",
    "returns_all_2018": "Returned from the United States and Mexico, 2018",
    "returns_all_2024": "Returned from the United States and Mexico, 2024 (second-hand copy)",
    "senders_2016": "IOM survey 2016, people abroad who send remittances",
    "remittances_2016": "IOM survey 2016, dollars received",
}


def rank_table(d: pd.DataFrame) -> pd.DataFrame:
    """Rank correlation of each source with the study: two rates and a number, with and without the capital."""
    out = []
    for group, t in (("18 departments", d), ("without the capital's", d.drop(index=1))):
        for key, name in SOURCES.items():
            pairs = {
                "rate per household": (t["emigrant_households"] / t["households"], t[key] / t["households"]),
                "rate per person of 2002": (t["emigrants"] / t["people2002"], t[key] / t["people2002"]),
                "number": (t["emigrants"], t[key]),
            }
            for version, (x, y) in pairs.items():
                r = intervals(x.to_numpy(float), y.to_numpy(float))
                out.append(dict(source=name, group=group, version=version, **r, reading=reading_rank(r)))
    return pd.DataFrame(out)


def cross_checks(d: pd.DataFrame) -> dict[str, float]:
    """Show which source stands apart: rates per household, computed after the results and not in RULE.md."""
    past = (
        pd.read_csv(PROJECT / "data/derived/dataset_dev.csv")
        .groupby("departamento")["emig_previa_1992_2002_pct"]
        .first()
    )
    r17, senders = d["returns_us_2017"] / d["households"], d["senders_2016"] / d["households"]
    return {
        "survey senders against returns of 2017": spearman(senders, r17),
        "survey senders against emigration 1992-2002": spearman(senders, past),
        "census share against emigration 1992-2002": spearman(d["emigrant_households"] / d["households"], past),
        "returns of 2017 against emigration 1992-2002": spearman(r17, past),
    }


def men_needed(census_share: float, men: float, women: float) -> float:
    """How many true men per man counted the US survey would need for the census mix to be right."""
    return women / odds(census_share) / men


def report(s: pd.DataFrame) -> dict[str, float]:
    """Every other number the README states."""
    c, full = census_sex(), range(2008, 2019)
    m, w = by_sex(s, "acs2018_10_59", full)
    t = sex_table(s)
    lo, hi = total_interval(t.iloc[0])
    dated: dict[str, int] = defaultdict(int)
    with (PROJECT / "reports/emigrantes/emigrantes_departamento_anio.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            dated[r["anio"]] += int(r["emigrantes"])
    listed = sum(dated[str(y)] for y in full)  # already published for all 22
    am, aw = by_sex(s, "acs2018_all", full)
    um, uw = by_sex(s, "trac_year", range(2017, 2019))
    rm, rw = by_sex(s, "iom_returns_sex", measure="returned from United States")
    n = by_sex(s, "acs2018_n", full)
    return {
        "census share, 18 departments, all ages": share(*c["all"]),
        "census share, 10-59, 2008-2017": share(*c["10-59"]),
        "census share, with the undated": share(*c["undated too"]),
        "recording ratio with the undated": recording_ratio(share(*c["undated too"]), share(am, aw)),
        "implied OR, verdict row, low, both errors": lo,
        "implied OR, verdict row, high, both errors": hi,
        "men per woman, verdict row": m / w,
        "men per woman, census 10-59": c["10-59"][0] / c["10-59"][1],
        "ACS people interviewed, entered 2008-2018": sum(n),
        "true men per man counted for the census mix to hold": men_needed(share(*c["10-59"]), m, w),
        "implied OR over the US odds of a woman": OR / odds(share(*c["10-59"])),
        "census listed 2008-2018, 22 departments": listed,
        "men listed per 100 in the US": 100 * listed * (1 - share(*c["all"])) / am,
        "women listed per 100 in the US": 100 * listed * share(*c["all"]) / aw,
        "arrested 2017-2018, share women": share(um, uw),
        "arrested minus returned 2017-2018, share women": share(um - rm, uw - rw),
    }


def main() -> None:
    """Compute everything and write the two result tables."""
    s = read_sources()
    d = departments(s)
    sex, ranks = sex_table(s), rank_table(d)
    sex.round(4).to_csv(HERE / "sex.csv", index=False, lineterminator="\n")
    sense = sensitivity(s)
    sense.round(4).to_csv(HERE / "sensitivity.csv", index=False, lineterminator="\n")
    ranks.round(3).to_csv(HERE / "departments.csv", index=False, lineterminator="\n")
    pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 70, "display.max_rows", 99)
    sys.stdout.write(f"{sex.round(3).to_string()}\n\n{ranks.round(2).to_string()}\n\n")
    sys.stdout.write(f"{sense.round(3).to_string()}\nundercount factors {undercount_factors(s)}\n")
    for k, v in (report(s) | cross_checks(d)).items():
        sys.stdout.write(f"{k}: {v:,.3f}\n")


if __name__ == "__main__":
    main()
