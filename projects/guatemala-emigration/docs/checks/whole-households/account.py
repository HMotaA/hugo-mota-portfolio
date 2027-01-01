"""Can households that left whole explain why the census lists so few women? Rule: RULE.md. Outside: sources.csv.

Methods: demographic accounting by sex; Monte Carlo draws of sampling error and of stated ranges (seed 20261226);
Spearman's rank correlation. Totals are people aged 10 to 59 who left since 2008 and lived in the United States in 2018,
all 22 departments.

Run from the project folder: .venv/bin/python docs/checks/whole-households/account.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import importlib.util

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
_spec = importlib.util.spec_from_file_location("external", PROJECT / "docs/checks/external-validation/validate.py")
ext = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ext)

SEED, DRAWS = 20261226, 10_000
SEXES = ("men", "women")
LISTED, NO_YEAR, NOT_DESCRIBED = 242_203, 12_368, 58_866  # docs/data-decisions.md, D-09: all 22 departments, since 2002
US_SHARE = (991_516 / 1_118_115, 0.971)  # share of emigrants in the United States: docs/checks/undercount/README.md
UNKNOWN_SEX = (0.207, 0.37)  # assumed range of women among people declared but not described: RULE.md, amendment 2
LAST_UNDER_6 = 2012  # a child under 6 in 2018 cannot have been born before an entry this year or earlier
SURVEY_YEAR, BEFORE_FAMILIES = 2018, 2013  # few families were arrested up to fiscal year 2013
GIRLS = 0.5  # assumed share of girls among children under 15 who left in whole households
LOW_END, HIGH = 0.38, 0.9  # RULE.md: low end of the survey's share; share of draws that settles a verdict
SURVEYS = ("as counted", "average undercount", "newcomers missed more")
BASES = ("everyone declared", "dated only")
POOLED, AVERAGE = "2016-2019 pooled, size of 2018", "2016-2019, plain average"  # RULE.md, amendment 3
SIZE_SEED, SAME_ARRIVALS = 20261231, range(2008, 2018)  # RULE.md, amendment 4: entry years two surveys cover in full
SIZE_2018, SIZE_2019 = "size of 2018, with its error", "size of the 2019 survey"


def read() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read this folder's figures and those of the external check."""
    return pd.read_csv(HERE / "sources.csv", dtype={"period": str}), ext.read_sources()


def pick(s: pd.DataFrame, i: str, sex: str, measure: str | None = None) -> pd.DataFrame:
    """Rows of one source and sex, optionally with a measure that contains a text."""
    t = s[(s["id"] == i) & (s["sex"] == sex)]
    return t if measure is None else t[t["measure"].str.contains(measure, regex=False)]


def child_before(t: pd.DataFrame) -> float:
    """Count people whose own children can have been born before entry: not only under 6 with entry by 2012."""
    late = t["measure"].str.startswith("under 6 only") & (t["period"].astype(int) <= LAST_UNDER_6)
    return float(t.loc[~late & ~t["measure"].str.startswith("no own child"), "value"].sum())


def came_with_family(s: pd.DataFrame, e: pd.DataFrame) -> dict[str, float]:
    """Share of arrested Guatemalan children who came with a family, not alone, fiscal years 2008 to 2018, by sex."""
    f = s[s["id"] == "trac_family_year"]
    f = f[f["period"].astype(int) <= SURVEY_YEAR].groupby("measure")["value"].sum()
    out = {}
    for sex in SEXES:
        n = {}
        for g in ("family_child", "child_alone"):
            m, w = ext.by_sex(e, "trac_group", measure=f"arrests (events), {g}")
            n[g] = (
                f[g] * (w if sex == "women" else m) / (m + w)
            )  # each group's mix by sex is known only for all years together
        out[sex] = n["family_child"] / sum(n.values())
    return out


def families(s: pd.DataFrame, e: pd.DataFrame) -> pd.DataFrame:
    """Count people by living arrangement: all of them, and those who can have formed that family before leaving."""
    came, rows = came_with_family(s, e), []
    for sex in SEXES:
        spouses = float(pick(s, "wives", sex, "spouse present, total")["value"].sum())
        m = pick(s, "married_since_2008", sex)
        after = m[m["measure"].str.contains("after entry")]
        by_entry = spouses - after["value"].sum()
        rows.append((sex, "lives with a spouse", spouses, by_entry + child_before(after)))
        if sex == "women":
            alone, parent = pick(s, "mothers_no_spouse", sex), 0.0
            partner = pick(s, "partnered_reference", sex, "no own child")["value"].sum()
        else:
            alone, parent = pick(s, "fathers_no_partner", sex), pick(s, "subfamily", sex)["value"].sum()
            partner = pick(s, "partnered_reference", sex)["value"].sum()
        rows.append(
            (sex, "no spouse, lives with an own child", alone["value"].sum() + parent, child_before(alone) + parent)
        )
        partner += pick(s, "relation", sex, "unmarried partner")["value"].sum()
        rows.append((sex, "unmarried partner", partner, partner * by_entry / spouses))
        young = (
            pick(s, "minors", sex, "lives with a parent")["value"].sum() + pick(s, "adult_children", sex)["value"].sum()
        )
        if sex == "women":
            young -= pick(s, "overlap", sex, "child of the reference person, own child")["value"].sum()
        rows.append((sex, "son or daughter living with a parent", young, young * came[sex]))
        elder = pick(s, "relation", sex, "father or mother")["value"].sum()
        if sex == "women":
            elder -= pick(s, "overlap", sex, "father or mother")["value"].sum()
        rows.append((sex, "lives with a grown son or daughter", elder, elder))
        total = dict(zip(SEXES, ext.by_sex(e, "acs2018_10_59", range(2008, 2019)), strict=True))[sex]
        rest = total - sum(r[2] for r in rows if r[0] == sex)
        rows.append((sex, "none of these", rest, 0.0))
    return pd.DataFrame(rows, columns=["sex", "lives", "most", "middle"]).astype({"most": float, "middle": float})


def listed() -> dict[str, float]:
    """Count people the census lists, aged 10 to 59, left 2008-2018, 22 departments; women's shares from the 18."""
    years = (
        pd.read_csv(PROJECT / "reports/emigrantes/emigrantes_departamento_anio.csv").groupby("anio")["emigrantes"].sum()
    )
    dated = float(years[[str(y) for y in range(2008, 2019)]].sum())
    c = ext.census_sex()
    t = pd.read_csv(PROJECT / "reports/emigrantes/emigrantes_sexo_edad.csv").groupby("sexo")["no_declarado"].sum()
    here = pd.read_csv(PROJECT / "reports/emigrantes/emigrantes_departamento_anio.csv")
    here = here[~here["departamento"].isin(ext.SET_ASIDE) & here["anio"].isin([str(y) for y in range(2008, 2018)])]
    ages = sum(c["10-59"]) / here["emigrantes"].sum()
    since = dated / (LISTED - NO_YEAR)  # undated and undescribed people are spread over the years like dated ones
    return dict(dated=dated * ages, women=ext.share(*c["10-59"]), undated=NO_YEAR * since * ages,
                undated_women=t["mujer"] / t.sum(), undescribed=NOT_DESCRIBED * since * ages)  # fmt: skip


def undercount(e: pd.DataFrame) -> dict[str, dict[str, float]]:
    """Give what one counted person stands for, by sex, under the three readings of the survey."""
    v = e[e["id"] == "vanhook"].set_index("sex")["value"]
    out = {"as counted": dict.fromkeys(SEXES, 1.0), "average undercount": {k: 1 / (1 - v[k] / 100) for k in SEXES}}
    n = {
        k: np.array(x)
        for k, x in zip(
            SEXES, zip(*(ext.by_sex(e, "acs2018_10_59", y) for y in ext.YEARS_HERE), strict=True), strict=True
        )
    }
    times = np.array([2.0, float(v["both"])])  # as in the external check: twice from 5 to 9 years, three times under 5
    out["newcomers missed more"] = {k: float((n[k] / (1 - times * v[k] / 100)).sum() / n[k].sum()) for k in SEXES}
    return out


def four_years(e: pd.DataFrame) -> dict[str, np.ndarray]:
    """Add the survey years 2016 to 2019: people living with a spouse and people without one, by sex."""
    out = {x: np.zeros(2) for x in SEXES}
    for year in ext.SURVEYS:
        total, spouse = (
            ext.by_sex(e, f"acs{year}_everyone", measure=f"persons aged 10-59, {k}")
            for k in ("total", "living with spouse")
        )
        for i, x in enumerate(SEXES):
            out[x] += spouse[i], total[i] - spouse[i]
    return out


def pool(x: np.ndarray, most: np.ndarray, per: float, counts: np.ndarray, scale: float) -> np.ndarray:
    """Turn 2018 draws of living arrangements into draws of the four years, with the same random numbers.

    Column 0 lives with a spouse; the others keep the 2018 mix among themselves. Each of the two groups gets its count
    of the four years times `scale`, and the error of a survey of the four years together.
    """
    rest = x[:, 1:].sum(axis=1)
    old = most[0], most[1:].sum()
    new = [
        scale * np.clip(c + (v - m) / np.sqrt(per * m) * np.sqrt(per * c), 0, None)
        for v, m, c in zip((x[:, 0], rest), old, counts, strict=True)
    ]
    return np.column_stack([new[0], x[:, 1:] * (new[1] / rest)[:, None]])


def draws(
    s: pd.DataFrame, e: pd.DataFrame, survey: str, base: str, n: int = DRAWS, years: str = "2018"
) -> dict[str, np.ndarray]:
    """Survey, census and supply in each draw, by sex, in people living in the United States."""
    four = four_years(e)
    size = sum(ext.by_sex(e, "acs2018_everyone", measure="persons aged 10-59, total"))
    scale = {POOLED: size / sum(v.sum() for v in four.values()), AVERAGE: 1 / len(ext.SURVEYS), "2018": None}[years]
    rng = np.random.default_rng(SEED)
    f, k, c, d = families(s, e), undercount(e)[survey], listed(), {}
    b = e[e["id"] == "b05008"].set_index(["sex", "measure"])["value"]
    for sex in SEXES:
        t = f[f["sex"] == sex]
        per = (b[sex, "90% margin"] / ext.Z90) ** 2 / b[
            sex, "persons, weighted"
        ]  # variance per person of a published table
        x = np.clip(t["most"].to_numpy() + rng.normal(size=(n, len(t))) * np.sqrt(per * t["most"].to_numpy()), 0, None)
        if scale is not None:
            x = pool(x, t["most"].to_numpy(), per, four[sex], scale)
        d["abroad", sex] = x.sum(axis=1) * k[sex]
        d["most", sex] = x[:, :-1].sum(axis=1) * k[sex]
        d["middle", sex] = (x * (t["middle"] / t["most"]).to_numpy()).sum(axis=1) * k[sex]
    in_us = rng.uniform(*US_SHARE, n)
    w = c["dated"] * c["women"] * np.ones(n)
    total = c["dated"] * np.ones(n)
    if base == "everyone declared":
        w = w + c["undated"] * c["undated_women"] + c["undescribed"] * rng.uniform(*UNKNOWN_SEX, n)
        total = total + c["undated"] + c["undescribed"]
    d["listed", "women"], d["listed", "men"] = w * in_us, (total - w) * in_us
    return d


def share(d: dict, *parts: str) -> np.ndarray:
    """Women's share of the sum of the parts."""
    w, m = (sum(d[p, x] for p in parts) for x in ("women", "men"))
    return w / (w + m)


def try_whole(d: dict) -> dict[str, float]:
    """Run the rule's test of left whole, with the numbers a reader needs."""
    gap = {x: d["abroad", x] - d["listed", x] for x in SEXES}
    target, mid = share(d, "abroad"), share(d, "listed", "middle")
    mx = share(d, "listed", "most")
    fits = d["middle", "men"] <= gap["men"]
    out = {f"abroad_{x}": np.median(d["abroad", x]) for x in SEXES}
    out |= {f"listed_{x}": np.median(d["listed", x]) for x in SEXES}
    out |= {f"gap_{x}": np.median(gap[x]) for x in SEXES}
    for name, v in (("target", target), ("share_listed", share(d, "listed")), ("share_middle", mid), ("share_most", mx),
                    ("needed_among_missing", gap["women"] / (gap["women"] + gap["men"]))):  # fmt: skip
        out[name], out[f"{name}_lo"], out[f"{name}_hi"] = np.percentile(v, [50, 2.5, 97.5])
    out |= dict(p_middle_reaches=np.mean((mid >= target) & fits), p_middle_reaches_share=np.mean(mid >= target),
                p_middle_reaches_38=np.mean((mid >= LOW_END) & fits), p_most_reaches=np.mean(mx >= target),
                p_most_covers_women=np.mean(d["most", "women"] >= gap["women"]),
                p_middle_covers_women=np.mean(d["middle", "women"] >= gap["women"]),
                women_left_after_middle=np.median(gap["women"] - d["middle", "women"]))  # fmt: skip
    return out


def verdict(table: pd.DataFrame) -> str:
    """Give the rule's words, over all survey readings and bases."""
    if (table["p_middle_reaches"] >= HIGH).all():
        return "enough alone"
    if (table["p_most_reaches"] <= 1 - HIGH).all():
        return "not enough alone"
    return "cannot tell"


def mix_check(s: pd.DataFrame, target: float, start: float) -> dict[str, float]:
    """Give the share that must have left whole at the Mexican mix, and women's share at the Mexican size."""
    x = pick(s, "mexico_mix", "women", "left whole")["value"].item() / 100
    size = pick(s, "mexico_mix", "both", "percent of migrants, left whole")["value"].item() / 100
    young = {
        k: pick(s, "mexico_mix", "both", f"percent aged under 15, {k}")["value"].item() / 100
        for k in ("left whole", "all")
    }
    old = (x - GIRLS * young["left whole"]) / (1 - young["left whole"])  # women among those aged 15 or more
    return dict(
        needed=(target - start) / (x - start),
        at_mexican_size=start * (1 - size) + x * size,
        mexico=size,
        needed_15=(target - start) / (old - start),
        women_15=old,
        mexico_15=size * (1 - young["left whole"]) / (1 - young["all"]),
    )


def timing(e: pd.DataFrame) -> pd.DataFrame:
    """Compute the recording ratio of women to men by period of entry, all ages, with the survey's sampling error."""
    c, out = ext.census_sex(), []
    for name, y in (("2008-2012", range(2008, 2013)), ("2013-2018", range(2013, 2019))):
        m, w = ext.by_sex(e, "acs2018_all", y)
        p, q = ext.share(m, w), ext.share(*c[name])
        se = ext.share_error(e, m + w) / (p * (1 - p))
        r = ext.recording_ratio(q, p)
        out.append(
            dict(
                period=name,
                us_women=p,
                census_women=q,
                ratio=r,
                lo=r * np.exp(-1.96 * se),
                hi=r * np.exp(1.96 * se),
                se=se,
            )
        )
    return pd.DataFrame(out)


def reasons(s: pd.DataFrame, e: pd.DataFrame, years: str = "2018") -> pd.DataFrame:
    """Compute how far each reason could move women's share, alone, from everyone declared; central values, no draws."""
    d = {k: float(np.median(v)) for k, v in draws(s, e, "as counted", "everyone declared", years=years).items()}
    m, w = d["listed", "men"], d["listed", "women"]
    start, target, c = w / (m + w), float(ext.share(d["abroad", "men"], d["abroad", "women"])), listed()
    u, mid_us = undercount(e), sum(US_SHARE) / 2
    un = c["undescribed"] * mid_us
    here = w - un * sum(UNKNOWN_SEX) / 2  # listed women without the undescribed
    x = s[s["id"] == "mexico_mix"].set_index("measure")["value"] / 100
    both = x["percent of migrants, misreported"], x["percent women, misreported"]
    lowered = {k: ext.share(*(d["abroad", y] * v[y] for y in SEXES)) for k, v in u.items()}
    rows = [
        ("left whole, most", ext.share(m + d["most", "men"], w + d["most", "women"])),
        ("left whole, middle", ext.share(m + d["middle", "men"], w + d["middle", "women"])),
        ("left whole, as many and as mixed as from Mexico", mix_check(s, target, start)["at_mexican_size"]),
        ("not reported by a household still there, Mexican size and mix", start * (1 - both[0]) + both[1] * both[0]),
        ("declared but not described, if all were women", (here + un) / (m + w)),
        ("survey misses men, average", start + target - lowered["average undercount"]),
        ("survey misses men, newcomers more", start + target - lowered["newcomers missed more"]),
        ("other destinations, if no listed woman went there", start / US_SHARE[0]),
        ("22 departments instead of 18", start + 0.225 - ext.share(*ext.census_sex()["undated too"])),
    ]  # fmt: skip
    t = pd.DataFrame(rows, columns=["reason", "women_share"])
    t["moves_points"] = 100 * (t["women_share"] - start)
    t["of_distance"] = (t["women_share"] - start) / (target - start)
    return t


def dwellings(s: pd.DataFrame) -> dict[str, float]:
    """Empty dwellings: excess over the share of 2002, and rank correlation with emigration over the 18 departments."""
    t = s[s["id"] == "dwellings"].pivot_table(index="period", columns="measure", values="value")
    rate = t["empty or of temporary use"] / t["private dwellings"]
    d = s[s["id"] == "dwellings_department"]
    code = d["measure"].str.extract(r"department (\d+)")[0].astype(int)
    d = d.assign(code=code, kind=d["measure"].str.split(",").str[0]).pivot(index="code", columns="kind", values="value")
    g = (
        pd.read_csv(PROJECT / "data/derived/dataset_dev.csv")
        .groupby("departamento")[["hogares", "hogares_emig_2008_2018"]]
        .sum()
    )
    g = g.join(d, how="left", validate="one_to_one")
    r = ext.intervals(
        (g["hogares_emig_2008_2018"] / g["hogares"]).to_numpy(),
        (g["empty dwellings"] / g["private dwellings"]).to_numpy(),
    )
    return (
        dict(
            rate_2002=rate["2002"],
            rate_2018=rate["2018"],
            excess=(rate["2018"] - rate["2002"]) * t.loc["2018", "private dwellings"],
        )
        | r
    )


def arrests(s: pd.DataFrame, e: pd.DataFrame) -> dict[str, float]:
    """Compare women and girls arrested in families with all arrested: fiscal years 2014 and 2016-2018, and before."""
    f = s[s["id"] == "trac_family_year"].assign(y=lambda t: t["period"].astype(int))
    years = [2014, 2016, 2017, 2018]  # families of 2015 have no adults in this table
    n = f[f["y"].isin(years)].groupby("measure")["value"].sum()
    part = sum(
        n[g] * ext.share(*ext.by_sex(e, "trac_group", measure=f"arrests (events), {g}"))
        for g in ("family_adult", "family_child")
    )
    early = f[(f["y"] <= BEFORE_FAMILIES) & (f["measure"] == "family_child")]["value"].sum()
    return dict(women_in_families=part / ext.by_sex(e, "trac_year", years)[1], early_children=early,
                late_children=f[f["y"].between(2014, 2018) & (f["measure"] == "family_child")]["value"].sum(),
                early_most=2 * early / ext.by_sex(e, "trac_year", range(2008, 2014))[1])  # fmt: skip


def pooled_tables(s: pd.DataFrame, e: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Repeat the test and the table of reasons with the four survey years: RULE.md, amendment 3."""
    rows = [
        dict(years=y, survey=v, base=b) | try_whole(draws(s, e, v, b, years=y))
        for y in (POOLED, AVERAGE)
        for b in BASES
        for v in SURVEYS
    ]
    return pd.DataFrame(rows), reasons(s, e, POOLED)


def same_arrivals(e: pd.DataFrame) -> pd.DataFrame:
    """Count people of all ages who entered from 2008 to 2017, in each survey that can have them all."""
    rows = [(y, *ext.by_sex(e, f"acs{y}_all", SAME_ARRIVALS)) for y in ext.SURVEYS if f"acs{y}_all" in set(e["id"])]
    t = pd.DataFrame(rows, columns=["survey", "men", "women"])
    return t.assign(both=t["men"] + t["women"], women_share=ext.share(t["men"], t["women"]))


def sizes(e: pd.DataFrame) -> dict[str, tuple[float, float]]:
    """Give the mean and standard error of each size of the survey tried: RULE.md, amendment 4."""
    b = e[e["id"] == "b05008"].set_index(["sex", "measure"])["value"]
    people = dict(zip(SEXES, ext.by_sex(e, "acs2018_everyone", measure="persons aged 10-59, total"), strict=True))
    size = sum(people.values())
    per = sum((b[x, "90% margin"] / ext.Z90) ** 2 / b[x, "persons, weighted"] * people[x] for x in SEXES) / size
    both = same_arrivals(e).set_index("survey")["both"]
    other = size * both[2019] / both[2018]
    return {SIZE_2018: (size, float(np.sqrt(per * size))), SIZE_2019: (other, float(np.sqrt(per * other)))}


def resize(d: dict[str, np.ndarray], missed: dict[str, float], mean: float, error: float) -> dict[str, np.ndarray]:
    """Give each draw a drawn number of people in the survey, before the undercount; its mix stays."""
    counted = sum(d["abroad", x] / missed[x] for x in SEXES)
    times = np.random.default_rng(SIZE_SEED).normal(mean, error, len(counted)) / counted
    return {k: v if k[0] == "listed" else v * times for k, v in d.items()}


def size_table(s: pd.DataFrame, e: pd.DataFrame) -> pd.DataFrame:
    """Repeat the pooled test with the error of the survey's size, and with the size of the 2019 survey."""
    rows = []
    for name, (mean, error) in sizes(e).items():
        for b in BASES:
            for v in SURVEYS:
                d = resize(draws(s, e, v, b, years=POOLED), undercount(e)[v], mean, error)
                row = dict(size=name, people=round(mean), error=round(error), survey=v, base=b)
                for x in SEXES:
                    q = np.percentile(d["abroad", x] - d["listed", x], [50, 2.5, 97.5])
                    row |= dict(zip((f"gap_{x}", f"gap_{x}_lo", f"gap_{x}_hi"), q, strict=True))
                whole = try_whole(d)
                keep = [k for k in whole if k.startswith(("needed", "p_middle_reaches", "p_most_reaches"))]
                rows.append(row | {k: whole[k] for k in keep})
    return pd.DataFrame(rows)


def say(*parts: object) -> None:
    """Write the parts, one per line."""
    sys.stdout.write("\n".join(str(p) for p in parts) + "\n")


def main() -> None:
    """Write the tables and print the numbers of README.md."""
    s, e = read()
    f = families(s, e)
    f.round(0).to_csv(HERE / "families.csv", index=False)
    t = pd.DataFrame([dict(survey=v, base=b) | try_whole(draws(s, e, v, b)) for b in BASES for v in SURVEYS])
    t.round(4).to_csv(HERE / "account.csv", index=False)
    r = reasons(s, e)
    r.round(4).to_csv(HERE / "reasons.csv", index=False)
    timing(e).round(4).to_csv(HERE / "timing.csv", index=False)
    pd.set_option("display.width", 250)
    say(
        f.round(0).to_string(),
        f.groupby("sex")[["most", "middle"]].sum(),
        listed(),
        undercount(e),
        came_with_family(s, e),
    )
    say(t.round(3).T.to_string(), verdict(t), r.round(3).to_string(), timing(e).round(3).to_string())
    for _, x in t.iterrows():
        say(x["survey"], x["base"], {k: round(v, 3) for k, v in mix_check(s, x["target"], x["share_listed"]).items()})
    say(dwellings(s), arrests(s, e))
    p, q = pooled_tables(s, e)
    p.round(4).to_csv(HERE / "pooled.csv", index=False)
    q.round(4).to_csv(HERE / "pooled_reasons.csv", index=False)
    say(p.round(3).T.to_string(), q.round(3).to_string())
    for y, x in p.groupby("years", sort=False):
        say(y, verdict(x), *(mix_check(s, r["target"], r["share_listed"]) for _, r in x.iterrows()))
    z, same = size_table(s, e), same_arrivals(e)
    z.round(4).to_csv(HERE / "size.csv", index=False)
    same.round(4).to_csv(HERE / "same_arrivals.csv", index=False)
    say(z.round(3).T.to_string(), same.round(4).to_string(), *(f"{k}: {verdict(x)}" for k, x in z.groupby("size")))


if __name__ == "__main__":
    main()
