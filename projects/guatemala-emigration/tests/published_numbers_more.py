"""The list behind tests/test_published_numbers_more.py: the result pages outside the verdicts, sentence by sentence.

Same form as tests/published_numbers.py, whose readers it uses: the page, the sentence with a blank for each number, and
one cell per blank. Never change a number here to make the test pass.
"""

import json
import math
import re

import numpy as np
import pandas as pd
from published_numbers import (
    AFTER,
    BY_A_PERSON,
    FINER,
    GAINS,
    GAP_NEEDED,
    GRAPH,
    JACK2,
    LATER,
    MDE,
    NOT_INPUTS,
    ODDS,
    OUTSIDE,
    PART2,
    PREDICTION,
    READ,
    READ_TOO,
    RETURNED,
    ROOT,
    ROUGH,
    TEST,
    UNSETTLED_89,
    UNSETTLED_TOO,
    Cell,
    calc,
    cell,
    data,
    found,
    gain,
    graph_row,
    key,
    largest_shift,
    rows,
    survey,
    table,
    urban_sd,
    whole,
)
from published_numbers import AGAIN as NEW_GRAPH
from published_numbers import WOMEN as CENSUS_2002

ENTRIES: list[tuple[str, str, tuple[Cell, ...]]] = []


def say(page: str, sentence: str, *cells: Cell | tuple[Cell, ...]) -> None:
    """Add one sentence of a page; a group of cells (an estimate with its interval) counts as that many blanks."""
    flat = [c for group in cells for c in (group if isinstance(group, tuple) else (group,))]
    ENTRIES.append((page, sentence, tuple(flat)))


def group(path: str, columns: str, places: int, x: float = 1, sign: bool = False, **where: object) -> tuple[Cell, ...]:
    """Several values of one row, by their columns separated by spaces."""
    return tuple(cell(path, c, places, x, sign, **where) for c in columns.split())


def keys(path: str, names: str, places: int = 0, x: float = 1) -> tuple[Cell, ...]:
    """Several values of a JSON file, by their keys separated by '; '."""
    return tuple(key(path, n, places, x) for n in names.split("; "))


# ---------------------------------------------------------------- Part 3, types of municipality
MUNIS = "docs/results-part3-municipios.md"
KINDS, FIT = "reports/tipos_municipios", "docs/checks/fit-audit"
BEST, REFITS, LEAN = (
    f"{FIT}/two_types_best.json",
    "docs/checks/types-stability/two_types.json",
    "docs/checks/part3-lean",
)
FULL, SHARES, SEEDS = f"{KINDS}/full_cov_cuotas.csv", f"{KINDS}/cuotas.csv", "reports/semillas/ari.csv"
STREAMS, MAP = "docs/checks/replication-2/types_seeds.csv", "reports/gap_map.csv"
MARKS, REMIT = "reports/gap_map_resumen.json", "reports/remesas/remesas_municipio.csv"
NATION, GOODS = "reports/remesas/resumen.json", "reports/tipos_hogares/bienes.csv"


def first_gain() -> float:
    """What a second type adds to the fit; the rule asks for less than a tenth of it."""
    t = table(f"{KINDS}/full_cov.csv").set_index("k")["bic_diag"]
    return t[1] - t[2]


def of_fit(path: str, name: str, pattern: str, places: int) -> Cell:
    """One number from the note that the fit audit wrote about one fit."""
    return found(path, rf"(?m)^{name},.*{pattern}", places)


def seeds(k: int, best: str) -> Cell:
    """The lowest or the highest median agreement over the three more seed streams."""
    return calc(getattr(rows(SEEDS, k=k)["ari_mediana"], best), 2)


def maya_with_language() -> float:
    """Correlation, over the development municipalities, of the Maya share with the Mayan-language share of 2002."""
    t = table("data/derived/dataset_dev.csv")
    return (t["a2__pert_maya"] / t["a2__poblacion_total"]).corr(t["a2__idioma_maya"] / t["a2__idioma_total_3mas"])


def log_units() -> float:
    """How much higher the better two-type split scores, in log-likelihood units."""
    t = rows(f"{FIT}/fits.csv", fit_id="GMM-diag-k2").iloc[0]
    return t["criterion_best"] - t["criterion_published"]


def rate_before(**where: object) -> Cell:
    """Mean earlier emigration of a type; one mean is an exact half (6.505), which the page cut to 6.50."""
    return calc(lambda: rows(SHARES, **where)["emig_previa_media"].iloc[0] - 1e-6, 2)


RATIO_BEST = group(f"{FIT}/two_types_ratio.csv", "estimado ic_inf ic_sup", 2)
say(
    MUNIS,
    "exists, {} log-likelihood units higher, with {} and {} municipalities.",
    calc(log_units),
    keys(BEST, "diag_best/sizes/0; diag_best/sizes/1"),
)
say(
    MUNIS,
    "agrees little with the published one (adjusted Rand index {}).",
    calc(lambda: data(BEST)["agreement_ari"]["diag_published / diag_best"], 2),
)
say(
    MUNIS,
    "returns in resamples less often (median {}, under the bar of 0.8)",
    cell(f"{LEAN}/proof.csv", "here", 2, sentence="S4", number="median agreement, better split"),
)
say(
    MUNIS,
    "**Emigration afterwards:** {}% and {}% of households.",
    keys(BEST, "diag_best/share_with_emigrant_pct/0; diag_best/share_with_emigrant_pct/1", 2),
)
say(MUNIS, "the ratio is {} (95% CI {} to {}), so the data still cannot rule out no gap.", RATIO_BEST)
say(
    MUNIS,
    "almost the published one (index {}).",
    of_fit(f"{FIT}/fits.csv", "GMM-diag-k2", r"every variance over 0\.01: -[\d.]+, agreement ([\d.]+);", 2),
)
for k in range(2, 9):
    here = group(f"{KINDS}/seleccion_k.csv", "ganancia", 1, k=k) + group(
        f"{KINDS}/seleccion_k.csv", "ari_mediana", 2, k=k
    )
    passes = ("yes" if k > 6 else "no"), ("**{}** | **yes**" if k == 2 else "{} | no")
    say(
        MUNIS,
        f"| {k} | {{}} | {passes[0]} | {passes[1]} | {{}} | yes |",
        here,
        cell(f"{KINDS}/seleccion_k.csv", "tamano_min", 0, k=k),
    )
say(MUNIS, "Passes BIC test (gain < {})", calc(lambda: first_gain() / 10, 1))
say(MUNIS, "gain from 1 to 2 types ({}), which is {}.", calc(first_gain, 1), calc(lambda: first_gain() / 10, 1))
say(
    MUNIS,
    "resampling test (median {}) and are both large ({} and {} municipalities)",
    cell(f"{KINDS}/seleccion_k.csv", "ari_mediana", 2, k=2),
    keys(BEST, "diag_published/sizes/1; diag_published/sizes/0"),
)
say(
    MUNIS,
    "in {} fresh refits, {}% bring the two types back well (0.8 or more) and a quarter score {} or less",
    key(REFITS, "refits"),
    key(REFITS, "share_at_least_0.8", 0, 100),
    key(REFITS, "quartiles/0", 2),
)
say(
    MUNIS,
    "200 refits falls between {} and {} and passes about 3 times in 4.",
    keys(REFITS, "median_of_200_range_95/0; median_of_200_range_95/1", 2),
)
say(MUNIS, "A blind replication got {}, a fail", cell("docs/checks/replication/types_k_rule.csv", "median_ari", 2, k=2))
say(
    MUNIS,
    "none passes the resampling test ({}\u2013{}).",
    *(
        calc(lambda b=b: getattr(table(f"{KINDS}/seleccion_k.csv").query("k > 2")["ari_mediana"], b)(), 2)
        for b in ("min", "max")
    ),
)
say(
    MUNIS,
    "stability is {} to {} ({} originally) and k = 3 is {} to {} ({} originally).",
    *(
        c
        for k in (2, 3)
        for c in (seeds(k, "min"), seeds(k, "max"), cell(f"{KINDS}/seleccion_k.csv", "ari_mediana", 2, k=k))
    ),
)
say(
    MUNIS,
    "three streams gave {}, {} and {} for k = 2",
    *(cell(STREAMS, "median_ari", 2, replicate=r, k=2) for r in (1, 2, 3)),
)
INPUTS = {
    "Services (higher = better)": "Services",
    "Housing (higher = poorer: dirt floors)": "Housing",
    "Education": "Education",
    "Farm work": "Farm",
    "Labour market (activity)": "Labour",
    "Age and households (higher = larger households)": "Age",
    "Urban share": "Urban__urbana",
    "Maya share": "Identity__maya",
    "Mayan-language share": "Identity__idioma_maya",
    "Distance to the capital": "dist_capital_km",
    "Distance to the Mexican border": "dist_frontera_mx_km",
}
for label, column in INPUTS.items():
    say(
        MUNIS,
        f"| {label} | {{}} | {{}} |",
        *(cell(f"{KINDS}/perfiles.csv", column, 2, sign=True, tipo=t) for t in (1, 2)),
    )
for t, sample, name, bold, places in (
    (1, "development", "desarrollo", "", 2),
    (1, "test", "prueba", "", 1),
    (2, "development", "desarrollo", "**", 2),
    (2, "test", "prueba", "**", 1),
):
    w = {"tipo": t, "muestra": name}
    share = (cell(SHARES, "cuota_2018", 2, 100, **w), *group(SHARES, "ic_inf ic_sup", places, 100, **w))
    say(
        MUNIS,
        f"| {t} | {sample} | {{}} | {bold}{{}}% ({{}} to {{}}){bold} | {{}}% |",
        cell(SHARES, "municipios", 0, **w),
        share,
        rate_before(**w),
    )
DEVELOPED = [{"tipo": t, "muestra": "desarrollo"} for t in (2, 1)]
TESTED = [{"tipo": t, "muestra": "prueba"} for t in (2, 1)]
say(
    MUNIS,
    "In development, {}% of households in type 2 municipalities had an emigrant who left in 2008\u20132018, "
    "against {}% in type 1 (a ratio of {})",
    *(cell(SHARES, "cuota_2018", 1, 100, **w) for w in DEVELOPED),
    key(f"{KINDS}/razon.json", "razon", 1),
)
say(
    MUNIS,
    "the ratio is {} (95% CI {} to {}), so the data cannot rule out no gap**; type 2 is higher in {} of the "
    "{} departments",
    keys(f"{KINDS}/razon.json", "razon; ic/0; ic/1", 2),
    keys(f"{KINDS}/razon.json", "tipo_2_mayor; departamentos_con_ambos"),
)
say(MUNIS, "point the same way ({}% against {}%)", *(cell(SHARES, "cuota_2018", 1, 100, **w) for w in TESTED))
say(
    MUNIS,
    "averages {}% and {}% in the two types.",
    *(cell(SHARES, "emig_previa_media", 1, **w) for w in reversed(DEVELOPED)),
)
say(
    MUNIS,
    "anywhere from {} to {} points with these types, and from {} to {} if the types",
    keys(f"{LEAN}/inside.json", "earlier_gap_types_kept/1; earlier_gap_types_kept/2", 1),
    group(f"{LEAN}/numbers.csv", "ic_inf ic_sup", 1, sentence="S5", count="published"),
)


def flags(name: str) -> Cell:
    """Municipalities that the gap map marks in one group, by its summary."""
    return key(MARKS, name)


def gap(muni: int) -> tuple[Cell, ...]:
    """One municipality's gap, in points, with its interval."""
    return group(MAP, "brecha brecha_lo brecha_hi", 2, sign=True, muni_2002=muni)


def remit(muni: int) -> tuple[Cell, ...]:
    """One municipality's share of households with regular remittances, with its interval."""
    return group(REMIT, "cuota ic_inf ic_sup", 2, 100, muni_2002=muni)


def national() -> int:
    """Households of the country that answered the question on remittances."""
    return data(NATION)["hogares_si"] + data(NATION)["hogares_no"]


def remit_middle(part: float) -> Cell:
    """A quantile of the municipal shares that are shown."""
    return calc(lambda: 100 * table(REMIT).query("mostrado")["cuota"].quantile(part), 2)


SIGUILA, CAJOLA, CAHABON, TODOS, LANQUIN, SENAHU, TAMAHU = 908, 907, 1612, 1315, 1611, 1608, 1605
say(
    MUNIS,
    "**{} of {} municipalities are flagged at 90%:** {} with more emigration than predicted and {} with less.",
    calc(lambda: data(MARKS)["total"]["marca"]["mas"] + data(MARKS)["total"]["marca"]["menos"]),
    flags("municipios"),
    flags("total/marca/mas"),
    flags("total/marca/menos"),
)
DEV95 = "por_conjunto/desarrollo/marca_95/"
say(
    MUNIS,
    "At 95%, {} of the 266 development municipalities are flagged ({} more, {} less). The {} not flagged at 90%",
    calc(lambda: sum(data(MARKS)["por_conjunto"]["desarrollo"]["marca_95"][m] for m in ("mas", "menos"))),
    flags(DEV95 + "mas"),
    flags(DEV95 + "menos"),
    flags("total/marca/ninguno"),
)
say(MUNIS, "for example Cahabón, {} ({} to {}) points", gap(CAHABON))
say(
    MUNIS,
    "San Miguel Sigüilá, {} ({} to {}) points, and Cajolá, {} ({} to {}) points, where {}% of households "
    "listed an emigrant who left in 2008\u20132018",
    gap(SIGUILA),
    gap(CAJOLA),
    cell(MAP, "observado", 0, muni_2002=CAJOLA),
)
say(
    MUNIS,
    "development folds (pooled slope {}, outside 0.8\u20131.2)",
    cell("reports/prediccion/puntajes.csv", "pendiente", 2, modelo="c"),
)
say(
    MUNIS,
    "**Nationally, {} of {} households ({}%) receive remittances regularly;**",
    key(NATION, "hogares_si"),
    calc(national),
    calc(lambda: 100 * data(NATION)["hogares_si"] / national(), 1),
)
say(
    MUNIS,
    "it is {} of {} ({}%), the same total",
    group(GOODS, "si base", 0, tipo="todos", indicador="remesas"),
    cell(GOODS, "cuota", 1, 100, tipo="todos", indicador="remesas"),
)
say(
    MUNIS,
    "**The middle municipality's share is {}%;** one in ten is below {}% and one in ten above {}% ({} "
    "municipalities shown).",
    remit_middle(0.5),
    remit_middle(0.1),
    remit_middle(0.9),
    calc(table(REMIT)["mostrado"].sum),
)
say(MUNIS, "San Miguel Sigüilá, {}% ({}% to {}%), and Cajolá, {}% ({}% to {}%), both", remit(SIGUILA), remit(CAJOLA))
say(MUNIS, "(Todos Santos Cuchumatán {}% ({}% to {}%))", remit(TODOS))
say(
    MUNIS,
    "Lanquín {}% ({}% to {}%), Senahú {}% ({}% to {}%) and Tamahú {}% ({}% to {}%).",
    remit(LANQUIN),
    remit(SENAHU),
    remit(TAMAHU),
)
say(
    MUNIS,
    "the adjusted Rand index is {}, under the bar of 0.8.",
    calc(lambda: data(BEST)["agreement_ari"]["diag_best / full_best"], 2),
)
say(MUNIS, "adjusted Rand index of {} (bar: 0.8).", key(f"{KINDS}/full_cov_resumen.json", "ari_k2", 2))
say(
    MUNIS,
    "share of households with an emigrant: {}% ({}% to {}%) against {}% ({}% to {}%), close to the main "
    "run's {}% and {}%.",
    *(group(FULL, "cuota_2018 ic_inf ic_sup", 2, 100, tipo=t) for t in (2, 1)),
    *(cell(SHARES, "cuota_2018", 2, 100, **w) for w in DEVELOPED),
)
say(
    MUNIS,
    "hold {} and {} municipalities, against {} and {}.",
    *(cell(FULL, "municipios", 0, tipo=t) for t in (2, 1)),
    *(cell(SHARES, "municipios", 0, **w) for w in DEVELOPED),
)

# ---------------------------------------------------------------- Part 3, types of household
HOMES = "docs/results-part3-households.md"
KIND, RUNS = "reports/tipos_hogares", "docs/checks/part3_households"
CHOICE, COUNTED = f"{KIND}/seleccion_k.csv", f"{KIND}/cuotas.csv"
NUMBERS, ALIKE = f"{LEAN}/numbers.csv", "reports/parecidos/resumen.json"
SCHOOL, PEOPLE = f"{KIND}/escolaridad.csv", "reports/emigrantes/emigrantes_sexo_edad.csv"


def one_type_bic() -> float:
    """The BIC of a single type, which has a closed form, from the fit audit."""
    return float(of_fit(f"{FIT}/fits.csv", "LCA-2008-k1", r"BIC (\d+) ->", 0)().replace(",", ""))


def first_home_gain() -> float:
    """What a second household type adds to the fit."""
    return one_type_bic() - rows(CHOICE, k=2)["bic"].iloc[0]


def stopped_short(best: str) -> Cell:
    """How far the published fits with 4 to 9 types were from their best answer, in log-likelihood units."""

    def value() -> float:
        t = table(f"{FIT}/fits.csv")
        t = t[t["fit_id"].str.fullmatch(r"LCA-(2008|2018)-k[4-9]")]
        gaps = [float(n.split(" of the gap")[0].split()[-1]) for n in t["note"]]
        return getattr(np, best)(gaps)

    return calc(value)


def profile(kind: int, what: str, value: object) -> Cell:
    """Percent of a type's households with one trait."""
    return calc(
        lambda: 100 * rows(f"{KIND}/perfiles.csv", tipo=kind, indicador=what, valor=str(value))["cuota"].iloc[0]
    )


def share(kind: int, run: str = "principal", column: str = "cuota", places: int = 1) -> Cell:
    """Percent of a type's households with an emigrant."""
    return cell(COUNTED, column, places, 100, corrida=run, tipo=kind)


def base_rate() -> float:
    """Percent of development households with an emigrant who left in 2008 to 2018."""
    t = table("data/derived/target_2018_dev.csv")
    return 100 * t["hogares_emig_2008_2018"].sum() / t["hogares"].sum()


def goods(name: str, places: int = 0) -> tuple[Cell, ...]:
    """Percent with one good, for types 3, 1 and 2."""
    return tuple(cell(GOODS, "cuota", places, 100, tipo=t, indicador=name) for t in ("3", "1", "2"))


def lead(number: str, columns: str, places: int, x: float = 1, count: str = "main") -> tuple[Cell, ...]:
    """One number of the check with departments as the unit."""
    return group(NUMBERS, columns, places, x, number=number, count=count)


def rise(sex: str | None = None, age: str | None = None, years: float = 1) -> Cell:
    """Departures of 2013 to 2018 for each one of 2008 to 2012."""

    def value() -> float:
        t = table(PEOPLE)
        t = t[(t["sexo"] == sex) & (t["edad"] == age)] if sex else t
        return t["2013-2018"].sum() / t["2008-2012"].sum() / years

    return calc(value, 2 if sex is None else 1)


BASE, ALL = calc(base_rate, 2), key(f"{KIND}/resumen.json", "hogares_desarrollo")
STAY = {t: found(f"{RUNS}/without_add_back.txt", rf"stay N \d+\n(?:.*\n)*?  {t} \d+ ([\d.]+)", 2, 100) for t in (2, 3)}
say(HOMES, "before their best answer, by {} to {} log-likelihood units.", stopped_short("min"), stopped_short("max"))
say(
    HOMES,
    "The three types used here were {} units short",
    of_fit(f"{FIT}/fits.csv", "LCA-2008-k3", r"; ([\d.]+) of the gap", 1),
)
say(HOMES, "in {}% of them, against {}% in all 18 departments.", share(3), BASE)
say(
    HOMES,
    "({}% have 5 or more people)",
    calc(lambda: 100 * rows(f"{KIND}/perfiles.csv", tipo=3, indicador="size_b", valor=["5-6", "7+"])["cuota"].sum()),
)
say(HOMES, "The {}% counts them back into their household. Without that, the type's share is {}%.", share(3), STAY[3])
say(
    HOMES,
    "Latent class analysis on {} rebuilt 2008 households ({} possible answer patterns",
    ALL,
    calc(lambda: len(table(f"{KIND}/patrones.csv"))),
)
say(
    HOMES,
    "({}, so under {}; k = 1 has a closed form, so its BIC, {}, is not in the table): k = 3 (gain to 4: {}), "
    "with a median bootstrap ARI of {}",
    calc(first_home_gain),
    calc(lambda: first_home_gain() / 10),
    calc(one_type_bic),
    cell(CHOICE, "ganancia", 0, k=3),
    cell(CHOICE, "ari_mediana", 3, k=3),
)
say(HOMES, "smallest type of {} households", cell(CHOICE, "tamano_min", 0, k=3))
MAYA, RURAL = (lambda t: profile(t, "ident", 1)), (lambda t: profile(t, "area", 2))
N = {t: cell(COUNTED, "hogares", 0, corrida="principal", tipo=t) for t in (1, 2, 3)}
say(
    HOMES,
    "| 1 | {} | small ({}% 1\u20132 people), no children under 10 | {}% | {}% |",
    N[1],
    profile(1, "size_b", "1-2"),
    RURAL(1),
    MAYA(1),
)
say(
    HOMES,
    "| 2 | {} | 3\u20134 people ({}%), 1\u20132 children | {}% | {}% |",
    N[2],
    profile(2, "size_b", "3-4"),
    RURAL(2),
    MAYA(2),
)
BIG_HOMES = calc(
    lambda: 100 * rows(f"{KIND}/perfiles.csv", tipo=3, indicador="size_b", valor=["5-6", "7+"])["cuota"].sum()
)
say(
    HOMES,
    "| 3 | {} | 5+ people ({}%), 3+ children ({}%) | {}% | {}% |",
    N[3],
    BIG_HOMES,
    profile(3, "kids_b", "3+"),
    RURAL(3),
    MAYA(3),
)
for t in (1, 2, 3):
    b = "**" if t == 3 else ""
    say(
        HOMES,
        f"| {t} | {b}{{}}% ({{}}\u2013{{}}){b} | {{}}% | {{}}% | {{}}% |",
        *(share(t, column=c) for c in ("cuota", "ic_inf", "ic_sup", "cuota_sup")),
        share(t, "sin_no_listados"),
        share(t, "sin_reconstruccion"),
    )
say(HOMES, "Development share: {}%.", BASE)
BOOT = f"{RUNS}/department_bootstrap.txt"
say(
    HOMES,
    "spans {}% to {}%, and its ratio to the development share spans {} to {} (point {}).",
    *(found(BOOT, p, 1, 100) for p in (r"type-3 share 95%: \[([\d.]+)", r"type-3 share 95%: \[[\d.]+ ([\d.]+)")),
    *(
        found(BOOT, p, 2)
        for p in (r"development share 95%: \[([\d.]+)", r"development share 95%: \[[\d.]+ ([\d.]+)", r"point ([\d.]+)")
    ),
)
OUT = f"{RUNS}/leave_one_department_out.txt"
say(
    HOMES,
    "(ARI {}\u20131.000) and a type-3 share between {}% and {}%, above the {}% development share every time.",
    found(OUT, r"min ARI ([\d.]+)", 3),
    found(OUT, r"share range ([\d.]+)", 1, 100),
    found(OUT, r"share range [\d.]+ ([\d.]+)", 1, 100),
    BASE,
)
say(HOMES, "the same types (ARI {}) and the same shares.", key(f"{KIND}/resumen.json", "ari_sin_no_listados", 4))
say(
    HOMES,
    "(k = 3 refit: ARI {} against the main types), and type 3's share falls to {}%, while type 3 grows to {} "
    "households.",
    key(f"{KIND}/resumen.json", "ari_sin_reconstruccion", 3),
    share(3, "sin_reconstruccion"),
    cell(COUNTED, "hogares", 0, corrida="sin_reconstruccion", tipo=3),
)
say(
    HOMES,
    "then {}%, barely above the {}% development share, and type 2 has the highest share ({}%).",
    STAY[3],
    BASE,
    STAY[2],
)
say(
    HOMES,
    "uncertain ({} times; {} to {} with departments as the unit",
    lead("log_second_next", "full ic_inf ic_sup", 2, count="no add-back, types kept"),
)
say(
    HOMES,
    "With the rebuild, {} households with an emigrant are in type 3; without the add-back, {} are",
    *(
        found(f"{RUNS}/without_add_back.txt", rf"{w} N \d+\n(?:.*\n){{3}}  emigrant hh in type3: (\d+)", 0)
        for w in ("reb", "stay")
    ),
)
say(HOMES, "the pre-registered rebuild gives {}%; the version without the add-back gives {}%.", share(3), STAY[3])
say(HOMES, "weak agreement, ARI {}.**", key(f"{KIND}/resumen.json", "ari_aglomerativo", 2))
S = {(t, c): cell(SCHOOL, f"escolaridad_{c}", 0, 100, tipo=t) for t in (1, 2, 3) for c in (1, 3)}
say(
    HOMES,
    "in {}% of type-3 households, against {}% (type 1) and {}% (type 2); none or pre-primary in {}% against {}%",
    S[3, 3],
    S[1, 3],
    S[2, 3],
    S[3, 1],
    S[1, 1],
)
say(
    HOMES,
    "aged 25+, {}% of type 1 and {}% of type 3).",
    *(cell(SCHOOL, "escolaridad_9", 1, 100, tipo=t) for t in (1, 3)),
)
say(
    HOMES,
    "cannot be told from none ({} points, {} to {}; without the add-back {}).",
    lead("remesas_gap", "full ic_inf ic_sup", 1, 100),
    lead("remesas_gap", "full", 1, 100, "no add-back, types kept"),
)
say(HOMES, "but its size is uncertain ({} points).", lead("internet_gap", "full", 1, 100))
say(HOMES, "earth floor in {}% of type-3 households, against {}% (type 1) and {}% (type 2);", goods("piso_tierra"))
say(HOMES, "cooking with firewood {}%, against {}% and {}%;", goods("cocina_lena"))
say(
    HOMES,
    "a fridge {}%, against {}% and {}%; internet {}%, against {}% and {}%;",
    goods("refrigeradora"),
    goods("internet"),
)
say(HOMES, "regular remittances {}%, against {}% and {}%.", goods("remesas", 1))
YEARS = ["2008-2012", "2013-2018"]
say(
    HOMES,
    "{} listed emigrants of the development departments: {} who left in 2008\u20132018 and {} with the year "
    "not declared.",
    calc(lambda: table(PEOPLE)[[*YEARS, "no_declarado"]].sum().sum()),
    calc(lambda: table(PEOPLE)[YEARS].sum().sum()),
    calc(table(PEOPLE)["no_declarado"].sum),
)
say(
    HOMES,
    "the largest group: {} in 2008\u20132012 and {} in 2013\u20132018",
    *(cell(PEOPLE, y, 0, sexo="hombre", edad="18-29") for y in YEARS),
)
say(
    HOMES,
    "outnumber 2008\u20132012 by {} to 1 overall: from {} (men 30\u201344) and {} (women 30\u201344) to {} "
    "(boys under 15) and {} (girls under 15).",
    rise(),
    rise("hombre", "30-44"),
    rise("mujer", "30-44"),
    rise("hombre", "<15"),
    rise("mujer", "<15"),
)
say(HOMES, "per year the overall ratio is {}", rise(years=6 / 5))
say(
    HOMES,
    "Rural {} and urban {} in 2008\u20132018",
    *(
        calc(lambda a=a: rows("reports/emigrantes/emigrantes_area.csv", area=a)[YEARS].sum().sum())
        for a in ("rural", "urbana")
    ),
)
say(
    HOMES,
    "(interval entirely above {}%): **type 3 only**, under the rebuild (§1: without the add-back, type 3 is at {}%).",
    BASE,
    STAY[3],
)
KINDOF = "reports/parecidos/tipos_alta.csv"
say(
    HOMES,
    "Its rural share is {}% (development {}%)",
    cell(KINDOF, "rural", 1, 100, tipo=3),
    key(ALIKE, "rural_nacional", 1, 100),
)
say(
    HOMES,
    "(household-weighted mean {} against {}).",
    cell(KINDOF, "educacion_2002", 2, tipo=3),
    key(ALIKE, "educacion_nacional", 2),
)
say(
    HOMES,
    "**Look-alikes:** {} ({}\u2013{}) households without an emigrant",
    keys(ALIKE, "parecidos_total; parecidos_total_ic/0; parecidos_total_ic/1"),
)
say(
    HOMES,
    "Of the {} households assigned to type 3, {}% (419,025, below) had none by that same upper-bound test, "
    "and {}% by the main definition.",
    N[3],
    calc(lambda: 100 * (1 - rows(COUNTED, corrida="principal", tipo=3)["cuota_sup"].iloc[0])),
    calc(lambda: 100 * (1 - rows(COUNTED, corrida="principal", tipo=3)["cuota"].iloc[0])),
)
say(
    HOMES,
    "about {},000 to {},000 (computed after",
    *(
        calc(
            lambda c=c: (
                data(f"{KIND}/resumen.json")["hogares_desarrollo"]
                * rows(NUMBERS, number="lookalikes_per_100", count="main")[c].iloc[0]
                / 1e5
            )
        )
        for c in ("ic_inf", "ic_sup")
    ),
)
say(
    HOMES,
    "the {}% without an emigrant could be {}% to {}%; without the add-back it is {}%",
    lead("without_emigrant", "full ic_inf ic_sup", 0, 100),
    lead("without_emigrant", "full", 0, 100, "no add-back, types kept"),
)
say(
    HOMES,
    "at least 50 (the smallest is {})",
    calc(rows("reports/parecidos/parecidos_municipio.csv", tipo="total")["parecidos"].min, 1),
)
say(
    HOMES,
    "The {} would fall by at most {}%.",
    key(ALIKE, "parecidos_total"),
    calc(lambda: 100 * 24871 / data(ALIKE)["parecidos_total"], 1),
)

# ---------------------------------------------------------------- M1, the readers of the scanned report
SCANNED = "docs/results-extraction.md"
say(SCANNED, BY_A_PERSON, *READ)
RUN, EXTRACTED = "results/extraction/run_result.json", "reports/extraction"
SCORES, CROPS = f"{EXTRACTED}/scores.csv", "docs/checks/extraction/recompute.txt"
ERRORS, PLANTED = "results/extraction/compensating.json", f"{EXTRACTED}/intervals.csv"
FIRST, AGAIN = f"{EXTRACTED}/first_scoring", "docs/checks/reread/summary3.json"
WEIGHTED = "docs/checks/evals-attack/weighted.csv"
QWEN, CLAUDE, WHOLE = ({"reader": r} for r in ("qwen", "claude_blind", "row_qwen"))
TESTS, CHECKS = "columns_test accepted", "columns_validation accepted"


def old_key(pattern: str, places: int = 0, x: float = 1) -> Cell:
    """One number of the audit's recount on the answer key of the published scores, its first block."""
    text = r"(?s)\A.*?===== answer key c57d6552d9f5 =====(?:(?!=====).)*?" + pattern
    return found(CROPS, text, places, x)


def wrong(reader: dict[str, str]) -> tuple[Cell, ...]:
    """Cells misread, cells scored, error and upper bound, on the representative set."""
    return (
        *group(SCORES, "rep_wrong rep_eligible", 0, **reader),
        *group(SCORES, "rep_error rep_upper", 1, 100, **reader),
    )


def fewer(reader: dict[str, str], cells: int) -> Cell:
    """The error once that many of the reader's misreads turned out right."""

    def value() -> float:
        t = rows(SCORES, **reader).iloc[0]
        return 100 * (t["rep_wrong"] - cells) / t["rep_eligible"]

    return calc(value, 1)


def decoys(reader: str, best: str) -> Cell:
    """The lowest or the highest share of planted cells that one reader got right in a round."""
    return calc(lambda: 100 * getattr(rows(f"{EXTRACTED}/decoy_rounds.csv", reader=reader)["rate"], best)(), 1)


def accepted(name: str, path: str = PLANTED) -> tuple[Cell, ...]:
    """Share of columns that the check accepts, with its interval."""
    return group(path, "est low high", 1, 100, name=name)


def voted(path: str = PLANTED, places: int = 1) -> tuple[Cell, ...]:
    """The vote's hits less Claude's on the hard cells, in points."""
    name = "H2 vote3 minus claude_blind, hard set"
    return tuple(
        cell(path, c, places, 100, sign, name=name)
        for c, sign in (("est", False), ("low", False), ("high", path != PLANTED))
    )


say(
    SCANNED,
    "read {}% to {}% of cells right in the representative set, and {}% and {}% of the hard cells",
    *(calc(lambda r=r: 100 * (1 - rows(SCORES, **r)["rep_error"].iloc[0])) for r in (QWEN, CLAUDE)),
    *(
        calc(lambda r=r: 100 * rows(SCORES, **r)["hard_right"].iloc[0] / rows(SCORES, **r)["hard_n"].iloc[0])
        for r in (QWEN, CLAUDE)
    ),
)
say(
    SCANNED,
    "Qwen misread {} of {} eligible cells ({}%, upper bound {}%); Claude {} of {} ({}%, upper bound {}%); "
    "the whole-row Qwen baseline {} of {} ({}%, upper bound {}%).",
    wrong(QWEN),
    wrong(CLAUDE),
    wrong(WHOLE),
)
say(
    SCANNED,
    "It got {}% to {}% of its decoys right in every set",
    decoys("vision_ocr", "min"),
    decoys("vision_ocr", "max"),
)
OLDER = "extraction/records"


def older(reader: str) -> dict[str, int]:
    """Return what one reader gave for the 300 held-out cells of the proof of concept, by cell."""
    lines = (ROOT / OLDER / reader).read_text(encoding="utf-8").splitlines()
    return {r["key"]: r["value"] for r in map(json.loads, lines)}


def same_older() -> int:
    """Cells of that set where Qwen gave the number of Claude, who had all of them right."""
    qwen, claude = older("qwen4_heldout_300.jsonl"), older("eye_blind_heldout_300.jsonl")
    return sum(value == claude[cell_key] for cell_key, value in qwen.items())


say(
    SCANNED,
    "on {} held-out cells, Qwen had read {} right and Claude {}.",
    calc(lambda: len(older("qwen4_heldout_300.jsonl"))),
    calc(same_older),
    found("docs/plans/PLAN.md", r"Claude (\d+)/300 \(OCR supplied", 0),
)
say(SCANNED, "{} of the 22,619 count cells on test pages.", old_key(r"population of the draw: (\d+) cells"))
say(
    SCANNED,
    "| Vision OCR | no score (decoy gate) | | | | no score | {} s |",
    key(RUN, "speed_wall_seconds_per_1000/vision_ocr", 1),
)
ELIGIBLE = "{} | {} | {}% | {}%"
order = lambda w: (w[1], w[0], *w[2:])  # noqa: E731
say(
    SCANNED,
    f"| Qwen (cell crops) | {ELIGIBLE} | {{}} of {{}} | {{}} s |",
    order(wrong(QWEN)),
    group(SCORES, "hard_right hard_n", 0, **QWEN),
    key(RUN, "speed_wall_seconds_per_1000/qwen"),
)
say(
    SCANNED,
    f"| Claude (blind sheets) | {ELIGIBLE} | {{}} of {{}} | {{}} session minutes |",
    order(wrong(CLAUDE)),
    group(SCORES, "hard_right hard_n", 0, **CLAUDE),
    key(RUN, "claude_session_minutes_per_1000", 1),
)
say(
    SCANNED,
    f"its run-plan bar | {ELIGIBLE} | no score (decoy gate) | {{}} s |",
    order(wrong(WHOLE)),
    key(RUN, "speed_wall_seconds_per_1000/row_qwen"),
)
say(
    SCANNED,
    "**Claude's eligible cells.** {} representative cells were eligible for Claude (Amendment 1); 101 of "
    "them sat on sheets that do not count, which leaves {}. Of {} sheets, {} were blind, {} had every decoy "
    "right and {} were both",
    old_key(r"H1 claude: eligible (\d+)"),
    cell(SCORES, "rep_eligible", 0, **CLAUDE),
    keys(
        RUN,
        "gates/claude_sheets/sheets; gates/claude_sheets/blind; gates/claude_sheets/decoys_all_right; "
        "gates/claude_sheets/counted",
    ),
)
say(
    SCANNED,
    "Weighted back to the {} cells it was drawn from, the errors are {}% for Qwen, {}% for Claude and {}% "
    "for the whole-row reader",
    old_key(r"population of the draw: (\d+) cells"),
    *(cell(WEIGHTED, "error", 1, 100, reader=r) for r in ("qwen", "claude")),
    old_key(r"row: error weighted to the population ([\d.]+)%", 1),
)
say(
    SCANNED,
    "highest error for Qwen ({} of {}) and Claude ({} of {}); family B has it for the whole-row reader ({} of {})",
    *(
        old_key(rf"H1 {r}: (?:(?!H1).)*?'{f}': \({p}")
        for r, f in (("qwen", "C"), ("claude", "C"), ("row", "B"))
        for p in (r"(\d+)", r"\d+, (\d+)")
    ),
)
say(
    SCANNED,
    "Qwen {} of {} there against {} of {} elsewhere, Claude {} of {} against {} of {}.",
    *(
        key(RUN, f"readers/{r}/hard/{p}/{k}")
        for r in ("qwen", "claude_blind")
        for p in ("page 89", "other")
        for k in ("right", "n")
    ),
)
MISREADS = calc(lambda: sum(data(ERRORS)["type_counts"].values()))
EMPTY = key(ERRORS, "type_counts/empty")


def empties(but: str | None = None) -> float:
    """Empty answers over the representative and hard sets, of one reader or of all but one."""
    t = table(f"{EXTRACTED}/error_types.csv")
    t = t[t["type"] == "empty"]
    return t[t["reader"] != but]["n"].sum() if but else t[t["reader"] == "row_qwen"]["n"].sum()


def misreads() -> float:
    """Measured errors of the two readers of single cells."""
    return table(f"{EXTRACTED}/error_types.csv").query("reader != 'row_qwen'")["n"].sum()


say(
    SCANNED,
    "{} of the {} measured errors are empty answers, {} of them from the whole-row reader; without it, {} of "
    "{} errors are empty ({}%).",
    EMPTY,
    MISREADS,
    calc(empties),
    calc(lambda: empties("row_qwen")),
    calc(misreads),
    calc(lambda: 100 * empties("row_qwen") / misreads()),
)
say(SCANNED, "6 read as 9 ({}) and 6 read as 8 ({})", keys(ERRORS, "type_counts/s:6>9; type_counts/s:6>8"))
say(
    SCANNED,
    "right on {} of the {} it answered",
    *(cell(f"{EXTRACTED}/coverage.csv", c, 0, reader="claude_blind", set="hard") for c in ("right", "covered")),
)
say(
    SCANNED,
    "The vote agreed on {} of {} hard cells and was right on {} of those",
    *(
        cell(f"{EXTRACTED}/coverage.csv", c, 0, reader="vote3", set="hard", confident_when="2 agree")
        for c in ("covered", "n", "right")
    ),
)
say(SCANNED, "Qwen passed every round ({}% to 100% of decoys right)", decoys("qwen", "min"))
say(
    SCANNED,
    "scored {} of {} cells right in the first round and {} of 99 in the second",
    keys(RUN, "hard_first_round/right_first; hard_first_round/cells; hard_first_round/right_second"),
)
say(
    SCANNED,
    "Vision {} of {} cells, Qwen",
    old_key(r"read list, reads per reader: \[[\d, ]+\] (\d+)"),
    old_key(r"read list, reads per reader: \[[\d, ]+\] (\d+)"),
)
say(
    SCANNED,
    "Claude {} of {} crops on 19 repeat sheets",
    *(
        found("docs/checks/extraction/more_checks.txt", rf"Claude repeat crops identical: {p}", 0)
        for p in (r"(\d+)", r"\d+ of (\d+)")
    ),
)
say(
    SCANNED,
    "printed total: {}% ({} to {}) of the 120 test columns and {}% ({} to {}) of the 120 validation columns.",
    accepted(TESTS),
    accepted(CHECKS),
)
say(
    SCANNED,
    "equal to the printed total in {}% ({} to {}) of {} pairs",
    key(ERRORS, "share", 2, 100),
    keys(ERRORS, "wilson/0; wilson/1", 2, 100),
    key(ERRORS, "pairs"),
)
say(
    SCANNED,
    "the {} distinct (cell, reader value) mismatches and {} planted controls",
    keys("results/extraction/review.json", "items; controls"),
)
say(
    SCANNED,
    'They chose the truth on {} controls and marked {} "unreadable", which counts as disagreement: {}%',
    keys("results/extraction/review.json", "controls_chose_truth; controls_verdicts/unreadable"),
    calc(
        lambda: (
            100
            - 100
            * data("results/extraction/review.json")["controls_chose_truth"]
            / data("results/extraction/review.json")["controls"]
        ),
        1,
    ),
)
OCR = r"cells published from OCR alone: \((\d+), (\d+)\)"
say(
    SCANNED,
    "On the {} read cells the POC published from OCR and sums alone, the single-crop reader agrees with the "
    "published value on {} ({}%",
    old_key(r"from OCR alone: \((\d+)"),
    old_key(r"from OCR alone: \(\d+, (\d+)"),
    calc(
        lambda: (
            100
            * float(old_key(r"from OCR alone: \(\d+, (\d+)")().replace(",", ""))
            / float(old_key(r"from OCR alone: \((\d+)")().replace(",", ""))
        ),
        1,
    ),
)
BOTH = "docs/checks/extraction/crop_check.txt"
say(SCANNED, "both missed {} representative cells", found(BOTH, r"missed by both: (\d+)", 0))
say(
    SCANNED,
    "read {} of the {} right.",
    found(BOTH, r"missed by both: \d+ ; whole-row reader right on (\d+)", 0),
    found(BOTH, r"missed by both: (\d+)", 0),
)
VALID = "docs/checks/extraction/more_checks.txt"
say(
    SCANNED,
    "Only {}% of its cells were valid",
    calc(
        lambda: (
            100
            * float(found(VALID, r"valid cells: (\d+)", 0)().replace(",", ""))
            / float(found(VALID, r"valid cells: \d+ of (\d+)", 0)().replace(",", ""))
        ),
        1,
    ),
)
FIRST_VOTE = f"{FIRST}/intervals.csv"
say(
    SCANNED,
    "| H2: vote minus Claude, hard set | {} ({} to {}), inconclusive | not run (two-reader vote: {} ({} to {})) |",
    voted(FIRST_VOTE),
    voted(),
)
say(
    SCANNED,
    "| Vote, hard cells right | {} of {} | {} of {} |",
    *(cell(p, c, 0, reader="vote3") for p in (f"{FIRST}/readers.csv", SCORES) for c in ("hard_right", "hard_n")),
)
say(
    SCANNED, "| Test columns accepted | {}% ({} to {}) | {}% ({} to {}) |", accepted(TESTS, FIRST_VOTE), accepted(TESTS)
)
say(
    SCANNED,
    "| Validation columns accepted | {}% ({} to {}) | {}% ({} to {}) |",
    accepted(CHECKS, FIRST_VOTE),
    accepted(CHECKS),
)
say(
    SCANNED, "vote minus Claude {} ({} to {}) points on the {} hard cells", voted(), cell(SCORES, "hard_n", 0, **CLAUDE)
)
PAGE = {
    (who, where): old_key(rf"hard {who}: \d+ of \d+; \{{[^}}]*'{where}': \((\d+)")
    for who in ("vote, Claude's cells", "claude, counted")
    for where in ("page 89", "other")
}


def by_page(where: str) -> Cell:
    """The vote's hits less Claude's on the same hard cells of one page group, in points."""

    def value() -> float:
        n = data(RUN)["readers"]["claude_blind"]["hard"][where]["n"]
        return 100 * (float(PAGE["vote, Claude's cells", where]()) - float(PAGE["claude, counted", where]())) / n

    return calc(value, 1)


say(
    SCANNED,
    "page 89, vote {} and Claude {} of 102 ({} points); elsewhere, vote {} and Claude {} of the same 85 "
    "cells ({} points).",
    PAGE["vote, Claude's cells", "page 89"],
    PAGE["claude, counted", "page 89"],
    by_page("page 89"),
    PAGE["vote, Claude's cells", "other"],
    PAGE["claude, counted", "other"],
    by_page("other"),
)
say(
    SCANNED,
    "On all {} representative cells the vote was right on {}; {} of those labels came partly from a Qwen "
    "reading and {} partly",
    key(RUN, "readers/qwen/all_cells/n"),
    old_key(r"representative right: (\d+)"),
    old_key(r"labels of the 2,500 that used Qwen, Claude: \((\d+)"),
    old_key(r"labels of the 2,500 that used Qwen, Claude: \(\d+, (\d+)"),
)
say(SCANNED, "instead of {} to {}; the published interval stays", voted()[1:])
say(SCANNED, "among Claude's {} representative cells", cell(SCORES, "rep_eligible", 0, **CLAUDE))
FIRST_KEY = "one wrong cell fewer (63, 50 and 282), so Qwen's {}% would print as {}% and Claude's {}% as {}%"
say(SCANNED, FIRST_KEY, *(f(r) for r in (QWEN, CLAUDE) for f in (lambda r: fewer(r, 0), lambda r: fewer(r, 1))))
say(
    SCANNED,
    "(62, 49 and 281): Qwen's {}% would still print as {}% and Claude's {}% as {}%, the whole-row reader's {}% as {}%",
    *(fewer(r, n) for r in (QWEN, CLAUDE, WHOLE) for n in (0, 2)),
)
say(
    SCANNED,
    "(whole-row), not {}%, {}% and {}%.",
    *(cell(SCORES, "rep_upper", 1, 100, **r) for r in (QWEN, CLAUDE, WHOLE)),
)
say(SCANNED, "read again, blind, {} of the {} municipal values", keys(AGAIN, "all_rounds/read; all_rounds/cells"))
say(
    SCANNED,
    "All {} planted errors were caught, and the {} cells read twice",
    key(AGAIN, "all_rounds/planted/caught"),
    found("docs/checks/reread/README.md", r"\*\*0 of (\d+)\*\* \|", 0),
)

# ---------------------------------------------------------------- M2, the reader network
NETWORK = "docs/results-reader.md"
NET, KINDS_NET, SEED, WILSON = (
    "results/reader/run_result.json",
    "reports/reader/robustness.csv",
    "reports/reader/seeds.csv",
    "reports/reader/intervals.csv",
)
ATTACK = "docs/checks/evals-attack/recompute.out"


def wilson(name: str, places: int = 2) -> tuple[Cell, ...]:
    """One error or difference of the network's page with its interval, in percent."""
    return group(WILSON, "estimate_pct lower_pct upper_pct", places, interval=name)


def of_net(name: str, places: int = 0, x: float = 1) -> Cell:
    """One value of the network's run record."""
    return key(NET, name, places, x)


def split_of(name: str, part: int) -> Cell:
    """One side of a count written as 'hits of cells'."""
    return calc(lambda: float(data(NET)[name.split("/", maxsplit=1)[0]][name.split("/")[1]].split(" of ")[part]))


def hits(run: str) -> Cell:
    """Hard cells that one training run read right."""
    return calc(lambda: rows(SEED, run=run)["hard_exact"].iloc[0] * data(NET)["network"]["hard_n"])


MISSED = (of_net("network/rep_wrong"), of_net("network/rep_n"))
say(
    NETWORK,
    "wrong on the {} representative cells: miss.** The network read {} of {} wrong: {}% (95% CI {} to {}), above",
    of_net("network/rep_n"),
    MISSED,
    wilson("network representative error, Wilson"),
)
say(NETWORK, "error rate on the same cells is {}%.", of_net("network/rep_cer", 2, 100))
say(
    NETWORK,
    "weighted back to the {} cells the sample was drawn from, the error is {}% (95% CI {} to {}), and on all "
    "of those cells the three seeds misread {}% to {}%.",
    old_key(r"population of the draw: (\d+) cells"),
    group(WEIGHTED, "error low high", 2, 100, reader="net"),
    *(found(ATTACK, rf"seed{n} all population: \d+/\d+ = ([\d.]+)%", 2) for n in (3, 1)),
)
say(
    NETWORK,
    "{} of {} right ({}%): {} of {} on page 89, {} of {} elsewhere.",
    of_net("network/hard_right"),
    of_net("network/hard_n"),
    of_net("network/hard_exact", 1, 100),
    *(split_of(n, p) for n in ("network/hard_page89", "network/hard_other") for p in (0, 1)),
)
say(
    NETWORK,
    "ECE {} on {} test-page cells after temperature scaling ({} before); mean confidence {} against {} of cells right.",
    of_net("network/ece", 4),
    of_net("network/test_cells"),
    of_net("network/ece_t1", 4),
    of_net("network/mean_prob", 3),
    of_net("network/accuracy", 3),
)
say(
    NETWORK,
    "a value for {} representative cells against {} for M1's vote (difference in points: {} (95% CI {} to "
    "{})), at {}% error against {}% (+{} point).",
    of_net("R4/covered_new"),
    of_net("R4/covered_old"),
    wilson("R4 coverage difference, page bootstrap", 1)[:2],
    cell(WILSON, "upper_pct", 2, interval="R4 coverage difference, page bootstrap"),
    of_net("R4/error_new", 3, 100),
    of_net("R4/error_old", 3, 100),
    calc(lambda: 100 * (data(NET)["R4"]["error_new"] - data(NET)["R4"]["error_old"]), 3),
)
say(
    NETWORK,
    "{}% wrong against {}% in Vision OCR's raw readings, which the rule names.",
    calc(lambda: 100 * (1 - data(NET)["network"]["hard_exact"]), 1),
    of_net("vision_hard_error", 1, 100),
)
say(
    NETWORK,
    "The SVM read {} of the {} hard cells right ({}%; {} of {} on page 89).",
    of_net("svm/hard_right"),
    of_net("svm/hard_n"),
    of_net("svm/hard_exact", 1, 100),
    split_of("svm/hard_page89", 0),
    split_of("svm/hard_page89", 1),
)
say(
    NETWORK,
    "The SVM read {} of {} representative cells wrong: {}% (95% CI {} to {}), a Wilson interval",
    of_net("svm/rep_wrong"),
    of_net("svm/rep_n"),
    wilson("svm representative error, Wilson"),
)
say(
    NETWORK,
    "page bootstrap, is {}%. The network's error minus the SVM's is {} (95% CI {} to {}) points",
    of_net("svm/rep_upper", 2, 100),
    wilson("network minus svm, page bootstrap"),
)
say(
    NETWORK,
    "validation character error rates of {}% and {}%, a gap of {} point",
    *(cell(SEED, "best_val_cer", 3, 100, run=r) for r in ("seed1", "seed1_repeat")),
    of_net("repeatability/gap", 3, 100),
)
RUNS_NET = {
    "seed1": "seed 1 (median)",
    "seed2": "seed 2",
    "seed3": "seed 3",
    "seed1_repeat": "seed 1, repeat",
    "seed1_noa1": "seed 1, without the A1 cells",
}
for run, label in RUNS_NET.items():
    misses = calc(lambda r=run: rows(SEED, run=r)["rep_error"].iloc[0] * data(NET)["network"]["rep_n"])
    say(
        NETWORK,
        f"| {label} | {{}} of {{}} | {{}} of {{}} | {{}} | {{}} |",
        misses,
        of_net("network/rep_n"),
        hits(run),
        of_net("network/hard_n"),
        cell(SEED, "ece", 4, run=run),
        cell(SEED, "best_epoch", 0, run=run),
    )
EDGE = "ink in the outer 2 columns"
GROUPS = {
    "family A": "Family A tables",
    "family B": "Family B tables",
    "family C": "Family C tables",
    "family D": "Family D tables",
    "tilted pages": "Tilted pages",
    "straight pages": "Straight pages",
    "decoys": "Decoys",
    "Qwen and Claude disagree": "Where Qwen and Claude disagreed",
    "ink in the outer 2 columns": "Crops with ink in their outer 2 columns",
}
for check, label in GROUPS.items():
    say(NETWORK, f"| {label} | {{}} of {{}} |", group(KINDS_NET, "wrong n", 0, check=check))
say(
    NETWORK,
    "the decoy error, {}%, is not above twice the representative error. Crops with ink at the edge are {}% of the "
    "representative cells, and {}% of them were read wrong.",
    cell(KINDS_NET, "error", 1, 100, check="decoys"),
    calc(lambda: 100 * rows(KINDS_NET, check=EDGE)["n"].iloc[0] / data(NET)["network"]["rep_n"], 1),
    cell(KINDS_NET, "error", 1, 100, check=EDGE),
)
say(
    NETWORK,
    "the interval that the plan asked for: {}% (95% CI {} to {}), a Wilson interval, computed after",
    group("docs/checks/second-look/hard_interval.csv", "estimate_pct lower_pct upper_pct", 1),
)
say(
    NETWORK,
    "on the {} cells that all were scored on, the network misread {}%, Claude {}% and Qwen {}%.",
    found(ATTACK, r"\nnet: \d+/(\d+) =", 0),
    *(found(ATTACK, rf"\n{r}: \d+/2214 = ([\d.]+)%", 2) for r in ("net", "claude", "qwen")),
)
say(NETWORK, "**The {}% is probably too low for doubtful cells**", of_net("network/rep_error", 2, 100))


def seconds(what: str, best: str, places: int) -> Cell:
    """Seconds per 1,000 cells over the three seeds."""
    return calc(lambda: getattr(np, best)([s[what] for s in data(NET)["speed"].values()]), places)


say(
    NETWORK,
    "in {} to {} seconds, and in about {} seconds on the CPU",
    seconds("seconds_per_1000", "min", 2),
    seconds("seconds_per_1000", "max", 2),
    seconds("cpu_seconds_per_1000", "max", 1),
)
say(
    NETWORK,
    "Vision OCR took {} seconds and Qwen about {} seconds per 1,000 cells",
    keys(RUN, "speed_wall_seconds_per_1000/vision_ocr", 1),
    key(RUN, "speed_wall_seconds_per_1000/qwen"),
)
TRAINED = found("docs/checks/extraction/more_checks.txt", r'"train_cells": (\d+)', 0)
say(NETWORK, "digit samples from {} train cells", TRAINED)
say(NETWORK, "One of the {} representative cells was wrong", of_net("network/rep_n"))
say(
    NETWORK,
    "{} wrong would be 27, or {}%, still above",
    of_net("network/rep_wrong"),
    calc(lambda: 100 * (data(NET)["network"]["rep_wrong"] - 1) / data(NET)["network"]["rep_n"], 2),
)
say(
    NETWORK,
    "the count would be 26, or {}%, upper end",
    calc(lambda: 100 * (data(NET)["network"]["rep_wrong"] - 2) / data(NET)["network"]["rep_n"], 2),
)

# ---------------------------------------------------------------- M3, the desk; the agent; the error budget
DESK, ROUTED = "docs/results-desk.md", "results/desk/run_result.json"
say(
    DESK,
    "differ on columns_test ({} columns, {} cells) and 0 on columns_validation ({} columns, {} cells).",
    *(key(ROUTED, f"{s}/{k}") for s in ("columns_test", "columns_validation") for k in ("columns", "cells")),
)
for s in ("columns_test", "columns_validation"):
    say(
        DESK,
        f"| {s} | {{}} of {{}} | {{}} of {{}} | {{}} | all at the Claude step |",
        keys(
            ROUTED,
            "; ".join(
                f"{s}/{k}"
                for k in ("accepted_columns", "columns", "accepted_cells", "cells", "by_step/claude_blind/wrong")
            ),
        ),
    )
say(
    DESK,
    "(0% (95% CI 0% to {}%), Wilson)",
    cell(
        "reports/desk/intervals.csv", "upper_pct", 0, interval="D3 attempt 1 agreement (rule as first written), Wilson"
    ),
)
LOW_END = cell("reports/desk/intervals.csv", "lower_pct", 0, interval="D3 agreement, Wilson")
say(DESK, "(100% (95% CI {}% to 100%), Wilson", LOW_END)
say(DESK, "The lower end of the interval ({}%) is below", LOW_END)
say(
    DESK,
    "equals M1's: {} machine seconds and {} Claude session minutes.",
    keys(ROUTED, "columns_test/cost/machine_seconds_per_1000; columns_test/cost/claude_minutes_per_1000", 1),
)
say(
    DESK,
    "of the {} accepted cells came partly",
    calc(lambda: sum(data(ROUTED)[s]["accepted_cells"] for s in ("columns_test", "columns_validation"))),
)
CALLS = "runs/desk-explain/run.json"
say(
    DESK,
    "{} calls, {} s in all, {} to {} tokens out.",
    key(CALLS, "calls"),
    calc(lambda: sum(c["seconds"] for c in data(CALLS)["calls"]), 1),
    *(calc(lambda b=b: getattr(np, b)([c["tokens_out"] for c in data(CALLS)["calls"]])) for b in ("min", "max")),
)
say(DESK, "The cap became {},", key(CALLS, "settings/max_tokens"))
ASKED, SEALED = "docs/results-agent.md", "results/agent/sealed.json"
say(
    ASKED,
    "The agent's H3 of {} is therefore read with its H4 of {} and its {} of {} fully right",
    key(SEALED, "metrics/trap_recall/value", 3),
    key(SEALED, "metrics/refusal_precision/value", 1),
    keys(SEALED, "metrics/numeric_exact/hit; metrics/numeric_exact/of"),
)
say(
    ASKED,
    "1.0 on H3, {} on H4 ({} of {})",
    calc(lambda: data(SEALED)["metrics"]["trap_recall"]["of"] / data(SEALED)["metrics"]["schema_valid"]["of"], 3),
    keys(SEALED, "metrics/trap_recall/of; metrics/schema_valid/of"),
)
say(
    ASKED,
    "two-sided p = {} (computed after).",
    found("docs/checks/agent/recompute.out", r"numeric exactness: .*p = ([\d.]+)", 2),
)
BUDGET, DRAWN = "docs/results-error-budget.md", "results/budget/run_result.json"
say(
    BUDGET,
    "| {} to {} of {} draws move a filled cell (99.9% binomial range) | **pass**: {} of {} |",
    keys(DRAWN, "moving_band/0; moving_band/1; draws; moving_draws; draws"),
)
CLAIMED = {
    "border": "Part 2, distance to the Mexican border (negative)",
    "urban": "Part 2, urban share (negative)",
    "earlier": "Part 2, earlier emigration 1992\u20132002 (positive)",
    "education": "Part 2, education (positive)",
    "part1_no_model_beats_b": "Part 1, no model beats baseline (b): best gain, model (e) linear",
}
for claim, label in CLAIMED.items():
    w = {"claim": claim, "sign": claim in ("earlier", "education")}
    held = group("reports/budget/claims.csv", "holds of", 0, claim=claim)
    say(
        BUDGET,
        f"| {label} | {{}} of {{}} | {{}} ({{}} to {{}}) |",
        held,
        group("reports/budget/claims.csv", "estimate_published estimate_p2_5 estimate_p97_5", 6, **w),
    )

# ---------------------------------------------------------------- Part 1, below the verdict
PREDICT, SEEN = "docs/results-prediction.md", "reports/prediccion/predicciones.csv"
MISSES, PLACES = "reports/prediccion/errores_departamento.csv", "data/derived/target_2018_dev.csv"
HISTORY, AT_BEST = "docs/checks/municipal-history", f"{FIT}/corrected_gains.csv"
AGAIN_D, SENS, STEPS = (
    "reports/prediccion/posthoc_d_mae.csv",
    "reports/sensibilidad/comparacion.csv",
    "reports/prediccion/ajustes.json",
)
GP_SEEDS, RICH, SIX = "reports/semillas/gp_puntajes.csv", ["c", "d", "e_lineal"], ["a", "b", "c", "d", "e", "e_lineal"]


def over(path: str, column: str, models: list[str], best: str, places: int, **where: object) -> Cell:
    """The lowest or the highest value over some models."""
    return calc(getattr(rows(path, modelo=models, **where)[column], best), places)


def spread_of(what: str) -> float:
    """Spread on the log-odds scale of a model's predictions, or of the outcomes, where the count is shown."""
    t = rows(SEEN, modelo="b" if what == "seen" else what).dropna(subset=["y"])
    p = t["y"] / t["n"] if what == "seen" else t["pred"]
    return float(np.log(p / (1 - p)).std(ddof=1))


def level_gap(model: str, by_homes: bool = False) -> float:
    """Mean prediction less the mean share, in points, over municipalities or over households."""
    t = rows(SEEN, modelo=model).drop(columns="y").merge(table(PLACES), on="muni_2002")
    w = t["hogares"] if by_homes else np.ones(len(t))
    return float(100 * np.average(t["pred"] - t["hogares_emig_2008_2018"] / t["hogares"], weights=w))


def one_department(number: int, models: str, places: int = 1) -> tuple[Cell, ...]:
    """Errors of some models in one held-out department, which the page names."""
    return group(MISSES, models, places, departamento=number)


def rest(best: str) -> Cell:
    """The lowest or highest error of a model over the municipalities outside departments 9 and 13."""

    def value() -> float:
        t = table(SEEN).drop(columns="y").merge(table(PLACES), on="muni_2002")
        t = t[~t["muni_2002"].floordiv(100).isin([9, 13])]
        miss = 100 * (t["pred"] - t["hogares_emig_2008_2018"] / t["hogares"]).abs()
        return getattr(miss.groupby(t["modelo"]).mean(), best)()

    return calc(value, 1)


def trees(best: str) -> Cell:
    """The fewest or the most trees that the inner tuning chose."""
    return calc(lambda: getattr(np, best)([f["d"]["trees"] for f in data(STEPS).values()]))


SHARE_SEEN = lambda: 100 * table(PLACES)["hogares_emig_2008_2018"] / table(PLACES)["hogares"]  # noqa: E731
say(
    PREDICT,
    "Base rate is {}%; an average miss of {} to {} points",
    BASE,
    over(PREDICTION, "mae_municipio", SIX, "min", 1),
    over(PREDICTION, "mae_municipio", SIX, "max", 1),
)
say(
    PREDICT,
    "score ({}\u2013{} vs {} points)",
    *(over(PREDICTION, "mae_hogar", RICH, b, 1) for b in ("min", "max")),
    cell(PREDICTION, "mae_hogar", 2, modelo="b"),
)
SLOPES = tuple(over(PREDICTION, "pendiente", RICH, b, 2) for b in ("min", "max"))
say(PREDICT, "slopes of {}\u2013{} mean", SLOPES)
say(PREDICT, "the outcomes differ by only {}\u2013{} on average.", SLOPES)
say(
    PREDICT,
    "(standard deviation {} to {} against {} on that scale, over the {} municipalities",
    *(calc(lambda b=b: getattr(np, b)([spread_of(m) for m in RICH]), 2) for b in ("min", "max")),
    calc(lambda: spread_of("seen"), 2),
    calc(lambda: rows(SEEN, modelo="b")["y"].notna().sum()),
)
say(PREDICT, "inside the kernel fails (slope {})", cell(PREDICTION, "pendiente", 2, modelo="e"))
say(PREDICT, "every fold ({} to {} trees at learning rate", trees("min"), trees("max"))
say(PREDICT, "(e)'s 90% coverage is {}% in development", cell(PREDICTION, "cobertura_90", 1, 100, modelo="e"))
say(
    PREDICT,
    "with it coverage is {}%, inside the limits, while the slope still fails) and {}% on the 63 shown",
    cell("docs/checks/replication-2/prediction_scores.csv", "coverage", 1, 100, model="e"),
    cell(TEST, "cobertura_90", 1, 100, modelo="e"),
)
ALL_SEEDS = lambda m, c, b: getattr(np, b)([rows(PREDICTION, modelo=m)[c].iloc[0], *rows(GP_SEEDS, modelo=m)[c]])  # noqa: E731
say(
    PREDICT,
    "e_lineal's MAE is {} to {} points over 4 seeds, and (e)'s slope is {} to {}.",
    *(
        calc(lambda a=a: ALL_SEEDS(*a), 2)
        for a in (
            ("e_lineal", "mae_municipio", "min"),
            ("e_lineal", "mae_municipio", "max"),
            ("e", "pendiente", "min"),
            ("e", "pendiente", "max"),
        )
    ),
)
say(
    PREDICT,
    "passed the {}-point rule for this outcome (the best gained about {}, with an interval that includes zero",
    key(MDE, "umbral", 1),
    LATER,
)
say(
    PREDICT,
    "not calibrated in the main run (slope {}), is calibrated in all three ({}, {} and {}).",
    *(
        cell("reports/sensibilidad/puntajes.csv", "pendiente", 2, modelo="d", corrida=c)
        for c in ("base", "sin_divididos", "ventana_2009", "cota_superior")
    ),
)
SEED_ENDS = lambda m: [  # noqa: E731
    calc(lambda c=c, b=b, p=p, x=x: x * ALL_SEEDS(m, c, b), p)
    for c, p, x in (("mae_hogar", 2, 1), ("cobertura_90", 1, 100))
    for b in ("min", "max")
]
say(
    PREDICT,
    "e_lineal's household-weighted error is {} to {} points and its 90% coverage {}% to {}%; (e)'s are {} to {} "
    "points and {}% to {}%.",
    *SEED_ENDS("e_lineal"),
    *SEED_ENDS("e"),
)
say(
    PREDICT,
    "municipal share, by {} to {} points in development: (a) {}, (b) {}, (c) {}, (d) {}, (e) {}, e_lineal {}.",
    *(calc(lambda b=b: getattr(np, b)([-level_gap(m) for m in SIX]), 1) for b in ("min", "max")),
    *(calc(lambda m=m: level_gap(m), 2) for m in SIX),
)
say(
    PREDICT,
    "Household-weighted, the gaps are small ({} to {}). The models fit the household rate ({}%), but small "
    "municipalities have higher shares (mean municipal share {}%)",
    *(calc(lambda b=b: getattr(np, b)([level_gap(m, True) for m in SIX]), 2, True) for b in ("min", "max")),
    BASE,
    calc(lambda: SHARE_SEEN().mean(), 2),
)
say(
    PREDICT,
    "(median prediction {}%, against a median observed share of {}%)",
    calc(lambda: 100 * rows(SEEN, modelo="c")["pred"].median(), 2),
    calc(lambda: SHARE_SEEN().median(), 2),
)
say(
    PREDICT,
    "(for example (d): {} against {} points)",
    *(cell(p, "mae_municipio", 2, modelo="d") for p in (TEST, PREDICTION)),
)
say(PREDICT, "Without them, development MAE is {} to {} points", rest("min"), rest("max"))
say(PREDICT, "miscalibrated one (slope {})", cell(PREDICTION, "pendiente", 2, modelo="e"))
WORST = {
    n: {b: calc(lambda n=n, b=b: getattr(rows(MISSES, departamento=n)[SIX].iloc[0], b)(), 1) for b in ("min", "max")}
    for n in (9, 13)
}
say(
    PREDICT,
    "for every model: {} (e, linear) to {} (a). Department 9 (24 municipalities) follows, {} to {}, the "
    "largest for (e). The largest are in department 17 for (c), {}, and in department 8 for (d) and (e, "
    "linear), {}.",
    WORST[13]["min"],
    WORST[13]["max"],
    WORST[9]["min"],
    WORST[9]["max"],
    one_department(17, "c"),
    one_department(8, "e_lineal"),
)
say(
    PREDICT,
    "Model (c) fails on department 17 (12 municipalities): {} points against {} to {} for the others",
    one_department(17, "c"),
    *(
        calc(lambda b=b: getattr(rows(MISSES, departamento=17)[[m for m in SIX if m != "c"]].iloc[0], b)(), p)
        for b, p in (("min", 2), ("max", 1))
    ),
)
say(PREDICT, "Model (d) fails on department 8 (8 municipalities): {} against {} for (a).", one_department(8, "d a"))
SANITY = "reports/prueba/sanidad.json"
for m, label, extra, last in (
    ("a", "(a) national mean", "", "no"),
    ("b", "(b) earlier emigration only", "", "no (slope)"),
    ("c", "(c) multilevel model, spatial term", "*", "yes"),
    ("d", "(d) gradient boosting", "**", "withheld"),
    ("e", "(e) Gaussian process, all inputs", "", "yes"),
    ("e_lineal", "(e) Gaussian process, earlier emigration linear", "", "yes"),
):
    b = "**" if extra == "**" else ""
    better = () if m == "b" else (calc(lambda m=m: data(SANITY)["mejora_vs_b"][m], 2, sign=True),)
    text = "\u2014" if m == "b" else f"{b}{{}}{b}" + ("*" if extra == "*" else "")
    say(
        PREDICT,
        f"| {label} | {b}{{}}{b} | {{}} | {text} | {{}} | {{}}% | {last} |",
        cell(TEST, "mae_municipio", 2, modelo=m),
        key(SANITY, f"modelos/{m}/peor_desarrollo", 2),
        better,
        cell(TEST, "pendiente", 2, modelo=m),
        cell(TEST, "cobertura_90", 0, 100, modelo=m),
    )
say(
    PREDICT,
    "worst development department ({} to {} points), against test errors of {} to {}.",
    *(
        calc(lambda b=b: getattr(np, b)([m["peor_desarrollo"] for m in data(SANITY)["modelos"].values()]), 1)
        for b in ("min", "max")
    ),
    over(TEST, "mae_municipio", SIX, "min", 1),
    over(TEST, "mae_municipio", SIX, "max", 1),
)
say(
    PREDICT,
    "gradient boosting (d) misses by {} points less than (b)",
    calc(lambda: data(SANITY)["mejora_vs_b"]["d"], 2),
)


def by_chance(column: str, best: str, observed: bool = False) -> Cell:
    """How often groups of 4 departments reach a bar by chance, in percent."""

    def value() -> float:
        t = table("docs/checks/committee/chance.csv")
        return 100 * getattr(t[(t["way"] == "as published") == observed][column], best)()

    return calc(value)


say(
    PREDICT,
    "Over all {} ways to pick 4 of the 18",
    calc(lambda: rows("docs/checks/committee/chance.csv", way="as published", sizes="their own")["cases"].iloc[0]),
)
say(
    PREDICT,
    "reaches 0.5 points in {}% to {}%, depending",
    by_chance("questioned", "min"),
    by_chance("questioned", "max"),
)
say(
    PREDICT,
    "With the gains as observed it is {}% to {}%",
    by_chance("questioned", "min", True),
    by_chance("questioned", "max", True),
)
say(
    PREDICT,
    "Boosting's own {} is less ordinary: by chance it reaches that in {}% to {}%.",
    calc(lambda: data(SANITY)["mejora_vs_b"]["d"], 2, sign=True),
    by_chance("boosting_at_0.79", "min"),
    by_chance("boosting_at_0.79", "max"),
)
say(
    PREDICT,
    "boosting was not named in advance, and some model reaches {} in {}% to {}%.",
    calc(lambda: data(SANITY)["mejora_vs_b"]["d"], 2),
    by_chance("best_at_0.79", "min"),
    by_chance("best_at_0.79", "max"),
)
say(
    PREDICT,
    "in {} of 18, with a mean gain of {} ({} to {}) points",
    calc((table(MISSES)["d"] < table(MISSES)["b"]).sum),
    gain("d"),
)
say(PREDICT, "fails calibration (slope {} over the 63 shown)", cell(TEST, "pendiente", 2, modelo="b"))
for m, label, last in (
    ("d", "(d) gradient boosting, pre-registered", "no (slope)"),
    ("d_mae", "(d) tuned on municipality MAE, post hoc", "yes"),
):
    say(
        PREDICT,
        f"| {label} | {{}} | {{}} | {{}} ({{}} to {{}}) | {{}} | {{}}% | {last} |",
        group(AGAIN_D, "mae_municipio mae_hogar", 2, modelo=m),
        group(AGAIN_D, "mejora_vs_b ic_inf ic_sup", 2, sign=True, modelo=m),
        cell(AGAIN_D, "pendiente", 2, modelo=m),
        cell(AGAIN_D, "cobertura_90", 0, 100, modelo=m),
    )
say(
    PREDICT,
    "The gain moves by {} points",
    calc(
        lambda: (
            rows(AGAIN_D, modelo="d_mae")["mae_municipio"].iloc[0] * -1
            + rows(AGAIN_D, modelo="d")["mae_municipio"].iloc[0]
        ),
        2,
    ),
)
say(
    PREDICT,
    "into the pre-registered range** ({} to {})",
    *(cell(AGAIN_D, "pendiente", 2, modelo=m) for m in ("d", "d_mae")),
)
for m, label in (
    ("a", "(a) national mean"),
    ("c", "(c) multilevel model, spatial term"),
    ("d", "(d) gradient boosting"),
    ("e", "(e) Gaussian process, all inputs"),
    ("e_lineal", "(e) Gaussian process, earlier emigration as linear mean"),
):
    say(
        PREDICT,
        f"| {label} | {{}} | {{}} | {{}}% | {{}} |",
        calc(lambda m=m: data(MDE)["modelos"][m]["ganancia_observada"], 2, sign=True),
        key(MDE, f"modelos/{m}/mde", 2),
        key(MDE, f"modelos/{m}/potencia_en_observada", 0, 100),
        key(MDE, f"modelos/{m}/de_estimacion", 2),
    )
say(PREDICT, "{} samples of 18 departments", key(MDE, "n_sim"))
say(PREDICT, "lower bound of {} department resamples", key(MDE, "n_boot"))
say(PREDICT, "it fires in {}% of samples.", key(MDE, "potencia", 0, 100))
say(PREDICT, "real gain of about {} to {} points", key(MDE, "modelos/e_lineal/mde", 1), key(MDE, "modelos/c/mde", 1))
say(PREDICT, "of (b)'s {}-point error", cell(PREDICTION, "mae_municipio", 2, modelo="b"))
say(
    PREDICT,
    "fired only {}% (boosting) to {}% (GP",
    key(MDE, "modelos/d/potencia_en_observada", 0, 100),
    key(MDE, "modelos/e_lineal/potencia_en_observada", 0, 100),
)
LOW_MDE = key(MDE, "modelos/e_lineal/mde", 2)
say(PREDICT, "**The low end, {}, is optimistic**", LOW_MDE)
say(
    PREDICT,
    "the model behind the {}, {} points at the study's own noise, and {} if the noise",
    LOW_MDE,
    *(
        cell("docs/checks/design-power/matched_detectable.csv", "realised_gain_at_80", 2, model="el", target=t)
        for t in ("published", "as_simulated")
    ),
)
say(PREDICT, "against {} on all 266", LOW_MDE)


def past(model: str, base: str = "b", version: str = "any", sign: bool = False) -> tuple[Cell, ...]:
    """Gain of a model that knows the municipality's own past; the interval as the page prints it."""
    w = {"modelo": model, "base": base, "version": version}
    return (
        cell(f"{HISTORY}/gains.csv", "gain", 2, sign=True, **w),
        *group(f"{HISTORY}/gains.csv", "lo hi", 2, sign=sign, **w),
    )


def missed(model: str) -> Cell:
    """Mean error of a model of that check, in points."""
    return cell(f"{HISTORY}/scores.csv", "mae_municipio", 2, modelo=model, version="any")


say(PREDICT, "1992\u20132002 rate | {} | \u2014 | yes |", missed("b"))
say(PREDICT, "history, alone | {} | {} ({} to {}) | yes |", missed("h"), past("h"))
say(PREDICT, "2002\u20132007 rate | {} | {} ({} to {}) | yes |", missed("hd"), past("hd"))
say(
    PREDICT,
    "both periods are left out, {} ({} to {}), and for 2009\u20132018, {} ({} to {}).",
    past("h", version="one"),
    past("h", version="w09"),
)
BETTER = tuple(
    cell(AT_BEST, "mejora_vs_b", 2, corrida="municipal-history", modelo=m, base="h") for m in ("e+h", "e_lineal+h")
)
say(
    PREDICT,
    "misses by {} points, {} ({} to {}) better than history alone, and both Gaussian processes pass the rule "
    "too (+{} and +{} at the best fits found, corrected 2026-12-26; published {} and {}); boosting, {} ({} "
    "to {}), just does not.",
    missed("c+h"),
    past("c+h", "h"),
    BETTER,
    *(cell(f"{HISTORY}/gains.csv", "gain", 2, modelo=m, base="h", version="any") for m in ("e+h", "e_lineal+h")),
    past("d+h", "h"),
)
say(PREDICT, "all 12 conditions reaches {}, so", missed("e_lineal+h"))
say(PREDICT, "from the other, the gain is {} points", cell(f"{HISTORY}/halves.csv", "gain_mean", 2, version="any"))
say(
    PREDICT,
    "Of the {} points, {} comes with the department's own 2002\u20132007 rate and {} with the municipal detail.",
    *(cell(f"{HISTORY}/gains.csv", "gain", 2, modelo=m, base="b", version="any") for m in ("h", "hd")),
    cell(f"{HISTORY}/gains.csv", "gain", 2, x=-1, modelo="hd", base="h", version="any"),
)
say(PREDICT, "carry most of it ({})", cell(f"{HISTORY}/concentration.csv", "gain_without_top_3", 2, version="any"))
say(
    PREDICT,
    "(mean rank correlation {}, {} to {}; exploratory)",
    group("docs/checks/finding3/measures.csv", "gain jack_lo jack_hi", 2, measure="rank inside departments", model="d"),
)
say(
    PREDICT,
    "keeps its association, {} ({} to {}), and it survives a Holm adjustment over six tests. Corrected for "
    "noise in the history it is {} ({} to {}).",
    group(f"{HISTORY}/associations.csv", "estimate lo hi", 2, modelo="Urban+h", version="any"),
    group(f"{HISTORY}/noise.csv", "estimate lo hi", 2, method="SIMEX, sampling noise removed", term="Urban__urbana"),
)
RUNS3 = ("sin_divididos", "ventana_2009", "cota_superior")


def in_run(run: str, model: str, columns: str = "mejora_vs_b ic_inf ic_sup") -> tuple[Cell, ...]:
    """Gain of a model in one of the three promised runs."""
    return group(SENS, columns, 2, sign=True, corrida=run, modelo=model)


STARS = {("a", 2), ("c", 0), ("c", 1), ("c", 2), ("e", 0)}
for m, label in (
    ("a", "(a) one mean"),
    ("c", "(c) logistic"),
    ("d", "(d) gradient boosting"),
    ("e", "(e) Gaussian process"),
    ("e_lineal", "(e-linear)"),
):
    ends = " | ".join("{} ({} to {})" + ("*" if (m, i) in STARS else "") for i in range(3))
    say(PREDICT, f"| {label} | {{}} ({{}} to {{}}) | {ends} |", gain(m), *(in_run(r, m) for r in RUNS3))


def at_best(run: str, model: str) -> tuple[Cell, ...]:
    """The same gain with every fold at the best answer found."""
    return group(AT_BEST, "mejora_vs_b ic_inf ic_sup", 2, sign=True, corrida=run, modelo=model, base="b")


say(PREDICT, "| no change | no change | no change | {} ({} to {})* |", at_best("cota_superior", "c"))
say(
    PREDICT,
    "| (e), corrected | {} ({} to {}) | {} ({} to {})* | {} ({} to {}) | {} ({} to {}) |",
    *(at_best(r, "e") for r in ("main", *RUNS3)),
)
say(
    PREDICT,
    "| (e-linear), corrected | no change | {} ({} to {}) | no change | {} ({} to {}) |",
    at_best("sin_divididos", "e_lineal"),
    at_best("cota_superior", "e_lineal"),
)
TOP = {"corrida": "cota_superior", "modelo": "e_lineal"}
say(
    PREDICT,
    "the largest is {} ({} to {}), model (e-linear) in the upper-bound run (published as {}, {} to {}).",
    group(AT_BEST, "mejora_vs_b ic_inf ic_sup", 2, base="b", **TOP),
    group(SENS, "mejora_vs_b ic_inf ic_sup", 2, **TOP),
)
say(
    PREDICT,
    "the sign flips in every run, from {} to between {} and {} (published as {})",
    cell(GAINS, "mejora_vs_b", 2, modelo="c"),
    cell(SENS, "mejora_vs_b", 2, corrida="ventana_2009", modelo="c"),
    cell(AT_BEST, "mejora_vs_b", 2, corrida="cota_superior", modelo="c"),
    cell(SENS, "mejora_vs_b", 2, corrida="sin_divididos", modelo="c"),
)
say(
    PREDICT,
    "its interval ends at {}, and in a second replication at {}",
    cell(AT_BEST, "ic_sup", 2, corrida="sin_divididos", modelo="e", base="b"),
    cell("docs/checks/replication-2/sensitivity_gp_starts_sin_divididos.csv", "hi", 2, model="e"),
)
say(
    PREDICT,
    "at their best the error is {} points, not {}",
    found(f"{FIT}/README.md", r"error 3\.95 -> ([\d.]+) points", 2),
    cell(PREDICTION, "mae_municipio", 2, modelo="e"),
)

# ---------------------------------------------------------------- Part 2, below the verdict
TWO = "docs/results-part2.md"
CLUSTER, COVERED = "docs/checks/cluster-intervals", "docs/checks/interval-coverage"
COMMIT, BIAS, OUTER = "docs/checks/committee", "docs/checks/bias-analysis", "docs/checks/external-validation"
GRAPHS = ("reports/espacial_estabilidad/estabilidad_delaunay.csv", "reports/espacial_estabilidad/estabilidad_knn5.csv")
RUNS_TWO, SHAPES = "reports/sensibilidad/modelos_tema.csv", "docs/checks/urban-shape"
URBAN, EARLIER, SCHOOLING, BORDER, CAPITAL = (
    "Urban__urbana",
    "emig_previa_1992_2002_pct",
    "Education",
    "dist_frontera_mx_km",
    "dist_capital_km",
)
FOUR = {
    URBAN: "Urban share",
    EARLIER: "Earlier emigration 1992\u20132002",
    SCHOOLING: "Education",
    BORDER: "Distance to the Mexican border",
}
MODEL = {
    URBAN: "Urban",
    EARLIER: "Earlier",
    SCHOOLING: "Education",
    BORDER: "Geography",
    CAPITAL: "Geography",
    "Identity__maya": "Identity",
    "Identity__idioma_maya": "Identity",
}
ONE = "{} ({} to {})"


def theirs(path: str, term: str, columns: str = "estimado ic_inf ic_sup", **where: object) -> tuple[Cell, ...]:
    """An estimate of Part 2 with its interval, from the model of its own theme."""
    return group(path, columns, 2, sign=True, modelo=MODEL.get(term, term), termino=term, **where)


def published(term: str) -> tuple[Cell, ...]:
    """The published estimate with its interval."""
    return theirs(PART2, term)


def kept(path: str, term: str, places: int = 0) -> Cell:
    """Percent of the refits that keep the sign."""
    return cell(path, "signo_estable", places, 100, modelo=MODEL.get(term, term), termino=term)


def fewer_odds(per_sd: float, step: float, sd: float) -> float:
    """Percent lower odds for a step, from a coefficient per standard deviation."""
    return 100 * (1 - math.exp(per_sd * step / sd))


def input_sd(column: str) -> float:
    """Spread of an input between development municipalities, in its own unit."""
    return float(developed()[column].std(ddof=0))


def developed():
    """The inputs of the development municipalities, with their distances."""
    t = table("data/derived/dataset_dev.csv")
    here = [c for c in table("data/derived/geo_2002.csv") if c == "muni_2002" or c not in t]
    return t.merge(table("data/derived/geo_2002.csv")[here], on="muni_2002")


def adjusted(way: str) -> dict[str, float]:
    """The p values of the 12 coefficients, as they are or adjusted by Holm or by Benjamini and Hochberg."""
    t = table(PART2)
    t = t[~t["modelo"].str.endswith("_directo")]
    p = {r.termino: math.erfc(abs(r.estimado / r.ee) / math.sqrt(2)) for r in t.itertuples()}
    names, m = sorted(p, key=p.get), len(p)
    if way == "Holm":
        steps = np.maximum.accumulate([min(1, (m - i) * p[n]) for i, n in enumerate(names)])
    elif way == "BH":
        steps = np.minimum.accumulate([p[n] * m / (i + 1) for i, n in enumerate(names)][::-1])[::-1]
    else:
        steps = [p[n] for n in names]
    return dict(zip(names, steps, strict=True))


def p_value(term: str, way: str, places: int) -> Cell:
    """One of those p values."""
    return calc(lambda: adjusted(way)[term], places)


def lowest_other(way: str) -> Cell:
    """The lowest of those p values outside the four associations, cut as a lower bound."""
    return calc(lambda: math.floor(100 * min(v for k, v in adjusted(way).items() if k not in FOUR)) / 100, 2)


ODDS2 = lambda t: calc(lambda: math.exp(rows(PART2, modelo=MODEL[t], termino=t)["estimado"].iloc[0]), 2)  # noqa: E731
say(
    TWO,
    f"| Distance to the Mexican border | total effect, within departments | {{}} km | {ONE} | {{}} | {{}}% |",
    calc(lambda: input_sd(BORDER), 1),
    published(BORDER),
    ODDS2(BORDER),
    kept(PART2, BORDER),
)
say(
    TWO,
    f"| Urban share | total effect, within departments | {{}} points | {ONE} | {{}} | {{}}% |",
    calc(urban_sd, 1),
    published(URBAN),
    ODDS2(URBAN),
    kept(PART2, URBAN),
)
say(
    TWO,
    f"| adjusted association, between 18 departments | {{}} points | {ONE} | {{}} | {{}}% |",
    calc(lambda: input_sd(EARLIER), 2),
    published(EARLIER),
    ODDS2(EARLIER),
    kept(PART2, EARLIER),
)
say(
    TWO, f"| 1 SD of the index | {ONE} | {{}} | {{}}% |", published(SCHOOLING), ODDS2(SCHOOLING), kept(PART2, SCHOOLING)
)
COEF = lambda t: rows(PART2, modelo=MODEL[t], termino=t)["estimado"].iloc[0]  # noqa: E731
FALL16, FALL20 = (
    calc(lambda: fewer_odds(COEF(BORDER), 16, input_sd(BORDER))),
    calc(lambda: fewer_odds(COEF(URBAN), 20, urban_sd())),
)
say(TWO, "16 km farther from the Mexican border has about {}% lower odds", FALL16)
say(TWO, "about {}% lower odds (the table's row is per {} points)", FALL20, calc(urban_sd, 1))


def inside(column: str) -> float:
    """Spread of an input between municipalities of one department, in its own unit."""
    t = developed()
    apart = t[column] - t.groupby("departamento")[column].transform("mean")
    return float(np.sqrt((apart**2).sum() / (len(t) - t["departamento"].nunique())))


say(
    TWO,
    "(the table's row is per {} km, the spread over all 18 departments; {} km is the spread",
    calc(lambda: input_sd(BORDER), 1),
    calc(lambda: inside(BORDER), 1),
)
MEANS = "docs/checks/replication/earlier_without_means.csv"
say(TWO, "instead of {} ({} to {}); it stays", published(EARLIER))
OTHERS = (
    ("Distance to the capital", "total effect", CAPITAL, "interval spans 0"),
    ("Maya self-identification", "total effect", "Identity__maya", "interval spans 0"),
    ("Maya language", "total effect", "Identity__idioma_maya", "interval spans 0"),
    ("Age and households", "adjusted association", "Age", "interval includes 0"),
    ("Farm work", "adjusted association", "Farm", "interval includes 0"),
    ("Services", "adjusted association", "Services", "interval spans 0"),
    ("Labour", "total effect", "Labour", "no signal"),
    ("Housing", "adjusted association", "Housing", "no signal"),
)
for label, kind, term, why in OTHERS:
    share_kept = (
        calc(
            lambda t=term: math.floor(
                100 * rows(PART2, modelo=MODEL.get(t, t), termino=t)["signo_estable"].iloc[0] + 0.5
            )
        )
        if term == "Housing"
        else kept(PART2, term)
    )
    say(TWO, f"| {label} | {kind} | {ONE} | {{}}% | {why} |", published(term), share_kept)
for term, label, places in (
    (URBAN, "Urban share", (5, 4, 4)),
    (EARLIER, FOUR[EARLIER], (4, 3, 3)),
    (SCHOOLING, "Education", (3, 2, 3)),
    (BORDER, FOUR[BORDER], (3, 2, 3)),
):
    say(
        TWO,
        f"| {label} | {{}} | {{}} | {{}} |",
        *(p_value(term, w, n) for w, n in zip(("raw", "Holm", "BH"), places, strict=True)),
    )
say(
    TWO,
    "| Every other coefficient | \u2265 {} | \u2265 {} | \u2265 {} |",
    *(lowest_other(w) for w in ("raw", "Holm", "BH")),
)
HOLM = f"{COVERED}/holm.csv"
say(
    TWO,
    "reports a finding in {}% to {}% of simulations",
    *(cell(HOLM, "any_false", 0, arm=a, test="published", rule="Holm") for a in ("none real", "none real, hard")),
)
DEPS = f"{CLUSTER}/part2_departments.csv"
for term, places in ((URBAN, (3, 2)), (EARLIER, (3, 2)), (SCHOOLING, (2, 2)), (BORDER, (2, 2))):
    jack = theirs(DEPS, term, "estimado ic_inf_jack ic_sup_jack")
    ps = (cell(DEPS, "p_jack", places[0], termino=term), cell(DEPS, "holm_jack", places[1], termino=term))
    slope = () if term == EARLIER else theirs(DEPS, term, "pendiente_aleatoria ic_inf_pa ic_sup_pa")
    say(
        TWO,
        f"| {FOUR[term]} | {ONE} | {ONE} | {{}} | {{}} |" + (f" {ONE} |" if slope else " |"),
        published(term),
        jack,
        ps,
        slope,
    )
VIEWS = f"{CLUSTER}/part2_intervals.csv"
say(
    TWO,
    "Mayan-language share, from {} to {} ({} to {}), so",
    theirs(PART2, "Identity__idioma_maya", "estimado"),
    theirs(VIEWS, "Identity__idioma_maya", vista="pendiente aleatoria, t con 17 gl"),
)
say(
    TWO,
    "Labour changes sign too, {} to {}, with",
    theirs(PART2, "Labour", "estimado"),
    theirs(DEPS, "Labour", "pendiente_aleatoria"),
)
say(TWO, "(estimated standard deviation {})", cell(DEPS, "sd_pendiente", 2, termino=URBAN))


def held(interval: str, best: str, sd: list[float], places: int = 0) -> Cell:
    """The lowest or highest share of simulated intervals of the urban share that held the truth, in percent."""
    where = {"model": "Urban", "slope_on": "input", "slope_sd": sd, "interval": interval}
    return calc(getattr(rows(f"{COVERED}/coverage.csv", **where)["coverage"], best), places)


PLAIN, LEAVE, SLOPE = "model-based, z (published)", "jackknife, t17 (later check)", "random slope, t17"
say(
    TWO,
    "contained the truth {}% of the time, and with 0.3, {}%, not 95%. Leaving out departments gave {}% to {}%.",
    held(PLAIN, "mean", [0.15]),
    held(PLAIN, "mean", [0.3]),
    held(LEAVE, "min", [0.15, 0.3]),
    held(LEAVE, "max", [0.15, 0.3]),
)
BESTP = f"{COVERED}/recommended_intervals.csv"
say(TWO, f"17 degrees of freedom: {ONE}, p = {{}}, which", theirs(BESTP, URBAN), cell(BESTP, "p", 3, termino=URBAN))
say(
    TWO,
    "is the CR2 one, {} ({} to {}), which",
    group(f"{COVERED}/border_cr2.csv", "estimado ic_inf ic_sup", 2, sign=True, termino=BORDER),
)
say(
    TWO,
    "In {}% of simulated datasets the procedure misses",
    calc(lambda: 100 - rows(HOLM, arm="four real", test="recommended", rule="Holm")["any_true"].iloc[0]),
)
for term, places in ((URBAN, 2), (EARLIER, 4), (SCHOOLING, 2), (BORDER, 2)):
    d = {"completo": 0, "sin_el_primero": 0}
    three = [
        calc(lambda t=term, v=v, k=k: data(JACK2)[t][v][k], 2, sign=True)
        for v in d
        for k in ("estimado", "ic_inf", "ic_sup")
    ]
    say(
        TWO,
        f"| {FOUR[term]} | {ONE} | {ONE} | {{}} | {{}} | {{}} |",
        *three,
        key(JACK2, f"{term}/sin_el_primero/holm", places),
        key(JACK2, f"{term}/pasan_holm"),
        key(JACK2, f"{term}/excluyen_0"),
    )
MOVED = {
    k: calc(lambda k=k: fewer_odds(data(JACK2)[URBAN]["sin_el_primero"][k], 20, urban_sd()))
    for k in ("estimado", "ic_inf", "ic_sup")
}
say(
    TWO,
    "20 points more urban has about {}% lower odds ({}% to {}%), not {}%.",
    MOVED["estimado"],
    MOVED["ic_sup"],
    MOVED["ic_inf"],
    FALL20,
)
say(TWO, "carries {}% of the jackknife variance", key(JACK2, f"{URBAN}/parte_del_primero", 0, 100))
APART = {
    v: group(
        "docs/checks/part4-jackknife/part2_views.csv",
        "estimado ic_inf ic_sup",
        2,
        sign=True,
        vista=v,
        ajuste="sin_el_primero",
    )
    for v in ("urbana_vecinos_2002", "urbana_vecinos_knn5_dev", "urbana_pendiente")
}
say(TWO, f"spatial term on both graphs, {ONE} and {ONE}, and the random slope, {ONE}.", *APART.values())
say(TWO, "At the base rate of {}%", BASE)
say(TWO, "explain the {}% lower odds.", FALL20)
say(TWO, "would have to record {}% fewer of its emigrant households", FALL20)
PER_PERSON = "docs/checks/people-target/people_target.csv"
say(
    TWO,
    f"the urban share, {ONE}, and of earlier emigration, {ONE}, now reach 0.",
    theirs(PER_PERSON, URBAN),
    theirs(PER_PERSON, EARLIER),
)


def moved_most() -> float:
    """The most that an association of the four moves when emigrants are counted per person, in percent."""
    t = rows(PER_PERSON, termino=list(FOUR))
    return float(100 * (t["estimado"] / t["publicado"] - 1).abs().max())


say(TWO, "associations move by {}% or less.", calc(moved_most))
say(
    TWO,
    "the urban share (p = {}) and earlier emigration (p = {}) keep",
    cell(f"{SHAPES}/bootstrap.csv", "mixed_p_S", 3, association="Urban"),
    cell(f"{SHAPES}/bootstrap.csv", "mixed_p_S", 3, association="Earlier"),
)
say(
    TWO,
    "with a plain pooled logit, p = {}.",
    cell(f"{SHAPES}/bootstrap.csv", "pooled_p_S", 2, association="Earlier"),
)


def gap_of(finding: str, rule: str) -> Cell:
    """Percent of difference in recording that removes an estimate, or brings its interval to no association."""

    def value() -> float:
        per_sd = rows(f"{BIAS}/tipping.csv", finding=finding, rule=rule, shape="log", w=0.29)["secant"].iloc[0]
        t = rows(f"{BIAS}/units.csv", finding=finding, rule=rule).iloc[0]
        step = 1 if finding == "Earlier" else t["step"] / t["sd_in_units"]
        return 100 * abs(math.exp(per_sd * step) - 1)

    return calc(value)


SEXES = {
    r: calc(lambda r=r: 100 * (1 - rows(f"{BIAS}/sex_tipping.csv", table="dep", correction=r)["ratio"].iloc[0]))
    for r in ("estimate", "interval")
}
say(
    TWO,
    "20 points more urban records {}% fewer ({}% by simple arithmetic) | {}% fewer |",
    gap_of("Urban", "estimate"),
    FALL20,
    gap_of("Urban", "published"),
)
say(
    TWO,
    "100% in high ones | {} points higher records {}% more |",
    calc(lambda: input_sd(EARLIER), 1),
    gap_of("Earlier", "published"),
)
say(TWO, "1 SD higher records {}% more | {}% more |", gap_of("Education", "estimate"), gap_of("Education", "published"))
say(TWO, "16 km farther records {}% fewer |", gap_of("Geography", "published"))
say(TWO, "women recorded {}% less often | {}% less often |", SEXES["estimate"], SEXES["interval"])
INCLUDED = {
    f: cell(f"{BIAS}/draws_refitted.csv", "published_includes", 0, 100, set="main", finding=f)
    for f in ("Geography", "Education")
}
say(TWO, "no association in {}% and {}% of the draws.", *INCLUDED.values())
WOMEN = {
    t: calc(
        lambda t=t: math.exp(rows("reports/probabilidades/coeficientes.csv", termino="sex2")["estimado"].iloc[0]) / t, 2
    )
    for t in (0.7, 1)
}
say(TWO, "its odds ratio is {} instead of {}.", WOMEN[0.7], WOMEN[1])
say(
    TWO,
    "would give {} ({} to {}), computed after.",
    *(cell(f"{BIAS}/mexican_ratio.csv", c, 2) for c in ("estimado", "ic_inf", "ic_sup")),
)
say(TWO, "base rate {}%. The locked test", BASE)


def hard(interval: str, best: str) -> Cell:
    """The lowest or highest share of intervals that held the truth in the four harder cases, in percent."""
    path = f"{COVERED}/coverage_extended.csv"
    return calc(getattr(rows(path, interval=interval).query("arm != 'plain'")["coverage"], best))


def stressed(arm: str) -> Cell:
    """The share of random-slope intervals that held the truth in one stressed case, in percent."""
    return calc(rows(f"{COVERED}/coverage_stress.csv", arm=arm, interval=SLOPE)["coverage"].mean)


say(
    TWO,
    "contained the truth {}% to {}% of the time, and the published one {}% to {}%.",
    hard(SLOPE, "min"),
    hard(SLOPE, "max"),
    hard(PLAIN, "min"),
    hard(PLAIN, "max"),
)
say(TWO, "it covers only {}% in the hard cases", stressed("border all three"))
say(TWO, "falls to {}% or {}%.", stressed("urban alike slopes 0.3"), stressed("urban alike slopes 0.6"))
say(TWO, "from a Guatemalan survey, give {}% to {}%.", *ROUGH)
say(TWO, "and {}% for the one with a random slope", GAP_NEEDED)
say(TWO, "a wider gap: {}.", RETURNED)
say(
    TWO,
    "over 2016\u20132019: {} for everyone, even families with nobody left to list them, and {} for non-citizens "
    "with no spouse there (groups chosen after the figures were read). But in 2018 people living there without a "
    "spouse, partner, parent or child give about {}, close to the census",
    survey("everyone"),
    survey("noncitizens, no spouse at home"),
    FINER,
)
say(
    TWO,
    "(women recorded at {} times the men's rate, against {} in Mexico), and about as uneven for non-citizens with no "
    "spouse there ({}).",
    calc(lambda: number(ODDS[0]) / number(survey("everyone")), 2),
    found(f"{BIAS}/README.md", r"That is a recording ratio of ([\d.]+)", 2),
    calc(lambda: number(ODDS[0]) / number(survey("noncitizens, no spouse at home")), 2),
)
STRONG = "docs/checks/interval-coverage/README.md"
say(
    TWO,
    "({} against {} log-odds per standard deviation within departments, at a correlation of {})",
    found(STRONG, r"\| 0\.5, all of it \| ([\d.]+) \|", 2),
    found(STRONG, r"within departments is ([\d.]+) \(the urban", 2),
    found(STRONG, r"\| ([\d.]+), all of it \| 0\.44 \|", 1),
)
say(TWO, "do not clearly: {} to {}. Returns", whole("min"), whole("max"))
SIMULATED = f"{COMMIT}/simulation.csv"
say(TWO, "that makes the whole {}, the urban share still", theirs(PART2, URBAN, "estimado"))
NEEDS = {w: calc(lambda w=w: abs(rows(SIMULATED, world=w)["effect_per_sd"].iloc[0]), 2) for w in (2, 5)}
say(TWO, "to be strong: {} to {} log-odds per SD", NEEDS[2], NEEDS[5])
BENT, ON_MAP = "reports/residuos/curvatura.csv", "reports/residuos/moran.csv"
say(
    TWO,
    "education (p = {}), housing (p = {}) and the urban share (p = {}) bend downward at their high end "
    "(Holm {}, {} and {}).",
    *(cell(BENT, "p_cuadrado", p, modelo=t) for t, p in (("Education", 3), ("Housing", 3), ("Urban", 2))),
    *(cell(BENT, "p_holm", 2, modelo=t) for t in ("Education", "Housing", "Urban")),
)
say(
    TWO,
    "(Moran's I {} to {}, p = {} each)",
    *(calc(lambda b=b: getattr(table(ON_MAP)["moran_i"], b)(), 2) for b in ("min", "max")),
    calc(table(ON_MAP)["p_permutacion"].max, 3),
)
MORANS = {
    g: (
        key(f"reports/{g}/moran.json", "moran_i", 2),
        key(f"reports/{g}/moran.json", "p_permutacion", 3),
        key(f"reports/{g}/moran.json", "enlaces"),
    )
    for g in ("espacial", "espacial_knn5")
}
say(
    TWO,
    "is {} (expected under no correlation \u2212{}; permutation p = {}, 999 permutations, {} neighbour links",
    MORANS["espacial"][0],
    calc(lambda: 1 / (data("reports/espacial/moran.json")["municipios"] - 1), 3),
    *MORANS["espacial"][1:],
)
say(TWO, "- **Moran's I:** {} (p = {}, 999 permutations;", *MORANS["espacial_knn5"][:2])


def sign_share(best: str) -> float:
    """The lowest share of refits that keep the sign of a Part 2 finding, on both graphs, in percent; or its rest."""
    low = 100 * min(rows(g, termino=list(FOUR))["signo_estable"].min() for g in GRAPHS)
    return low if best == "low" else 100 - low


say(
    TWO,
    "keeps its sign in at least {}% of the department subsets on both graphs (so up to {}% of refits do flip",
    calc(lambda: sign_share("low"), 1),
    calc(lambda: sign_share("rest"), 1),
)
say(
    TWO,
    "the lower bounds are {} (Delaunay) and {} (k = 5)",
    *(cell(g, "ic_inf", 2, sign=True, termino=CAPITAL) for g in GRAPHS),
)
TOPS, WEIGHTS = "docs/checks/theme-gains/gains.csv", "docs/checks/theme-gains/loadings.csv"
say(
    TWO,
    "households, {} points ({} to {}). Gains under",
    group(TOPS, "gain lo hi", 2, sign=True, table="add", model="b+Age"),
)
say(
    TWO,
    "about {} to {} points could be missed.",
    *(calc(lambda b=b: getattr(rows(TOPS, table="add")["mde"], b)(), 1) for b in ("min", "max")),
)
say(
    TWO,
    "mislead: {}% of the labour index",
    calc(rows(WEIGHTS, theme="Labour", variable=["tasa_actividad", "actividad_mujeres"])["weight_pct"].sum),
)
say(
    TWO,
    "aged 18 to 59 ({}%) more than household size ({}%).",
    *(cell(WEIGHTS, "weight_pct", 0, theme="Age", variable=v) for v in ("edad_18_59", "tamano_hogar")),
)

# ---------------------------------------------------------------- Part 4, below the verdict
FOURTH = "docs/results-part4.md"
SCORED, TENTHS = "reports/part4_comparacion/puntajes.csv", "reports/part4_comparacion/fiabilidad.csv"
RATES4, FIRST_MAP = "reports/probabilidades/resumen.json", "reports/probabilidades_prereg/resumen.json"
AUDITED, SPREAD, HELD_OUT = (
    f"docs/checks/part4/{f}.txt" for f in ("audit_checks", "refit_spread", "heldout_departments")
)
FIXED4, STRONGER, HELD4 = "docs/checks/part4-variance", "docs/checks/part4-robustness", "docs/checks/part4-coverage"
JACK4, NARROW, NOT_ADDED = "docs/checks/part4-jackknife", "docs/checks/rates-coverage", "reports/robustez"
OPENED, ODDS4 = "reports/part4_bloqueados", "reports/probabilidades/coeficientes.csv"
RAW, MAPPED = "original", "recalibrado"


def comma(path: str, pattern: str) -> Cell:
    """A count that a text output prints with commas."""
    return calc(lambda: float(re.findall(pattern, (ROOT / path).read_text(encoding="utf-8"))[0].replace(",", "")))


def crossing(number: int) -> str:
    """The file of the published rates of one crossing."""
    return f"reports/probabilidades/cruce_{number}.csv"


def lost(model: str, version: str) -> float:
    """The log loss of a model of the bake-off."""
    return rows(SCORED, modelo=model, version=version)["log_loss"].iloc[0]


def off(value: float, base: float) -> float:
    """Percent above (or, without its sign, below) a base."""
    return 100 * abs(value / base - 1)


def predicted_over_observed(model: str, version: str, best: str) -> Cell:
    """The lowest or highest ratio of predicted to observed over the ten groups of the reliability table."""

    def value() -> float:
        t = rows(TENTHS, modelo=model)
        t = t[t["version"] == version]
        return getattr(t["pct_predicho"] / t["pct_observado"], best)()

    return calc(value, 2)


say(
    FOURTH,
    "lowest log loss** before recalibration, {}% below",
    calc(lambda: off(lost("mlp", RAW), lost("logistica", RAW)), 1),
)
say(FOURTH, "intercept worse ({}).", cell(SCORED, "intercepto", 3, modelo="mlp", version=MAPPED))
say(
    FOURTH,
    "slightly worse** ({} to {}, +{}%)",
    *(cell(SCORED, "log_loss", 6, modelo="logistica", version=v) for v in (RAW, MAPPED)),
    calc(lambda: off(lost("logistica", MAPPED), lost("logistica", RAW)), 1),
)
ALL_YEARS = r"\[\(False, (\d+), (\d+)\)"
LEFT, LIVED = found(AUDITED, r"\[\(False, \d+, (\d+)\)", 0), found(AUDITED, r"\[\(False, (\d+), \d+\)", 0)
FOLDS = calc(lambda: rows(TENTHS, modelo="logistica").eval("persona_anios * pct_predicho / 100").sum())
number = lambda c: float(c().replace(",", ""))  # noqa: E731
say(FOURTH, "Departures are rare ({}% a year)", calc(lambda: 100 * number(LEFT) / number(LIVED), 2))
say(
    FOURTH,
    "group 10 the highest, about {} million person-years each",
    calc(lambda: table(TENTHS)["persona_anios"].mean() / 1e6, 1),
)
say(
    FOURTH,
    "its predictions are {} to {} times the observed rate in every group",
    *(predicted_over_observed("logistica", MAPPED, b) for b in ("min", "max")),
)


def top_tenth(model: str) -> Cell:
    """Predicted over observed in the tenth with the highest predictions."""
    t = {"modelo": model, "version": MAPPED, "grupo": 10}

    def value() -> float:
        r = rows(TENTHS, **t).iloc[0]
        return r["pct_predicho"] / r["pct_observado"]

    return calc(value, 2)


say(
    FOURTH,
    "boosting predicts {} times the observed rate and the MLP ensemble {} times.",
    top_tenth("boosting"),
    top_tenth("mlp"),
)
EXPECTED = found(AUDITED, r"A2 expected events 2008-2017 from final_p: (\d+)", 0)
SEEN4 = key(RATES4, "eventos_ventana")
UNDER4 = calc(lambda: off(number(EXPECTED), number(SEEN4)), 1)
say(FOURTH, "which expects {}% too few", UNDER4)
say(
    FOURTH,
    "departures (\u2212{}%). The text below is as published.",
    calc(lambda: off(data(f"{FIXED4}/resumen.json")["salidas_esperadas_2008_2017"], number(SEEN4)), 1),
)
first_map = lambda: sum(rows("reports/probabilidades_prereg/cruce_1.csv").eval("persona_anios * p_modelo"))  # noqa: E731
FIRST_TOTAL, FIRST_OVER = calc(first_map), calc(lambda: off(first_map(), number(SEEN4)))
say(
    FOURTH,
    "it predicted **{}** departures in 2008\u20132017 against **{}** observed (+{}%)",
    FIRST_TOTAL,
    SEEN4,
    FIRST_OVER,
)
say(
    FOURTH,
    "observed departures were {} times (department 16) to {} times (department 7) the",
    *(found(HELD_OUT, rf"\n{d} .* ([\d.]+)\n", 2) for d in (16, 7)),
)
say(FOURTH, "one of the three drawn, was {} times", found(HELD_OUT, r"\n14 .* ([\d.]+)\n", 2))
POOLED = tuple(calc(lambda i=i: data(RATES4)["mapa"][i], 3) for i in (0, 1))
say(
    FOURTH,
    "a = {}, b = {}. With it the model predicts **{}** departures against {} observed (\u2212{}%)",
    *POOLED,
    EXPECTED,
    SEEN4,
    UNDER4,
)
say(FOURTH, "so its result ({}, close to the observed total)", EXPECTED)


def one_out(best: str) -> float:
    """The lowest or highest total expected when the map is fitted without one department."""
    text = (ROOT / AUDITED).read_text(encoding="utf-8")
    return getattr(np, best)([float(n.replace(",", "")) for n in re.findall(r"C6 map .* ([\d,]+)\n", text)])


OUT_BY = {b: calc(lambda b=b: off(one_out(b), number(EXPECTED)), 1) for b in ("min", "max")}
say(
    FOURTH,
    "{} (without department 14) to {} (without department 16) expected departures, {}% below to {}% above {} "
    "and all below the observed {}",
    *(calc(lambda b=b: one_out(b)) for b in ("min", "max")),
    *OUT_BY.values(),
    EXPECTED,
    SEEN4,
)
say(
    FOURTH,
    "| Map (a, b) | {}, {} | {}, {} |",
    *(calc(lambda i=i: data(FIRST_MAP)["mapa"][i], 3) for i in (0, 1)),
    *POOLED,
)
say(FOURTH, "| {} (+{}%) | {} (\u2212{}%) |", FIRST_TOTAL, FIRST_OVER, EXPECTED, UNDER4)


def inside_by_table(folder: str, best: str) -> Cell:
    """The lowest or highest share of cells, by table, whose observed rate is in the interval, in percent."""

    def value() -> float:
        shares = []
        for n in range(1, 9):
            t = table(f"reports/{folder}/cruce_{n}.csv").dropna(subset=["tasa_observada", "p_modelo"])
            shares.append(100 * t["tasa_observada"].between(t["ic_inf"], t["ic_sup"]).mean())
        return getattr(np, best)(shares)

    return calc(value)


say(
    FOURTH,
    "| from {}% to {}%, by table | from {}% to {}%, by table |",
    *(inside_by_table(f, b) for f in ("probabilidades_prereg", "probabilidades") for b in ("min", "max")),
)
WIDTHS = f"{FIXED4}/intervalos.csv"
say(FOURTH, "move by at most {}%, and every published rate", calc(largest_shift, 1))
say(
    FOURTH,
    "at most {}% narrower or {}% wider than the published one; {} of {} have",
    *(calc(lambda b=b: off(getattr(table(WIDTHS)["ancho_mediana"], b)(), 1)) for b in ("min", "max")),
    *(calc(lambda c=c: table(WIDTHS)[c].sum()) for c in ("cambiados", "celdas")),
)
say(FOURTH, "uncertainty (\u2212{}% to +{}% in total departures", *OUT_BY.values())
say(FOURTH, "between maps (+{}% with the pre-registered one)", FIRST_OVER)
AS_PUBLISHED, CAUTIOUS = "refits, percentile (published procedure)", "model, departments left out, few t"


def simulated(interval: str, best: str, column: str = "coverage", heavy: bool = False) -> Cell:
    """The lowest or highest share held over the settings that decide, in percent; the one with extreme places apart."""

    def value() -> float:
        arms = rows(f"{NARROW}/checks.csv", decides=True)["arm"]
        t = rows(f"{NARROW}/coverage.csv", arm=list(arms), interval=interval, crossing="1 to 7")
        t = t[t["truth"].isin(["these 18 departments", "departments like them"])]
        apart = (t["arm"] == "heavy") & (t["truth"] == "departments like them")
        return getattr(t[apart if heavy else ~apart][column], best)()

    return calc(value)


say(
    FOURTH,
    "held the true rate about {}% to {}% of the time, not 95%, and {}% for",
    simulated(AS_PUBLISHED, "min"),
    simulated(AS_PUBLISHED, "max"),
    simulated(AS_PUBLISHED, "min", heavy=True),
)
say(
    FOURTH,
    "held the average rate in {}% to {}% of cases in five of six settings and {}% in the sixth, where a few "
    "places are extreme, and less for some single groups ({}% for the worst one",
    simulated(CAUTIOUS, "min"),
    simulated(CAUTIOUS, "max"),
    simulated(CAUTIOUS, "min", heavy=True),
    simulated(CAUTIOUS, "min", "lowest_group", heavy=True),
)


def yearly(number: int, column: str, places: int = 2, **where: object) -> Cell:
    """An observed or modelled rate a year of one crossing, in percent, all its rows weighted by person-years."""

    def value() -> float:
        t = rows(crossing(number), **where)
        return 100 * (t[column] * t["persona_anios"]).sum() / t["persona_anios"].sum()

    return calc(value, places)


say(FOURTH, "Men aged 15\u201329 left at about {}% a year", yearly(1, "tasa_observada", 1, sex=1, age_b=[15, 20, 25]))
say(FOURTH, "men left at about {}% a year", yearly(1, "tasa_observada", 2, sex=1, age_b=45))
SAW, MODELLED = "tasa_observada", "p_modelo"
say(
    FOURTH,
    "fell from {}% in 2008 to {}% in 2009, then rose to {}% in 2016 (model {}%, {}%, {}%)",
    *(yearly(7, c, sex=1, t=y) for c in (SAW, MODELLED) for y in (2008, 2009, 2016)),
)
say(
    FOURTH,
    "rural men 15\u201319 left at {}% a year against {}% for urban men of the same age; the model gives {}% and {}%.",
    *(yearly(2, c, sex=1, age_g="15-19", area=a) for c in (SAW, MODELLED) for a in (2, 1)),
)


def skewed(part: float) -> Cell:
    """Percent of the published intervals whose rate lies in their lowest part."""

    def value() -> float:
        t = pd.concat([table(crossing(n)) for n in range(1, 9)]).dropna(subset=["p_modelo"])
        return 100 * ((t["p_modelo"] - t["ic_inf"]) / (t["ic_sup"] - t["ic_inf"]) < part).mean()

    return calc(value)


say(
    FOURTH,
    "{}% have the point estimate in their lowest 25%, and {}% below their midpoint",
    skewed(0.25),
    skewed(0.5),
)
say(
    FOURTH,
    "predict a median of {} departures (2.5th\u201397.5th percentile {} to {};",
    *(comma(SPREAD, p) for p in (r"median ([\d,]+);", r"2\.5th ([\d,]+);", r"97\.5th ([\d,]+);")),
)
REAL = f"{HELD4}/real_intervals.csv"
say(FOURTH, "passes Holm (lowest p = {})", calc(rows(REAL, interval="slope may differ, t17")["holm"].min, 2))
JACKKNIFED = f"{JACK4}/resumen.json"
say(
    FOURTH,
    "the smallest Holm p is {}. Added on 2026-12-26: a second program gives the same verdicts, with {} as the smallest",
    calc(table(f"{FIXED4}/coeficientes.csv")["holm"].min, 2),
    key(JACKKNIFED, "principal/holm_minimo", 2),
)
WITHOUT_IT = calc(lambda: rows(f"{JACK4}/influencia.csv", termino=URBAN, puesto=1)["or_sin_el"].iloc[0], 2)
say(
    FOURTH,
    "without it the odds ratio is {} instead of {} and it no longer survives (Holm p = {})",
    WITHOUT_IT,
    cell(f"{FIXED4}/coeficientes.csv", "or", 2, termino=URBAN),
    key(JACKKNIFED, f"influencia/{URBAN}/holm_sin_el_primero", 2),
)
B = calc(lambda: data(RATES4)["mapa"][1], 3)
say(
    FOURTH,
    "log odds ratio by b = {}, so each odds ratio after the map is its value here raised to {} (for example, women",
    B,
    B,
)
SURVEYED = {
    s: cell(f"{OUTER}/sex.csv", "women_share", 1, 100, source=s)
    for s in ("ACS 2018, entered 2008-2018, aged 10-59 (chosen after it was read)",)
}
say(
    FOURTH,
    "The published {} stays in the tables. In the US survey, {}% of the Guatemalans",
    ODDS[0],
    *SURVEYED.values(),
)


def odds4(term: str, places: int = 2) -> tuple[Cell, ...]:
    """A published odds ratio of Part 4 with its interval."""
    return group(ODDS4, "or or_inf or_sup", places, termino=term)


for label, term in (
    ("Woman | man", "sex2"),
    ("Maya, Spanish-speaking household | Maya, Mayan-speaking", "ident2"),
    ("3 or more children under 10 | none", "kids_b3+"),
):
    say(FOURTH, f"| {label} | {{}} ({{}}\u2013{{}}) | |", odds4(term))
say(FOURTH, "so the odds ratio of {} is shaped", cell(ODDS4, "or", 1, termino="size_b5-6"))
say(
    FOURTH,
    "same risk set ({} person-years and {} departures",
    *keys(f"{NOT_ADDED}/sin_reagregar_resumen.json", "persona_anios_ventana; eventos_ventana"),
)
say(
    FOURTH,
    "fall from {} to {} departures per 1,000",
    *(cell(f"{NOT_ADDED}/sin_reagregar_tasas_crudas.csv", "por_mil", 2, tamano=t) for t in ("1-2", "7+")),
)
COUNTS = f"{NOT_ADDED}/sin_reagregar_comparacion.csv"
say(
    FOURTH,
    "Children reverse too ({} and {} against {} and {})",
    *(cell(COUNTS, c, 2, termino=t) for c in ("or_sin", "or_con") for t in ("kids_b1-2", "kids_b3+")),
)
say(
    FOURTH,
    "of 2016 against 2008 is {} without the add-back",
    cell(f"{NOT_ADDED}/sin_reagregar_coeficientes.csv", "or", 2, termino="t2016"),
)
FITTED = f"{STRONGER}/coeficientes.csv"
FOUR_TERMS = ("emig_previa_1992_2002_pct", "Education", "Farm", URBAN)


def adjusted4(run: str, term: str, places: int = 2, fit: str = "corregido") -> Cell:
    """The Holm p of a municipal input in one robustness run, with the model's own intervals."""
    return cell(FITTED, "holm", places, corrida=run, ajuste=fit, termino=term)


say(
    FOURTH,
    "earlier emigration (Holm p = {}), education (p = {}), farm work (p = {}) and the urban share (p = {}) survive",
    *(adjusted4("sin", t, n) for t, n in zip(FOUR_TERMS, (2, 2, 2, 3), strict=True)),
)
say(
    FOURTH,
    "gave services {}, housing {} and the urban share {}.",
    *(adjusted4("sin", t, 2, "publicado") for t in ("Services", "Housing", URBAN)),
)
say(
    FOURTH,
    "the education index (p = {}) and the farm-work index (p = {}) survive",
    adjusted4("main", "Education", 3, "publicado"),
    adjusted4("main", "Farm", 4, "publicado"),
)
say(
    FOURTH,
    "urban share (p = {}), services (p = {}) and housing (p = {}) do not",
    *(adjusted4("main", t, 2, "publicado") for t in (URBAN, "Services", "Housing")),
)
EACH = tuple(cell(f"{JACK4}/pendientes.csv", c, 2, termino="sex2") for c in ("or", "or_inf", "or_sup"))
ENDS = ODDS[1:]
say(
    FOURTH,
    "women's odds were {} times men's; in the average department, {} times ({}\u2013{}). In simulations the "
    "leave-out interval ({}\u2013{})",
    ODDS[0],
    EACH,
    ENDS,
)


def of_women(differ: bool, best: str) -> Cell:
    """How often the leave-out interval holds the average gap between women and men, over the arms that decide."""
    arms = ["c", "c_two", "c_match", "g_tied"] if differ else ["a", "b_low", "b_high", "d"]
    t = rows(f"{HELD4}/coverage.csv", arm=arms, interval="departments left out, t17", term="sex2")
    return calc(getattr(t["coverage"], best))


say(
    FOURTH,
    "held the average department's gap {}% to {}% of the time in the four deciding runs where the gap differs by "
    "department, partly because it is centred on the pooled gap, and {}% to {}% in the four where it does not.",
    *(of_women(differ, best) for differ in (True, False) for best in ("min", "max")),
)


def differing(what: str, interval: str, best: str, column: str = "percent", path: str = f"{HELD4}/holm.csv") -> float:
    """The lowest or highest percent over the simulated settings whose associations differ by department."""
    return getattr(rows(path, arm=["c", "c_two", "e_slopes", "c_match"], what=what, interval=interval)[column], best)()


NONE_REAL = "a false finding if nothing were real (estimates minus truth)"
say(
    FOURTH,
    "declared something in {}% to {}% of datasets",
    *(calc(lambda b=b: differing(NONE_REAL, "model, normal", b)) for b in ("min", "max")),
)
say(
    FOURTH,
    "in {}% of datasets the better test would still find none of the four",
    calc(
        lambda: (
            100
            - rows(
                f"{HELD4}/holm.csv",
                arm="c_match",
                interval="slope may differ, t17",
                what="at least one of the published four",
            )["percent"].iloc[0]
        )
    ),
)
LEFT_OUT = f"{FIXED4}/coeficientes.csv"
say(
    FOURTH,
    'households of "other" identity ({}; now {} to {})',
    group(LEFT_OUT, "or or_inf or_sup", 2, termino="ident4"),
)
say(FOURTH, "age band ({}; now {} to {})", group(LEFT_OUT, "or or_inf or_sup", 2, termino="age_b55"))
EXTENDED = {"corrida": "ext", "termino": "Education"}
say(
    FOURTH,
    "education ({}, {} to {}; Holm p = {})",
    group(f"{JACK4}/laterales.csv", "or or_inf or_sup", 2, **EXTENDED),
    cell(f"{JACK4}/laterales.csv", "holm", 3, **EXTENDED),
)
SLOPES4 = f"{FIXED4}/pendientes.csv"
say(FOURTH, "They are {} and {}.", *(cell(SLOPES4, "sd_pendiente", 2, termino=t) for t in ("Farm", URBAN)))
RATIOS = f"{STRONGER}/razones.csv"


def moved(run: str, best: str, crossings: list[int]) -> Cell:
    """The most that the rates of one robustness run fall or rise against the main run, in percent."""
    side = {"min": "corregido_min", "max": "corregido_max"}[best]
    return calc(
        lambda: off(getattr(rows(RATIOS, corrida=run, grupos="todas", cruce=crossings)[side], best)(), 1),
        0 if run == "b" else 1,
    )


GROUPED, BY_ORIGIN = [1, 2, 5, 6, 7], [3, 4]
BY_DEPARTMENT = (
    calc(lambda b=b: getattr(rows(RATIOS, corrida="b", cruce=8, grupos="todas")[f"corregido_{b}"], b)(), 2)
    for b in ("min", "max")
)
say(
    FOURTH,
    "| {}% to {}% higher in crossings 1, 2, 5, 6 and 7; "
    '{}% to {}% higher in crossings 3 and 4, "other" identity '
    "households included; {} to {} times by department;",
    *(moved("b", b, g) for g in (GROUPED, BY_ORIGIN) for b in ("min", "max")),
    *BY_DEPARTMENT,
)
say(
    FOURTH,
    "| from {}% lower to {}% higher (crossings 1 and 2) | | Extended",
    *(moved("sens", b, [1, 2]) for b in ("min", "max")),
)
say(
    FOURTH,
    "| from {}% lower to {}% higher (crossings 1 and 2) | **What",
    *(moved("ext", b, [1, 2]) for b in ("min", "max")),
)
SCHOOLED = f"{NOT_ADDED}/extendido_logistica_cruce_9.csv"
YOUNG = {"sex": 1, "age_g": "20-29"}
MODEL9 = (
    cell(f"{STRONGER}/tasas.csv", "corregido", 2, 100, corrida="ext", cruce=9, grupo=f"sex=1|age_g=20-29|school={n}")
    for n in (1, 3)
)
say(
    FOURTH,
    "left at {}% a year, against {}% where an adult had secondary school or more (model {}% and {}%)",
    *(cell(SCHOOLED, SAW, 2, 100, school=n, **YOUNG) for n in (1, 3)),
    *MODEL9,
)
NO_ADULT = {"sex": 1, "age_g": "30-44", "school": 9}
say(
    FOURTH,
    "shows {}% a year on {} person-years",
    cell(SCHOOLED, SAW, 1, 100, **NO_ADULT),
    cell(SCHOOLED, "persona_anios", 0, **NO_ADULT),
)
LOCK = f"{OPENED}/bloqueados.json"
say(FOURTH, "{} cells, {} person-years, {} departures in 2008\u20132018", *keys(LOCK, "celdas; persona_anios; eventos"))
say(FOURTH, "| Calibration slope | {} |", key(LOCK, "pendiente", 2))
say(FOURTH, "| Calibration intercept | {} |", key(LOCK, "intercepto", 3))
say(
    FOURTH,
    "| Log loss per person-year | {} | (development held-out, with the pre-registered per-fold maps: {};",
    key(LOCK, "log_loss", 6),
    cell(SCORED, "log_loss", 6, modelo="logistica", version=MAPPED),
)
OPEN_RATES = f"{OPENED}/bloqueados_cruce_1.csv"


def pooled_miss() -> float:
    """Percent by which the model falls short of the departures of the four locked departments together."""
    t = table(OPEN_RATES)
    return off((t["p_modelo"] * t["persona_anios"]).sum(), t["eventos"].sum())


say(FOURTH, "under-predicts by \u2212{}% (\u2212{}% in development)", calc(pooled_miss, 1), UNDER4)


def by_age(sex: int, ages: range, best: str) -> Cell:
    """The lowest or highest ratio of model to observed over some ages, in the four locked departments together."""

    def value() -> float:
        t = rows(OPEN_RATES, sex=sex, age_b=list(ages))
        return getattr(t["p_modelo"] / t["tasa_observada"], best)()

    return calc(value, 2)


ENDS_OF = ("min", "max")
say(FOURTH, "men 15\u201329 are under-predicted ({} to {} times)", *(by_age(1, range(15, 30, 5), b) for b in ENDS_OF))
say(FOURTH, "women 15\u201324 too ({} to {} times)", *(by_age(2, range(15, 25, 5), b) for b in ENDS_OF))
say(
    FOURTH,
    "over-predicted {} times, women from 30\u201334 on {} to {} times",
    by_age(1, range(10, 15, 5), "min"),
    *(by_age(2, range(30, 60, 5), b) for b in ENDS_OF),
)
say(FOURTH, "and men from 45\u201349 on {} to {} times", *(by_age(1, range(45, 60, 5), b) for b in ENDS_OF))
say(
    FOURTH, "(held out, {} to {} times the prediction)", *(found(HELD_OUT, rf"\n{d} .* ([\d.]+)\n", 2) for d in (16, 7))
)
say(
    FOURTH,
    "logistic model expects {} departures against {} observed, {}% too many",
    FOLDS,
    LEFT,
    calc(lambda: off(number(FOLDS), number(LEFT)), 1),
)
say(
    FOURTH,
    "the 20 imputations differ by up to {}% (crossing 1) and up to {}% (crossings 2 to 8)",
    key(f"{STRONGER}/resumen.json", "corrida b/1/diferencia_maxima_entre_imputaciones", 1, 100),
    calc(
        lambda: max(
            100 * data(f"{STRONGER}/resumen.json")["corrida b"][str(n)]["diferencia_maxima_entre_imputaciones"]
            for n in range(2, 9)
        ),
        1,
    ),
)


def own_gap(best: str) -> Cell:
    """The lowest or highest share held by the leave-out interval of women against men, where their gap may differ."""
    where = {"arm": ["c", "c_two", "g_tied"], "term": "sex2", "interval": "departments left out, t17"}
    return calc(getattr(rows(f"{HELD4}/coverage.csv", **where)["coverage"], best))


say(FOURTH, "held the average department's gap {}% to {}% of the time", own_gap("min"), own_gap("max"))


def flips_corrected() -> float:
    """Percent of the Delaunay refits that keep the sign of earlier emigration, those that stopped early redone."""
    trace = "docs/checks/replication-2/trace_mgcv.csv"
    published = rows(GRAPHS[0], modelo="Earlier", termino=EARLIER).iloc[0]
    wrong_sign = len(rows(trace, graph="delaunay", term="previa", sign_differs=True))
    return 100 * (published["signo_estable"] + wrong_sign / published["ajustes_ok"])


FLIPS = calc(flips_corrected, 1)
say(TWO, "on Delaunay the share is {}%, not {}%;", FLIPS, kept(GRAPHS[0], EARLIER))
say(
    TWO,
    "missing {} more households in every 100 in a place 20 points",
    calc(lambda: base_rate() * number(FALL20) / 100, 1),
)
say(
    TWO,
    "women's odds were {} times men's ({} to {}) in the model (2008\u20132018), {} in the published rates",
    ODDS,
    AFTER,
)
say(MUNIS, "(Maya identity and Mayan language r = {}; services", calc(maya_with_language, 2))


def wilson_upper(wrong_cells: int, cells: int) -> float:
    """The upper end of a Wilson 95% interval."""
    z, p = 1.959964, wrong_cells / cells
    return (p + z * z / (2 * cells) + z * math.sqrt(p * (1 - p) / cells + z * z / (4 * cells**2))) / (1 + z * z / cells)


say(NETWORK, "or 1.04%, upper end {}%", calc(lambda: 100 * wilson_upper(26, 2500), 2))

WOMEN4 = (
    "**The row for women, against outside sources (added 2026-12-26, computed after).** Among people whom households "
    "listed as having left and still being abroad, women's odds were {} times men's ({} to {}) in the model "
    "(2008\u20132018), {} in the published rates (2008\u20132017). One US survey points to a narrower gap over "
    "2016\u20132019: {} for everyone, even families with nobody left to list them, and {} for non-citizens with no "
    "spouse there (groups chosen after the figures were read). But in 2018 people living there without a spouse, "
    "partner, parent or child give about {}, close to the census (exploratory, one survey year; living so may itself "
    "select men). Border "
    "arrests, returns from Mexico and a remittance survey, each taken whole, do not clearly: {} to {}. Returns from "
    "the United States point the other way, to a wider gap: {}."
)
SURVEY4 = (survey("everyone"), survey("noncitizens, no spouse at home"))
say(FOURTH, WOMEN4, ODDS, AFTER, SURVEY4, FINER, whole("min"), whole("max"), RETURNED)
SHARPER = cell(
    "docs/checks/external-validation/sensitivity.csv",
    "undercount_recent",
    2,
    group="noncitizens, no spouse at home",
    survey="2016-2019 pooled",
)
say(
    FOURTH,
    "For the groups compared first, the survey's own figure runs from {} (non-citizens with no spouse there, "
    "2016\u20132019, if newcomers are missed most) to {} (people aged 26\u201359 in 2018, as counted)",
    SHARPER,
    cell("docs/checks/external-validation/sex.csv", "implied_or", 2, source="ACS 2018, the same, aged 26-59"),
)
say(
    FOURTH,
    "Matched to the census by age and years, those aged 26\u201359 give {}:",
    cell("docs/checks/matched-cohort/comparison.csv", "implied_from_model", 2, age_2018="26-59", reading="as counted"),
)
say(FOURTH, "The {} is an assumption: it borrows undercount rates", SHARPER)

say(
    PREDICT,
    "the test errors are {} (a), {} (b), {} (c), {} (d), {} (e) and {} (e, linear) points.",
    *(cell("reports/prueba/puntajes.csv", "mae_hogar", 1, modelo=m) for m in ("a", "b", "c", "d", "e", "e_lineal")),
)

# ---------------------------------------------------------------- Added 2026-12-31: the two graphs, the census of 2002
for row in (
    graph_row("| **Edges dropped (published)** |", "no (slope)", "edges dropped (published)"),
    graph_row("| Triangulated again (computed after) |", "yes", NEW_GRAPH["graph"]),
):
    ENTRIES.append((PREDICT, row[1], row[2]))


def gain_again(run: str, sign: bool = True) -> tuple[Cell, ...]:
    """The gain of model (c) over (b) in one run with the neighbours drawn again, with its interval."""
    return group(GRAPH, "mejora_vs_b ic_inf ic_sup", 2, sign=sign, run=run, **NEW_GRAPH)


def classes_changed() -> int:
    """Development municipalities whose class on the gap map at 90% differs between the two graphs."""
    t = rows("docs/checks/fold-graph/gap_map.csv", level=90)
    return t.loc[t["published"] != t["triangulated_again"], "municipalities"].sum()


say(
    PREDICT,
    "its gains are {} ({} to {}), {} ({} to {}) and {} ({} to {}), and it is calibrated in all three runs",
    gain_again("sin_divididos"),
    gain_again("ventana_2009"),
    gain_again("cota_superior"),
)
say(
    MUNIS,
    "{} of the {} development municipalities change class at 90%",
    calc(classes_changed),
    calc(rows("docs/checks/fold-graph/gap_map.csv", level=90)["municipalities"].sum),
)
say(MUNIS, "still beats the baseline (b) in none ({}, {} to {})", gain_again("base", sign=False))
say(
    FOURTH,
    "Households reported {} emigrants of the last ten years in it, {}% of them women",
    CENSUS_2002[1],
    CENSUS_2002[0],
)
say(
    FOURTH,
    "Our 2018 tables have {}% women among {} ({} departments, all ages, left in 2008\u20132018); UNDP gives {}%",
    CENSUS_2002[2:],
    cell(f"{OUTSIDE}/sources.csv", "value", 1, id="census_22", sex="women"),
)

say(
    SCANNED,
    "of the {} other published values of those departments, which no emigration model uses, {} were read the same way. "
    "None was found wrong, {} are unsettled, {} of them on the blurred page 89, and {} were not read.",
    NOT_INPUTS,
    READ_TOO,
    UNSETTLED_TOO,
    UNSETTLED_89,
    calc(lambda: len(table("docs/checks/reread/left_out5.csv"))),
)

say(
    TWO,
    f"those two among them, the estimate with a random slope, the interval to quote, is {ONE}. The published kind of "
    f"interval gives {ONE}, and departments left out {ONE}, which includes 0",
    *(
        value
        for kind in ("slope may differ", "published kind", "departments left out")
        for value in group(
            "docs/checks/committee/conditions.csv",
            "estimado ic_inf ic_sup",
            2,
            sign=True,
            added="all other conditions",
            interval=kind,
        )
    ),
)

# Numbers that no committed table gives. The test only keeps them as written.
RULE = "a level, a bar or a limit fixed in advance, not a result"
ASSUMED = "an assumed value, not a result"
NO_TABLE = "no committed table: "
CODE = "printed by a committed program, no table: "
ELSEWHERE = "a figure of an outside source, quoted"
EXCEPTIONS: list[tuple[str, str, str]] = [
    (TWO, "the 95% interval excludes 0 **and** the sign holds in at least 80% of 200 refits", RULE),
    (TWO, "fit's 95% interval excludes 0 and at least 80% of the refits keep its sign", RULE),
    (TWO, "falls below the 80% sign rule", RULE),
    (TWO, "by at most 0.0004 in the 5 coefficients compared", NO_TABLE + "a comparison of two engines"),
    (TWO, "(5,000 simulated datasets per case", RULE),
    (TWO, "With a standard deviation of 0.15 it", ASSUMED),
    (TWO, "about 10% recorded in low departments, 100% in high ones", ASSUMED),
    (TWO, "about 100% recorded near, 15% far", ASSUMED),
    (TWO, "If women are recorded 30% less often, an assumption", ASSUMED),
    (TWO, "urban share and education by less than 0.001.", NO_TABLE + "the largest of two small changes"),
    (TWO, "graphs: 4,000 fits, **none failed**.", NO_TABLE + "10 models, 200 refits, 2 graphs"),
    (TWO, "a SQL query over the 4,000", NO_TABLE + "the same count"),
    (TWO, "so 2,000 fits per graph", NO_TABLE + "10 models, 200 refits"),
    (TWO, "in at least 91% of them)", NO_TABLE + "the refits by subset are not committed"),
    (TWO, "its sign holds in 79.7% of the 74 split k = 5 refits", NO_TABLE + "the refits by subset are not committed"),
    (TWO, "a 100% sign share", RULE),
    (FOURTH, "(slope 0.9\u20131.1, intercept within \u00b10.1)", RULE),
    (FOURTH, "| 0.9\u20131.1 |", RULE),
    (FOURTH, "| within \u00b10.1 |", RULE),
    (FOURTH, "(0.011030 to 0.011111)", NO_TABLE + "the scores of the 5 seeds are not committed"),
    (
        FOURTH,
        "already scores 0.001661 (computed after). The recalibrated logistic model is 0.3% below that",
        NO_TABLE + "computed once",
    ),
    (FOURTH, "(0.32 to 1.09 before recalibration)", NO_TABLE + "fiabilidad.csv holds the recalibrated models only"),
    (FOURTH, "more than 10% of the rate, and no", RULE),
    (FOURTH, "(adjusted p < 0.0001)", RULE),
    (FOURTH, "in their lowest 25%", "a cut chosen to describe the intervals"),
    (FOURTH, "(r = 0.90 in the article)", ELSEWHERE),
    (PREDICT, "at learning rate 0.05;", RULE),
    (PREDICT, "1,000 upper bound: Labour in 16 of 18 folds", RULE),
    (PREDICT, "reached its 0.01 floor in fold 9", RULE),
    (PREDICT, "rerun hit the 0.01 floor in 4 of 108 fits", RULE),
    (PREDICT, "own fold loop: 4.002887 and 3.447077,", NO_TABLE + "a check run in R; puntajes.csv has 2 decimals"),
    (PREDICT, "scale in at least 80% of the 18 folds", RULE),
    (
        PREDICT,
        "4.82%, from the sealed file and not reproducible from a clone, against 3.83% in development",
        "the first number is in the sealed file",
    ),
    (PREDICT, "(gain at least 0.5 points,", RULE),
    (
        PREDICT,
        "the bar alone gives 0.70 points, the interval alone 0.67 and both together 0.72",
        CODE + "docs/checks/second-look/detectable_gain.py",
    ),
    (
        PREDICT,
        "as if 90% of municipalities listed between 22% and 78%",
        NO_TABLE + "docs/checks/municipal-history/README.md",
    ),
    (PREDICT, "from about 9% to 91%", NO_TABLE + "docs/checks/municipal-history/README.md"),
    (MUNIS, "under the bar of 0.8)", RULE),
    (MUNIS, "(every variance over 0.01)", RULE),
    (MUNIS, "The threshold is 10% of the gain", RULE),
    (MUNIS, "services and urban share 0.79)", NO_TABLE + "the services index is not committed"),
    (MUNIS, "only when the 90% interval of the gap excludes 0", RULE),
    (MUNIS, "outside 0.8\u20131.2), and its 90% intervals", RULE),
    (MUNIS, "(bar: 0.8)", RULE),
    (MUNIS, "municipalities change class at 90%", RULE),
    (PREDICT, "| Gain over (b), 95% interval | Slope |", RULE),
    (HOMES, "is under 10% of the 1 \u2192 2 gain", RULE),
    (
        HOMES,
        "1.000 with each refit at the best of 26 long runs, as 165 of the 200 had stopped 1 to 2.5 units short",
        NO_TABLE + "docs/checks/fit-audit/README.md",
    ),
    (
        HOMES,
        "in type-3 patterns, 419,025; the same weighted by that probability, 386,013.",
        "needs household counts by pattern, not published",
    ),
    (HOMES, "so up to 24,871 of the households", NO_TABLE + "a count on the 2018 records"),
    (SCANNED, "of the 22,619 count cells on test pages", NO_TABLE + "a count over the reading sets"),
    (SCANNED, "error at most 0.5% and upper bound at most 1.0%", RULE),
    (SCANNED, "under the 90% gate", RULE),
    (SCANNED, "above the 0.5% bar", RULE),
    (SCANNED, "above the rule's 1% bar", RULE),
    (SCANNED, "against a 95% bar", RULE),
    (SCANNED, "gives 54% to 72% for the test columns and 54% to 81%", CODE + "docs/checks/second-look/column_pages.py"),
    (SCANNED, "gives \u221224.0 to \u22128.8 points", NO_TABLE + "an interval by another method, computed once"),
    (SCANNED, "3.9% (Qwen), 2.9% (Claude) and 20.7% (whole-row)", NO_TABLE + "upper ends if the cells were corrected"),
    (NETWORK, "at most 1.0% wrong", RULE),
    (NETWORK, "at least 50% of the 209 hard cells", RULE),
    (NETWORK, "(ECE at most 0.02)", RULE),
    (NETWORK, "the tilted pages are above the plan's 3%", RULE),
    (NETWORK, "far above the plan's 3%", RULE),
    (NETWORK, "% (95% CI 56.9", RULE),
    (PREDICT, "points and its 90% coverage", RULE),
    (NETWORK, "no more than 0.1 point more error", RULE),
    (NETWORK, "(gate 0.1 point)", RULE),
    (NETWORK, "above the 1.0% bar, and the upper end is above the 1.5%", RULE),
    (NETWORK, "1.08%, still above the 1.0% bar", RULE),
    (NETWORK, "without the 2,214 cells verified by two readers", NO_TABLE + "a count over the training set"),
    (NETWORK, "fitted 128,082 digit samples", NO_TABLE + "a run log"),
    (NETWORK, "1.13 at epoch 10 of the run", NO_TABLE + "a training log"),
    (DESK, "against the 80% bar)", RULE),
    (DESK, "A property test on 3,000 random columns", RULE),
    (DESK, "3,000 random columns against M1's", RULE),
    (DESK, "of 1,063 to 4,163 tokens, median 2,363;", NO_TABLE + "measured inline, as the page says"),
    (ASKED, "1.0 on H3,", RULE),
    (BUDGET, "(expected 39.1 under the weights)", NO_TABLE + "worked out from the weights in the rule"),
    (BUDGET, "(99.9% binomial range)", RULE),
    (BUDGET, "after 1,000 tries", RULE),
    (BUDGET, '(Zacapa\'s "23" was 2.3,', "a reading error told in data/ine2002/README.md"),
    (BUDGET, "at their 1,000 upper bound", RULE),
    (BUDGET, "at its 0.01 lower bound", RULE),
]
