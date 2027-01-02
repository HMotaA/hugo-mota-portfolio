"""The list behind tests/test_published_numbers.py: each published sentence, with the committed table of each number.

One entry: the pages, the sentence with a blank for each number, and one cell per blank (table, column, decimals, row).
A number that changes in its table or on its page makes the test fail. Never change a number here to make it pass.
"""

import json
import re
import subprocess
import sys
from collections.abc import Callable
from decimal import ROUND_HALF_UP, Decimal
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
Cell = Callable[[], str]


def shown(value: float, places: int, sign: bool = False) -> str:
    """Write a number as the pages do: halves away from zero, a true minus, thousands with commas."""
    exact = Decimal(repr(round(float(value), 9))).quantize(Decimal(1).scaleb(-places), ROUND_HALF_UP)
    text = f"{exact:+,}" if sign else f"{exact:,}"
    return text.replace("-", "\u2212")


@cache
def table(path: str) -> pd.DataFrame:
    """Read one committed CSV."""
    return pd.read_csv(ROOT / path, comment="#")


@cache
def data(path: str) -> dict:
    """Read one committed JSON or YAML file."""
    text = (ROOT / path).read_text(encoding="utf-8")
    return json.loads(text) if path.endswith(".json") else yaml.safe_load(text)


def rows(path: str, **where: object) -> pd.DataFrame:
    """Return the rows of a table that match; none is an error."""
    t = table(path)
    for column, value in where.items():
        t = t[t[column].isin(value) if isinstance(value, list) else t[column] == value]
    if t.empty:
        raise LookupError(f"{path}: no row with {where}")
    return t


def cell(path: str, column: str, places: int, x: float = 1, sign: bool = False, **where: object) -> Cell:
    """One value of one row of a table, times x."""

    def read() -> str:
        found = rows(path, **where)
        if len(found) != 1:
            raise LookupError(f"{path}: {len(found)} rows with {where}")
        return shown(x * found[column].iloc[0], places, sign)

    return read


def key(path: str, name: str, places: int = 0, x: float = 1) -> Cell:
    """One value of a JSON or YAML file, by its keys joined with '/'; a list gives its length unless a "
    "place is named."""

    def read() -> str:
        value = data(path)
        for part in name.split("/"):
            value = value[int(part)] if isinstance(value, list) else value[part]
        return shown(x * (len(value) if isinstance(value, list) else value), places)

    return read


def calc(value: Callable[[], float], places: int = 0, sign: bool = False) -> Cell:
    """A number worked out from committed tables."""
    return lambda: shown(value(), places, sign)


def found(path: str, pattern: str, places: int, x: float = 1) -> Cell:
    """One number of a committed text output, by the words around it."""

    def read() -> str:
        hits = re.findall(pattern, (ROOT / path).read_text(encoding="utf-8"))
        if len(hits) != 1:
            raise LookupError(f"{path}: {len(hits)} matches of {pattern}")
        return shown(x * float(hits[0]), places)

    return read


@cache
def undercount() -> str:
    """Return what the undercount script prints from the committed tables; it has no table of its own."""
    script = ROOT / "docs/checks/undercount/undercount.py"
    return subprocess.run([sys.executable, str(script), str(ROOT)], capture_output=True, text=True, check=True).stdout  # noqa: S603


def printed(pattern: str, places: int = 0, value: Callable[[float], float] = float) -> Cell:
    """One number printed by the undercount script."""
    return lambda: shown(value(float(re.findall(pattern, undercount())[0])), places)


PREDICTION, TEST = "reports/prediccion/puntajes.csv", "reports/prueba/puntajes.csv"
GAINS, MDE = "reports/prediccion/comparacion.csv", "reports/prediccion/mde.json"
PART2, OWN = "reports/part2_models.csv", "docs/checks/municipal-history"
COMMITTEE, JACK2 = "docs/checks/committee", "docs/checks/part4-jackknife/part2.json"
VARIANCE, OUTSIDE = "docs/checks/part4-variance", "docs/checks/external-validation"
RATES, LOCKED = "reports/probabilidades/cruce_1.csv", "reports/part4_bloqueados/bloqueados_cruce_1.csv"
BOARD, GAP = "site/public/data/tablero.json", "reports/gap_map_resumen.json"
TYPES, HOMES = "reports/tipos_municipios/razon.json", "reports/tipos_hogares/cuotas.csv"
REREAD, AGENT = "docs/checks/reread/summary3.json", "results/agent/sealed.json"
SCAN, READER = "reports/extraction/scores.csv", "reports/reader/scores.csv"
COVER, MISREAD = "docs/checks/rates-coverage/coverage.csv", "docs/checks/misread-stress/at_135.csv"
UNDER, TERM = "docs/checks/committee/undercount.csv", "Urban__urbana"


def gain(model: str, places: int = 2) -> tuple[Cell, Cell, Cell]:
    """Gain over (b), signed, with its interval."""
    return tuple(cell(GAINS, c, places, sign=True, modelo=model) for c in ("mejora_vs_b", "ic_inf", "ic_sup"))


def test_gain(model: str) -> Cell:
    """Gain over (b) on the 4 test departments."""
    mae = lambda m: rows(TEST, modelo=m)["mae_municipio"].iloc[0]  # noqa: E731
    return calc(lambda: mae("b") - mae(model), 2, sign=True)


def urban_sd() -> float:
    """Spread of the urban share between development municipalities, in points."""
    t = table("data/derived/dataset_dev.csv")
    return float((100 * t["a1__urbana"] / t["a1__poblacion_total"]).std(ddof=0))


def lower(path: str, column: str, **where: object) -> Cell:
    """Percent lower odds for 20 points more urban, from a coefficient per standard deviation."""
    return calc(lambda: 100 * (1 - np.exp(rows(path, **where)[column].iloc[0] * 20 / urban_sd())))


def border_odds(version: str) -> Cell:
    """Odds ratio of the border distance per standard deviation, with or without a municipality's own past."""
    which = {"condition": "dist_frontera_mx_km", "version": version}
    return calc(lambda: float(np.exp(rows(f"{COMMITTEE}/history.csv", **which)["estimado"].iloc[0])), 3)


def without(name: str) -> Cell:
    """The same, for the refit of Part 2 without the department that moves the urban share most."""
    return calc(lambda: 100 * (1 - np.exp(data(JACK2)[TERM]["sin_el_primero"][name] * 20 / urban_sd())))


def chance(best: str) -> Cell:
    """How often groups of 4 departments question the finding by chance, in percent; best is min or max."""
    t = lambda: table(f"{COMMITTEE}/chance.csv").query("way != 'as published'")["questioned"]  # noqa: E731
    return calc(lambda: 100 * getattr(t(), best)())


def boosting_by_chance(best: str) -> Cell:
    """The same for boosting alone, at the 0.5-point bar."""
    t = lambda: table(f"{COMMITTEE}/chance.csv").query("way != 'as published'")["boosting_at_0.5"]  # noqa: E731
    return calc(lambda: 100 * getattr(t(), best)())


def best_later() -> float:
    """The largest gain over (b), same outcome, of the later models that use 2002 conditions and no later history."""
    tried = [
        rows("docs/checks/finding3/challengers.csv", against="b")["gain"],
        rows("docs/checks/gp-starts/challengers.csv")["gain"],
        rows("docs/checks/theme-gains/gains.csv", table="add", base="b")["gain"],
        rows("docs/checks/fold-graph/scores.csv", run="base")["mejora_vs_b"],
        rows("docs/checks/fit-audit/corrected_gains.csv", corrida="main", base="b")["mejora_vs_b"],
    ]
    return max(float(t.max()) for t in tried)


def holds(best: str) -> Cell:
    """How often the urban share passes the spatial check when a missing condition makes the whole gap, in percent."""
    return calc(lambda: 100 * getattr(rows(f"{COMMITTEE}/simulation.csv", world=[2, 3, 5])["holds_both"], best)())


def false_rate(setting: str) -> Cell:
    """Percent of simulated sets with a false finding, as the page of that check prints it."""
    name = {"plain": "None", "hard": "None, hard"}[setting]
    return found("docs/checks/interval-coverage/README.md", rf"\| {name} \| published \| ([\d.]+) \(", 0)


def rate(sex: int, column: str = "eventos") -> float:
    """Yearly rate of people aged 15 to 29 over the published groups."""
    t = rows(RATES, sex=sex, age_b=[15, 20, 25])
    total = t[column] if column == "eventos" else t[column] * t["persona_anios"]
    return total.sum() / t["persona_anios"].sum()


def short(sex: int, ages: list[int], best: str) -> Cell:
    """Percent fewer departures predicted than observed on the 4 test departments, over 5-year age bands."""
    return calc(
        getattr(
            100
            * (1 - rows(LOCKED, sex=sex, age_b=ages)["p_modelo"] / rows(LOCKED, sex=sex, age_b=ages)["tasa_observada"]),
            best,
        )
    )


def all_short() -> float:
    """Percent fewer departures predicted than observed on the 4 test departments, over everyone."""
    t = table(LOCKED)
    return 100 * (1 - (t["p_modelo"] * t["persona_anios"]).sum() / t["eventos"].sum())


def coverage(best: str) -> Cell:
    """Coverage of the published intervals, in percent, over the arms and truths of the published range."""
    arms = {"arm": ["equal", "low", "high", "alike", "closest"], "crossing": "1 to 7"}
    truths = ["these 18 departments", "departments like them"]
    kind = "refits, percentile (published procedure)"
    return calc(getattr(rows(COVER, interval=kind, truth=truths, **arms)["coverage"], best))


def listed_of_100() -> float:
    """Men listed by the census for every 100 in the US survey; test_external_validation.py ties that "
    "page to the sources."""
    out = OUTSIDE + "/README.md"
    return float(
        re.findall(r"about (\d+) men and \d+ women for every 100 there", (ROOT / out).read_text(encoding="utf-8"))[0]
    )


def survey(group: str) -> Cell:
    """Women's odds against men's that one US survey implies, 2016 to 2019 pooled."""
    return cell(f"{OUTSIDE}/sensitivity.csv", "implied_or", 2, group=group, survey="2016-2019 pooled")


def finer(column: str) -> Cell:
    """The same for people in the survey of 2018 with no spouse, partner, parent or child there."""
    return cell("docs/checks/whole-households/finer.csv", column, 2, group="no spouse, partner, parent or child")


MATCHED = cell(
    "docs/checks/matched-cohort/comparison.csv", "implied_from_model", 2, age_2018="26-59", reading="as counted"
)


def whole(best: str) -> Cell:
    """The same from the arrests, the returns from Mexico and the remittance survey: the lowest or the highest."""

    def value() -> float:
        t = table(f"{OUTSIDE}/sex.csv")
        t = t[~t["source"].str.startswith("ACS") & ~t["source"].str.contains("2008-2022")]
        return getattr(t[~t["source"].str.startswith("Returned from the United States")]["implied_or"], best)()

    return calc(value, 2)


def largest_shift() -> float:
    """The most that a rate by sex and age moved when the fault of Part 4 was corrected, in percent."""
    t = rows(f"{VARIANCE}/tasas.csv", cruce=1)
    return float(100 * max(t["razon_max"].iloc[0] - 1, 1 - t["razon_min"].iloc[0]))


def after_map() -> float:
    """Women's odds against men's once the recalibration map has raised them to its slope."""
    slope = data("reports/probabilidades/resumen.json")["mapa"][1]
    return float(np.exp(slope * rows("reports/probabilidades/coeficientes.csv", termino="sex2")["estimado"].iloc[0]))


def left(year: str) -> Cell:
    """People listed as having left, in the dated years or with no year."""

    def value() -> float:
        t = table("reports/emigrantes/emigrantes_departamento_anio.csv")
        return t[(t["anio"] == "no_declarado") == (year == "none")]["emigrantes"].sum()

    return calc(value)


def flagged(hidden: bool) -> int:
    """Municipalities that the gap map flags, or those of them whose count is hidden."""
    t = table("reports/gap_map.csv").query("marca != 'ninguno'")
    return int(t["y"].isna().sum()) if hidden else len(t)


def in_alta_verapaz(marked: bool) -> int:
    """Municipalities of Alta Verapaz, or those of them flagged 'less'."""
    t = rows("reports/gap_map.csv", departamento=16)
    return int((t["marca"] == "menos").sum()) if marked else len(t)


def covered(model: str) -> float:
    """Percent of held-out municipalities inside the 90% interval, counted from the predictions."""
    t = rows("reports/prediccion/predicciones.csv", modelo=model)
    n = len(t)
    return 100 * round(rows(PREDICTION, modelo=model)["cobertura_90"].iloc[0] * n) / n


def below() -> float:
    """How far the mean prediction of (b) is under the mean municipal share, in points."""
    t, seen = rows("reports/prediccion/predicciones.csv", modelo="b"), table("data/derived/target_2018_dev.csv")
    return float(100 * ((seen["hogares_emig_2008_2018"] / seen["hogares"]).mean() - t["pred"].mean()))


def fails() -> list[dict]:
    """Every audit check that stays failed."""
    return [f for card in data("docs/checks/open_fails.json").values() for f in card.values()]


def misread() -> tuple[int, int]:
    """The misread cells corrected later: those that broke a row total, and those that no row total checks."""
    return tuple(len(table(f"data/ine2002/correcciones_{k}_2002.csv")) for k in ("filas", "columnas"))


def bars(passed: bool) -> int:
    """How many bars the sealed run passed, or missed."""
    return sum(m["pass"] == passed for m in data(AGENT)["metrics"].values())


def agent(metric: str) -> tuple[Cell, Cell]:
    """Hits and base of one measure of the sealed run."""
    return key(AGENT, f"metrics/{metric}/hit"), key(AGENT, f"metrics/{metric}/of")


ODDS = tuple(cell(f"{VARIANCE}/coeficientes.csv", c, 2, termino="sex2") for c in ("or", "or_inf", "or_sup"))
AFTER = calc(after_map, 2)
FINER = finer("implied_or")
RETURNED = cell(f"{OUTSIDE}/sex.csv", "implied_or", 2, source="Returned from the United States, 2017-2018")
LONE = tuple(
    cell("docs/checks/finding3/lone_department.csv", c, p, model="d", without="department 1")
    for c, p in (("gain", 2), ("lo", 1), ("hi", 1))
)
PAST = tuple(cell(f"{OWN}/gains.csv", c, 2, modelo="c+h", base="h", version="any") for c in ("gain", "lo", "hi"))
RECORD, YARDSTICK = (cell(f"{OWN}/scores.csv", "mae_municipio", 2, modelo=m, version="any") for m in ("h", "b"))
CHANCE = chance("min"), chance("max")
LATER = calc(best_later, 1)
HOLDS = holds("min"), holds("max")
FALSE = false_rate("plain"), false_rate("hard")
BAR = key(MDE, "umbral", 1)
RATIO = key(TYPES, "ic/0", 2), key(TYPES, "ic/1", 2)
SPLIT = tuple(cell("docs/checks/fit-audit/two_types_ratio.csv", c, 2) for c in ("estimado", "ic_inf", "ic_sup"))
BIG = cell(HOMES, "cuota", 1, 100, corrida="principal", tipo=3)
KEPT = found("docs/checks/part3_households/without_add_back.txt", r"stay N \d+\n.*\n.*\n  3 \d+ ([\d.]+)", 2, 100)
SHIFT = calc(largest_shift, 1)
READ, OF = key(REREAD, "all_rounds/read"), key(REREAD, "all_rounds/cells")
PLANTED = key(REREAD, "all_rounds/planted/read")
QWEN, CLAUDE = (cell(SCAN, "rep_error", 1, 100, reader=r) for r in ("qwen", "claude_blind"))
NETWORK = (
    cell(READER, "rep_wrong", 0, reader="network (seed1)"),
    cell(READER, "rep_n", 0, reader="network (seed1)"),
    cell(READER, "rep_error", 2, 100, reader="network (seed1)"),
)
NET_RUN = "results/reader/run_result.json"
HARD_RIGHT = (key(NET_RUN, "network/hard_right"), key(NET_RUN, "network/hard_n"))
DEV = calc(table("reports/prediccion/errores_departamento.csv")["departamento"].nunique)
HELD = key("reports/part4_bloqueados/bloqueados.json", "departamentos")
GAP_NEEDED = calc(lambda: 100 * data(f"{COMMITTEE}/summary.json")["smallest_gap_that_reaches_0"]["slope may differ"])
GAP_PUBLISHED = calc(lambda: 100 * data(f"{COMMITTEE}/summary.json")["smallest_gap_that_reaches_0"]["published kind"])
ROUGH = tuple(
    printed(rf"{w} ([\d.]+); per 20 points", value=lambda k: 100 * (1 - float(k) ** 0.2))
    for w in ("city v village", "crude capture ratio")
)
DATED = tuple(printed(rf"used by the study \(dated\):.*{w} (\d+)%") for w in ("low", "high"))
DECLARED = tuple(printed(rf"everyone declared:.*{w} (\d+)%") for w in ("low", "high"))
P_FIXED = cell(f"{VARIANCE}/coeficientes.csv", "holm_modelo", 3, termino=TERM)
P_WITHOUT = key(JACK2, f"{TERM}/sin_el_primero/holm", 2)

README, CARD = "README.md", "docs/model-card.md"
ANSWER1, ANSWER2, ANSWER4 = (f"docs/results-{p}.md" for p in ("prediction", "part2", "part4"))

ENTRIES: list[tuple[tuple[str, ...], str, tuple[Cell, ...]]] = [
    # README: the answer
    (
        (README,),
        "With {} departments, a real gain could be missed. In {} test departments one model passed",
        (DEV, HELD),
    ),
    (
        (README,),
        "group of {} from the other {} departments, with the models' own gain taken away in several ways, "
        "and some model still passed in "
        "{}% to {}% of those groups.",
        (HELD, DEV, *CHANCE),
    ),
    ((README,), "in 2018, {}% had someone who left in 2008\u20132018", (key(BOARD, "nacional/porcentaje", 2),)),
    (
        (README,),
        "By department: {}% in Sacatepéquez to {}% in Huehuetenango (published municipalities of all {}).",
        (
            calc(
                lambda: min(d["porcentaje"] for d in data(BOARD)["departamentos"] if d["nombre"] == "Sacatepéquez"), 2
            ),
            calc(lambda: max(d["porcentaje"] for d in data(BOARD)["departamentos"]), 2),
            key(BOARD, "departamentos"),
        ),
    ),
    (
        (README,),
        "Households listed {} people who left in those years, and {} with no year",
        (left("dated"), left("none")),
    ),
    (
        (README,),
        "in {} departments, households listed men aged 15\u201329 as leaving at about {}% a year, roughly "
        "four times the rate",
        (DEV, calc(lambda: 100 * rate(1), 1)),
    ),
    ((README,), "the census misses {}% to {}% of Guatemalans who arrived", (DECLARED[0], DATED[1])),
    # README: finding 1
    ((README,), "*Test* departments: the {} kept aside", (HELD,)),
    ((README,), "*Development*: the other {}, used to build models.", (DEV,)),
    ((README,), "an interval from {} refits, each without one", (DEV,)),
    (
        (README,),
        "emigration alone, missed by {} points on average.",
        (cell(PREDICTION, "mae_municipio", 2, modelo="b"),),
    ),
    (
        (README,),
        "The best model gained {} points (95% interval {} to {}); the rule asked for {}.",
        (cell(GAINS, "mejora_vs_b", 2, modelo="e_lineal"), *gain("e_lineal")[1:], BAR),
    ),
    (
        (README,),
        "against one national rate it was {} points better, 95% interval {} to {}.",
        tuple(cell(GAINS, c, 2, -1, modelo="a") for c in ("mejora_vs_b", "ic_sup", "ic_inf")),
    ),
    ((README,), "without one of the {} departments, boosting, refitted, gains {} points ({} to {})", (DEV, *LONE)),
    (
        (README,),
        "**The {} test departments question it, but weakly:** there, boosting gained {} points, over the bar. "
        "By chance alone, some model passes it in {}% to {}% of groups of {} development departments, and boosting "
        "itself in {}% to {}%",
        (
            HELD,
            calc(lambda: float(test_gain("d")()), 2),
            *CHANCE,
            HELD,
            boosting_by_chance("min"),
            boosting_by_chance("max"),
        ),
    ),
    (
        (README, CARD, ANSWER1),
        "With all {} departments, no later model built on the same 2002 conditions passed the {}-point rule for this "
        "outcome (the best gained about {}, with an interval that includes zero); one passes when either of two "
        "departments is left out",
        (DEV, BAR, LATER),
    ),
    ((README,), "would miss by {} points instead of {}.", (RECORD, YARDSTICK)),
    ((README,), "a model with both does {} points better than the record alone ({} to {}), over the bar.", PAST),
    # README: finding 2
    (
        (README,),
        "Within a department, a 20-point higher urban share went with about {}% lower odds",
        (lower(PART2, "estimado", termino=TERM, modelo="Urban"),),
    ),
    (
        (README,),
        "the odds are about {}% lower ({}% to {}%).",
        tuple(
            calc(lambda c=c: 100 * (1 - rows(UNDER, gap=0.0, interval="slope may differ")[f"odds_20_{c}"].iloc[0]))
            for c in ("estimado", "ic_sup", "ic_inf")
        ),
    ),
    (
        (README,),
        "The range to use stays the {}% to {}% above.",
        tuple(
            calc(lambda c=c: 100 * (1 - rows(UNDER, gap=0.0, interval="slope may differ")[f"odds_20_{c}"].iloc[0]))
            for c in ("ic_sup", "ic_inf")
        ),
    ),
    (
        (README,),
        "with {} [planted misreads](docs/checks/misread-stress/README.md) it includes 0 in {} of {} sets.",
        (
            cell(MISREAD, "planted", 0, finding="2c", placement="random"),
            calc(rows(MISREAD, finding="2c", placement=["hidden", "random", "theme"])["changed"].sum),
            calc(rows(MISREAD, finding="2c", placement=["hidden", "random", "theme"])["sets"].sum),
        ),
    ),
    ((README,), "if 20 points more urban meant {}% fewer recorded, the interval would reach", (GAP_NEEDED,)),
    ((README, ANSWER2), "wo rough outside sources suggest {}% to {}%", ROUGH),
    (
        (README,),
        "| Holm, {} conditions, published intervals |",
        (calc(table("docs/checks/cluster-intervals/part2_departments.csv")["termino"].nunique),),
    ),
    (
        (README,),
        "(20 points more urban: {}% lower odds, {}% to {}%)",
        tuple(
            lower(f"{COMMITTEE}/history.csv", c, condition=TERM, version="with history")
            for c in ("estimado", "ic_sup", "ic_inf")
        ),
    ),
    (
        (README,),
        "about half as strong on the log scale (odds ratio {} instead of {} per standard deviation)",
        (border_odds("with history"), border_odds("as published")),
    ),
    ((README,), "with neighbours drawn in two ways, {}% to {}% of the time;", HOLDS),
    ((README,), "reports a finding in {}% to {}% of simulations where the average association is zero", FALSE),
    (
        (README,),
        "Without it, the odds are about {}% lower ({}% to {}%), not {}%, and the urban share no longer "
        "survives Holm with the published intervals (p = {}).",
        (
            without("estimado"),
            without("ic_sup"),
            without("ic_inf"),
            lower(PART2, "estimado", termino=TERM, modelo="Urban"),
            P_WITHOUT,
        ),
    ),
    (
        (README,),
        "earlier emigration passes Holm in each of the {} refits.",
        (key(JACK2, "emig_previa_1992_2002_pct/pasan_holm"),),
    ),
    (
        (README,),
        "only if it is the same in every department ({}, p = {}; [corrected on 2026-12-26]"
        "(docs/checks/part4-variance/README.md), this said p = {})",
        (
            cell(f"{VARIANCE}/coeficientes.csv", "or_modelo", 2, termino=TERM),
            P_FIXED,
            cell(f"{VARIANCE}/coeficientes.csv", "holm_publicado", 2, termino=TERM),
        ),
    ),
    # README: findings 3 and 4
    ((README,), "its fallback, {} types, is unstable", (key("reports/tipos_municipios/resumen.json", "k"),)),
    (
        (README,),
        "one had {} times the other's share of households with an emigrant (95% interval {} to {}, "
        "resampling departments)",
        (key(TYPES, "razon", 1), *RATIO),
    ),
    (
        (README,),
        "a better 2-type split exists (ratio {}, {} to {}). It is not stable either: in {} of {} refits",
        (
            *SPLIT,
            key("docs/checks/part3-lean/types.json", "municipal/longer/deletions_on_the_other_split"),
            DEV,
        ),
    ),
    (
        (README,),
        "flags {} of the {} municipalities of 2002",
        (calc(lambda: flagged(False)), key(GAP, "municipios")),
    ),
    (
        (README,),
        '"less" in {} of Alta Verapaz\'s {} (one department-wide difference, not {} findings)',
        (
            calc(lambda: in_alta_verapaz(True)),
            calc(lambda: in_alta_verapaz(False)),
            calc(lambda: in_alta_verapaz(True)),
        ),
    ),
    (
        (README,),
        "(slope {}, limits 0.8 to 1.2).",
        (cell(PREDICTION, "pendiente", 2, modelo="c"),),
    ),
    (
        (README,),
        "The site hides {} of the {} (small counts).",
        (calc(lambda: flagged(True)), calc(lambda: flagged(False))),
    ),
    (
        (README,),
        "one of {}, had an emigrant in {}% of them ({}% to {}%, resampling departments), against {}% in all "
        "{} development "
        "departments ([Part 3, households](docs/results-part3-households.md)). {}% of them have 5 or more people.",
        (
            key("reports/tipos_hogares/resumen.json", "k"),
            BIG,
            found("docs/checks/part3_households/department_bootstrap.txt", r"type-3 share 95%: \[([\d.]+)", 1, 100),
            found(
                "docs/checks/part3_households/department_bootstrap.txt", r"type-3 share 95%: \[[\d.]+ ([\d.]+)", 1, 100
            ),
            calc(
                lambda: (
                    100
                    * (
                        rows(HOMES, corrida="principal").eval("hogares * cuota").sum()
                        / rows(HOMES, corrida="principal")["hogares"].sum()
                    )
                ),
                2,
            ),
            DEV,
            calc(lambda: 100 * rows("reports/tipos_hogares/perfiles.csv", tipo=3, valor=["5-6", "7+"])["cuota"].sum()),
        ),
    ),
    (
        (README,),
        "the {}% counts emigrants back into their household. Without that, the type's share is {}%,",
        (BIG, KEPT),
    ),
    # README: finding 5
    ((README,), "Men aged 15\u201329 left at about {}% a year in 2008\u20132017", (calc(lambda: 100 * rate(1), 1),)),
    (
        (README, CARD, ANSWER4),
        "women's odds were {} times men's ({} to {}) in the model (2008\u20132018)",
        ODDS,
    ),
    (
        (README,),
        "These are odds, not shares: women were {}% of those listed with a year.",
        (calc(lambda: listed_2018(share=True), 1),),
    ),
    (
        (README,),
        "and disagree: {} for people returned from the US, {} for adults aged 26\u201359 in the US survey, "
        "ages and years matched.",
        (RETURNED, MATCHED),
    ),
    (
        (README,),
        "Three other sources, and one group in that survey, lie close to the census ({} to {}).",
        (FINER, cell(f"{OUTSIDE}/sex.csv", "implied_or", 2, source="IOM survey 2016, people who send remittances")),
    ),
    (
        (README,),
        "**On the {} test departments** the model was calibrated overall (slope {}, limits 0.9 to 1.1) and "
        "predicted {}% fewer",
        (HELD, key("reports/part4_bloqueados/bloqueados.json", "pendiente", 2), calc(all_short, 1)),
    ),
    (
        (README,),
        "By 5-year age band it predicted {}% to {}% fewer for men aged 15\u201329, and {}% to {}% fewer for "
        "women aged 15\u201324.",
        (
            short(1, [15, 20, 25], "min"),
            short(1, [15, 20, 25], "max"),
            short(2, [15, 20], "min"),
            short(2, [15, 20], "max"),
        ),
    ),
    ((README,), "Rates by sex and age move at most {}%;", (SHIFT,)),
    (
        (README, CARD),
        "the true rate about {}% to {}% of the time",
        (coverage("min"), coverage("max")),
    ),
    (
        (README, CARD),
        "and {}% for departments like these",
        (
            cell(
                COVER,
                "coverage",
                0,
                arm="heavy",
                interval="refits, percentile (published procedure)",
                truth="departments like them",
                crossing="1 to 7",
            ),
        ),
    ),
    # README: how far to trust it, and the AI parts
    (
        (README,),
        "its dated records miss {}% to {}% of the matching arrivals of 2010\u20132018, or {}% to {}% if",
        (*DATED, *DECLARED),
    ),
    (
        (README,),
        "Qwen misread {}% and Claude {}%, against a bar of {}%.",
        (QWEN, CLAUDE, key("config/eval_extraction.yaml", "bars/near_perfect_error_max", 1, 100)),
    ),
    (
        (README,),
        "Qwen got {} of {} right and Claude {} of {}.",
        tuple(cell(SCAN, c, 0, reader=r) for r in ("qwen", "claude_blind") for c in ("hard_right", "hard_n")),
    ),
    (
        (README,),
        "Of {} misread cells corrected later, {} broke a printed row total. The other {} have no row total",
        (calc(lambda: sum(misread())), calc(lambda: misread()[0]), calc(lambda: misread()[1])),
    ),
    (
        (README,),
        "blind re-readings settled it. {} more look wrong",
        (key("reports/extraction/unchecked/summary.json", "supported_new"),),
    ),
    (
        (README,),
        "read blind {} of the {} municipal values used for the {} development departments",
        (READ, OF, DEV),
    ),
    (
        (README,),
        "the inputs of the {} test departments were not part of it. None was found wrong, {} could not be "
        "read, {} were not opened, and all {} planted errors were caught.",
        (
            HELD,
            key(REREAD, "all_rounds/unsettled"),
            key(REREAD, "all_rounds/not_read"),
            key(REREAD, "all_rounds/planted/caught"),
        ),
    ),
    (
        (README,),
        "misread {} of {} cells ({}%) against a bar of {}%, so it is only a second opinion on those {}. Of the hard "
        "cells it got {} of {} right.",
        (
            *NETWORK,
            key("config/reader.yaml", "bars/R1_error_max", 1, 100),
            calc(lambda: misread()[1]),
            *HARD_RIGHT,
        ),
    ),
    (
        (README,),
        "**One sealed run of {} questions:** it passed three bars and missed four: exact numbers ({} of {}), "
        "right sources "
        "({} of {}), wording ({} violation, none allowed) and valid answer format ({} of {}). A program "
        "fault may explain "
        "some of those {}.",
        (
            key("config/agent.yaml", "questions/sealed"),
            *agent("numeric_exact"),
            *agent("citation"),
            key(AGENT, "metrics/wording_violations/value"),
            *agent("schema_valid"),
            calc(lambda: data(AGENT)["metrics"]["schema_valid"]["of"] - data(AGENT)["metrics"]["schema_valid"]["hit"]),
        ),
    ),
    (
        (README,),
        "Without the {} table look-ups, exact numbers were {} of {}.",
        (
            found("docs/checks/agent/recompute.out", r"scan: right and backed \d+ of (\d+)", 0),
            found("docs/checks/agent/recompute.out", r"backed \d+ of \d+; numeric: (\d+) of", 0),
            found("docs/checks/agent/recompute.out", r"backed \d+ of \d+; numeric: \d+ of (\d+)", 0),
        ),
    ),
    (
        (README,),
        "Published tables hide {} municipalities' small emigrant counts. **Exception:** the study's input files in "
        "`data/derived/` still hold {} of those counts",
        (
            calc(lambda: table("reports/gap_map.csv")["y"].isna().sum()),
            calc(lambda: rows("reports/gap_map.csv", conjunto="desarrollo")["y"].isna().sum()),
        ),
    ),
    # Model card: Parts 1 to 3
    (
        (CARD,),
        "the best gain was {} points of MAE ({} to {}), under the {}-point bar.",
        (*gain("e_lineal"), BAR),
    ),
    (
        (CARD,),
        "Fragile: without one department, (d) gains {} "
        "({} to {}; exploratory). The {} test departments, opened once afterwards, question it, weakly: "
        "there (d) gained {}, "
        "over the bar, and (c) {} after rounding",
        (*LONE, HELD, test_gain("d"), test_gain("c")),
    ),
    ((CARD,), "the rule would say so for {}% to {}% of groups of {}", (*CHANCE, HELD)),
    (
        (CARD,),
        "The best of the comparisons on MAE ({} points)",
        (cell(PREDICTION, "mae_municipio", 2, modelo="e_lineal"),),
    ),
    (
        (CARD,),
        "Alone it misses by {} points against {} for (b), {} ({} to {}).",
        (
            RECORD,
            YARDSTICK,
            cell(f"{OWN}/gains.csv", "gain", 2, sign=True, modelo="h", base="b", version="any"),
            cell(f"{OWN}/gains.csv", "lo", 2, modelo="h", base="b", version="any"),
            cell(f"{OWN}/gains.csv", "hi", 2, modelo="h", base="b", version="any"),
        ),
    ),
    ((CARD,), "the multilevel model does {} points better than the record alone ({} to {}), over the bar", PAST),
    (
        (CARD,),
        "{} of {} rows stable, 4 distinct associations",
        (calc(table(PART2)["estable"].sum), calc(lambda: len(table(PART2)))),
    ),
    (
        (CARD,),
        "({}% fewer recorded per 20 points more urban is enough to include no association if the slope may differ by "
        "department, {}% for the published interval;",
        (GAP_NEEDED, GAP_PUBLISHED),
    ),
    (
        (CARD,),
        "part of it rests on one of the {} departments (without it {} instead of {}, Holm p = {}; computed after)",
        (DEV, key(JACK2, f"{TERM}/sin_el_primero/estimado", 2), key(JACK2, f"{TERM}/completo/estimado", 2), P_WITHOUT),
    ),
    (
        (CARD,),
        "only if its association is the same in every department (p = {}), not with",
        (P_FIXED,),
    ),
    (
        (CARD,),
        "without it the odds ratio is {} instead of {} and it no longer survives",
        (
            cell("docs/checks/part4-jackknife/influencia.csv", "or_sin_el", 2, termino=TERM, puesto=1),
            cell(f"{VARIANCE}/coeficientes.csv", "or_modelo", 2, termino=TERM),
        ),
    ),
    ((CARD,), "in {}% to {}% of simulations (both graphs)", HOLDS),
    (
        (CARD,),
        "(Gaussian mixture on {} standardised 2002 inputs)",
        (calc(lambda: table("reports/tipos_municipios/perfiles.csv").shape[1] - 1),),
    ),
    (
        (CARD,),
        "{} types reported as unstable. The ratio of their shares, {}, has a 95% interval from {} to {} when "
        "departments",
        (key("reports/tipos_municipios/resumen.json", "k"), key(TYPES, "razon", 1), *RATIO),
    ),
    ((CARD,), "A better 2-type split, found later, gives {} ({} to {})", SPLIT),
    (
        (CARD,),
        "(latent class analysis on {} rebuilt households)",
        (key("reports/tipos_hogares/resumen.json", "hogares_desarrollo"),),
    ),
    (
        (CARD,),
        "{} types, stable. The type with the largest households had an emigrant in {}% of them if emigrants "
        "are counted back "
        "into their household, {}% if not",
        (key("reports/tipos_hogares/resumen.json", "k"), BIG, KEPT),
    ),
    (
        (CARD,),
        "the look-alike count is at least {} (D-31); all {} counts are",
        (
            key("config/suppression.yaml", "part3/min_expected"),
            calc(table("reports/parecidos/parecidos_municipio.csv")["muni_2002"].nunique),
        ),
    ),
    (
        (CARD,),
        "Only {} of the 4 distinct findings survive Holm with the published intervals",
        (calc(lambda: sum(t.get("completo", {}).get("holm", 1) < 0.05 for t in data(JACK2).values())),),
    ),
    ((CARD,), "reports a finding in {}% to {}% of simulations", FALSE),
    (
        (CARD,),
        "(adjusted Rand index {} against the 0.8 bar); at the best fits of both mixtures it does not ({};",
        (
            key("reports/tipos_municipios/full_cov_resumen.json", "ari_k2", 2),
            calc(
                lambda: data("docs/checks/fit-audit/two_types_best.json")["agreement_ari"]["diag_best / full_best"], 2
            ),
        ),
    ),
    # Model card: Part 4
    (
        (CARD,),
        "MLP ensemble on {} person-year cells",
        (key("reports/probabilidades/resumen.json", "celdas"),),
    ),
    ((CARD,), "(jackknife, t with {} degrees of freedom)", (calc(lambda: float(DEV()) - 1),)),
    (
        (CARD,),
        "Women against men: {} ({} to {}) pooled; {} ({} to {}) in the average department.",
        (*ODDS, *(cell(f"{VARIANCE}/pendientes.csv", c, 2, termino="sex2") for c in ("or", "or_inf", "or_sup"))),
    ),
    (
        (CARD, ANSWER4),
        "women's odds are {} times men's, other listed traits equal; {} is the model's coefficient before the map.",
        (AFTER, ODDS[0]),
    ),
    (
        (CARD,),
        "None of the {} municipal inputs passes Holm",
        (calc(lambda: table(f"{VARIANCE}/coeficientes.csv")["holm"].notna().sum()),),
    ),
    (
        (ANSWER4,),
        "None of the {} passes a Holm adjustment",
        (calc(lambda: table(f"{VARIANCE}/coeficientes.csv")["holm"].notna().sum()),),
    ),
    ((CARD, ANSWER4), "in the model (2008\u20132018), {} in the published rates (2008\u20132017).", (AFTER,)),
    (
        (CARD, ANSWER4),
        "{} for everyone, even families with nobody left to list them, and {} for non-citizens with no spouse "
        "there (groups chosen after the figures were read). But in 2018 people living there without a spouse, partner, "
        "parent or child give about {}, close to the census",
        (survey("everyone"), survey("noncitizens, no spouse at home"), FINER),
    ),
    ((CARD, ANSWER4), "each taken whole, do not clearly: {} to {}.", (whole("min"), whole("max"))),
    ((CARD, ANSWER4), "to a wider gap: {}.", (RETURNED,)),
    (
        (CARD,),
        "women are {}% of the emigrants listed and {}% of those who arrived in 2017\u20132019.",
        tuple(
            cell(f"{OUTSIDE}/sources.csv", "value", 0, id="wb_2022", period=y)
            for y in ("census 2018", "arrived 2017-2019")
        ),
    ),
    # Model card: the AI parts and the limits
    (
        (CARD,),
        "Qwen misread {}% and Claude {}% of eligible cells; neither meets the {}% bar",
        (QWEN, CLAUDE, key("config/eval_extraction.yaml", "bars/near_perfect_error_max", 1, 100)),
    ),
    (
        (CARD,),
        "{} of {} wrong ({}%) against the {}% bar, so it does not join the desk. R2 pass: {} of {} hard cells right",
        (*NETWORK, key("config/reader.yaml", "bars/R1_error_max", 1, 100), *HARD_RIGHT),
    ),
    (
        (CARD,),
        "{} of {} values read again: {} found wrong, {} unsettled, {} not read; {} of {} planted errors caught.",
        (
            READ,
            OF,
            *(key(REREAD, f"all_rounds/{k}") for k in ("published_wrong", "unsettled", "not_read", "planted/caught")),
            PLANTED,
        ),
    ),
    (
        (CARD,),
        "This covers the {} development departments; the inputs of the {} test departments were not part of it",
        (DEV, HELD),
    ),
    ((CARD,), "Error budget: {} draws of the recorded", (key("results/budget/run_result.json", "draws"),)),
    (
        (CARD,),
        "Every graded claim held in {} of {} draws",
        (
            calc(table("reports/budget/claims.csv")["holds"].min),
            calc(table("reports/budget/claims.csv")["of"].max),
        ),
    ),
    (
        (CARD,),
        "Missed {} of {} bars in its one sealed run of {} questions: exact numbers ({} of {}), right sources "
        "({} of {}), "
        "wording ({} violation) and valid format ({} of {}; a fault in the program may explain some of the {} invalid "
        "answers). It refused {} of the {} questions it had to refuse.",
        (
            calc(lambda: bars(False)),
            calc(lambda: bars(False) + bars(True)),
            key("config/agent.yaml", "questions/sealed"),
            *agent("numeric_exact"),
            *agent("citation"),
            key(AGENT, "metrics/wording_violations/value"),
            *agent("schema_valid"),
            calc(lambda: data(AGENT)["metrics"]["schema_valid"]["of"] - data(AGENT)["metrics"]["schema_valid"]["hit"]),
            *agent("trap_recall"),
        ),
    ),
    (
        (CARD,),
        "{} development municipalities in {} departments: comparisons at the department level rest on {} independent",
        (calc(lambda: len(table("data/derived/target_2018_dev.csv"))), DEV, DEV),
    ),
    ((CARD,), "The {} test departments were opened at step 9", (HELD,)),
    # The verdict of Part 1
    ((ANSWER1,), "without one department, boosting gains {} points ({} to {}) and passes the rule", LONE),
    ((ANSWER1,), "The {} test departments, opened once afterwards", (HELD,)),
    (
        (ANSWER1,),
        "The rule needed a gain of at least {} points in mean absolute error with a 95% interval above zero. "
        "The best gain was "
        "{} points ({} to {}, 95% interval)",
        (BAR, *gain("e_lineal")),
    ),
    ((ANSWER1,), "the observed gains ({} and {}) are well below that.", (gain("d")[0], gain("e_lineal")[0])),
    (
        (ANSWER1,),
        "Reading error: {} of {} draws changed a model input, and the claim held in {} of {}.",
        (
            key("results/budget/run_result.json", "refit_draws"),
            key("results/budget/run_result.json", "draws"),
            cell("reports/budget/claims.csv", "holds", 0, claim="part1_no_model_beats_b"),
            cell("reports/budget/claims.csv", "of", 0, claim="part1_no_model_beats_b"),
        ),
    ),
    (
        (ANSWER1,),
        "a slope within 0.8\u20131.2 ({}) and 90% intervals covering 80\u201397% of held-out municipalities ({}%).",
        (cell(PREDICTION, "pendiente", 2, modelo="b"), calc(lambda: covered("b"))),
    ),
    ((ANSWER1,), "(b)'s municipality-weighted mean prediction is {} points below", (calc(below, 2),)),
    ((ANSWER1,), "its slope only reflects {} fold means", (DEV,)),
    # The verdict of Part 2
    (
        (ANSWER2,),
        "**Part of it rests on one of the {} departments** (computed after, 2026-12-26). Without it, the "
        "estimate is {}, not "
        "{}, and it no longer passes Holm (p = {})",
        (DEV, key(JACK2, f"{TERM}/sin_el_primero/estimado", 2), key(JACK2, f"{TERM}/completo/estimado", 2), P_WITHOUT),
    ),
    ((ANSWER2,), "If 20 points more urban meant {}% fewer recorded", (GAP_NEEDED,)),
    # The verdict of Part 4
    (
        (ANSWER4,),
        "men aged 15\u201329 left at about {}% a year, roughly four times the rate of women of the same age "
        "(observed rates; {} "
        "times in the model)",
        (calc(lambda: 100 * rate(1), 1), calc(lambda: rate(1, "p_modelo") / rate(2, "p_modelo"), 1)),
    ),
    ((ANSWER4,), "It is firm inside the census, where {} holds", (ODDS[0],)),
    ((ANSWER4,), "the census lists about {} men for every 100", (calc(listed_of_100),)),
    ((ANSWER4,), "Rates by sex and age move by at most {}%;", (SHIFT,)),
]


CELLS_2002 = "data/ine2002/censo2002_municipios_formato_largo.csv"


def count_cells() -> pd.DataFrame:
    """The count cells of the scanned report; the average columns have lost their decimal point."""
    t = table(CELLS_2002)
    return t[~t["estado"].str.startswith("promedio")]


def read_by_a_person() -> int:
    """Count cells whose row names a person's reading, in its state or among its readers."""
    t = count_cells()
    return int((t["estado"].str.contains("Hugo") | t["lectores"].fillna("").str.contains("H")).sum())


READ = (calc(read_by_a_person), calc(lambda: len(count_cells())))
BY_A_PERSON = "Only about {} of the {} cells name a person's reading"
ENTRIES += [((CARD,), BY_A_PERSON, READ)]


def scores_row(model: str, label: str, bold: bool = False) -> tuple[tuple[str, ...], str, tuple[Cell, ...]]:
    """One row of the table under the verdict of Part 1."""
    slope = "not meaningful*" if model == "a" else "{}"
    mae = "**{}**" if bold else "{}"
    gains = "—" if model == "b" else "{} ({} to {})"
    cells = [cell(PREDICTION, "mae_municipio", 2, modelo=model), cell(PREDICTION, "mae_hogar", 2, modelo=model)]
    cells += [] if model == "b" else gain(model)
    cells += [] if model == "a" else [cell(PREDICTION, "pendiente", 2, modelo=model)]
    return (ANSWER1,), f"| {label} | {mae} | {{}} | {gains} | {slope} | {{}}% |", (*cells, calc(lambda: covered(model)))


ENTRIES += [
    scores_row("a", "(a) national mean"),
    scores_row("b", "**(b) earlier emigration only**", bold=True),
    scores_row("c", "(c) multilevel model, all inputs, spatial term"),
    scores_row("d", "(d) gradient boosting"),
    scores_row("e", "(e) Gaussian process, all inputs"),
    scores_row("e_lineal", "(e) Gaussian process, earlier emigration as linear mean"),
]

MDE = "reports/prediccion/mde.json"
POWER = "docs/checks/design-power/"


def in_ten(world: str, signal: str, gain: float, first: bool) -> float:
    """Studies in 10 that report a planted gain: the fewest here, or the most in the second program."""
    if first:
        t = rows(f"{POWER}matched_power.csv", world=world, true_gain=gain, model="any")
        return t[t["target"].isin(["low", "published", "high"])]["passes"].min() / 10
    t = rows(f"{POWER}replica/results.csv", signal=signal, true_gain=gain, model="any of 5", interval_by="department")
    return t["passes"].max() / 10


DETECTS = (key(MDE, "modelos/e_lineal/mde", 2), key(MDE, "modelos/c/mde", 2))
HALF_POINT = tuple(calc(lambda f=f: in_ten("closer", "line", 0.5, f)) for f in (True, False))
COMBINED = tuple(calc(lambda f=f: in_ten("closer, combination", "prod", 1, f)) for f in (True, False))
ENTRIES += [
    ((README, CARD), "finds a real gain 4 times in 5 only from {} to {} points", DETECTS),
    ((ANSWER1,), "finds a real gain 4 times in 5 only from **{} to {} points**", DETECTS),
    ((CARD,), "the {} is optimistic.", DETECTS[:1]),
    ((README, CARD, ANSWER1), "one of half a point in roughly {} to {} of 10 cases", HALF_POINT),
    ((README, CARD, ANSWER1), "1 point would be found in roughly {} to {} of 10 cases)", COMBINED),
]

GRAPH = "docs/checks/fold-graph/scores.csv"
SLOPES, NEW_SLOPE = "docs/checks/fold-graph/audit_intervals.csv", "calibration slope, triangulated again"
AGAIN = {"graph": "triangulated again (computed after)"}


def runs_again(column: str | None = None) -> float:
    """Runs with the neighbours drawn again: all of them, or those where a column is true."""
    t = rows(GRAPH, **AGAIN)
    return len(t) if column is None else t[column].sum()


def graph_row(label: str, verdict: str, graph: str) -> tuple[tuple[str, ...], str, tuple[Cell, ...]]:
    """One row of the table of the two graphs under the verdict of Part 1, main run."""
    here = {"run": "base", "graph": graph}
    cells = [cell(GRAPH, c, 2, **here) for c in ("mae_municipio", "mae_hogar")]
    cells += [cell(GRAPH, c, 2, sign=True, **here) for c in ("mejora_vs_b", "ic_inf", "ic_sup")]
    cells += [cell(GRAPH, "pendiente", 2, **here), cell(GRAPH, "cobertura_90", 0, x=100, **here)]
    return (ANSWER1,), f"{label} {{}} | {{}} | {{}} ({{}} to {{}}) | {{}} | {{}}% | {verdict} |", tuple(cells)


ENTRIES += [
    (
        (README, CARD),
        "is calibrated in {} of {} runs and still beats",
        (calc(lambda: runs_again("calibrado")), calc(runs_again)),
    ),
    (
        (README, CARD),
        "in none (main run: {} points, {} to {})",
        tuple(cell(GRAPH, c, 2, run="base", **AGAIN) for c in ("mejora_vs_b", "ic_inf", "ic_sup")),
    ),
    (
        (README,),
        "The new slope is loosely known ({}, {} to {})",
        tuple(cell(SLOPES, c, 2, figure=NEW_SLOPE, run="base") for c in ("estimate", "low", "high")),
    ),
    (
        (ANSWER1,),
        "over the other {} together",
        (calc(lambda: table("reports/prediccion/errores_departamento.csv")["departamento"].nunique() - 1),),
    ),
    ((ANSWER1,), "It is calibrated in {} of {} runs with", (calc(lambda: runs_again("calibrado")), calc(runs_again))),
    graph_row("| **Edges dropped (published)** |", "no (slope)", "edges dropped (published)"),
    graph_row("| Triangulated again (computed after) |", "yes", AGAIN["graph"]),
]

MAGUID = {"id": "maguid_2008"}


def listed_2018(share: bool) -> float:
    """Emigrants of 2008-2018 in the published table by sex and age, or the percent of women among them."""
    t = (
        table("reports/emigrantes/emigrantes_sexo_edad.csv")
        .groupby("sexo")[["2008-2012", "2013-2018"]]
        .sum()
        .sum(axis=1)
    )
    return 100 * t["mujer"] / t.sum() if share else t.sum()


WOMEN = (
    cell(f"{OUTSIDE}/sources.csv", "value", 1, sex="women", **MAGUID),
    cell(f"{OUTSIDE}/sources.csv", "value", 0, sex="both", **MAGUID),
    calc(lambda: listed_2018(True), 1),
    calc(lambda: listed_2018(False)),
    DEV,
)
ENTRIES += [
    (
        (README,),
        "{}% of the {} emigrants reported, against {}% of the {} in our 2018 tables ({} departments, left in "
        "2008\u20132018; UNDP gives {}% for all {}, 2002\u20132018).",
        (*WOMEN, cell(f"{OUTSIDE}/sources.csv", "value", 1, id="census_22", sex="women"), key(BOARD, "departamentos")),
    ),
]

ROUND4 = "docs/checks/reread/summary4.json"
ROUND5 = "docs/checks/reread/summary5.json"
ROUND7 = "docs/checks/reread/summary7.json"  # cells that round five left unsettled, read again


def not_read_4() -> int:
    """Published values that round four of the re-read left out; the list also has cells with no published value."""
    return int((table("docs/checks/reread/left_out4.csv")["reason"] != "no published value").sum())


NOT_INPUTS = calc(lambda: data(ROUND4)["read"] + not_read_4())
READ_TOO = calc(lambda: data(ROUND4)["read"] + data(ROUND5)["cells"])
UNSETTLED_89 = calc(lambda: data(ROUND5)["by_table"]["A3"]["unsettled"] - data(ROUND7)["outcomes"]["confirmed"])
UNSETTLED_TOO = calc(
    lambda: data(ROUND4)["unsettled"] + data(ROUND5)["unsettled"] - data(ROUND7)["outcomes"]["confirmed"]
)
ENTRIES += [
    (
        (README,),
        "Of the {} other published values of those departments, which no emigration model uses, {} were read too: "
        "none wrong, {} unsettled, most on one blurred page.",
        (NOT_INPUTS, READ_TOO, UNSETTLED_TOO),
    ),
    (
        (CARD,),
        "{} of {} values read again: {} found wrong, {} unsettled ({} on one blurred page), {} not read. "
        "No emigration model uses them",
        (
            READ_TOO,
            NOT_INPUTS,
            calc(lambda: data(ROUND4)["published_wrong"] + data(ROUND5)["published_wrong"]),
            UNSETTLED_TOO,
            UNSETTLED_89,
            calc(lambda: len(table("docs/checks/reread/left_out5.csv"))),
        ),
    ),
]

# Sentences whose numbers no committed table gives.
THIRD = "a reviewer's run whose code was not kept: 147 of 248, tied by test_the_spatial_figures_are_the_simulation"
EXCEPTIONS: list[tuple[tuple[str, ...], str, str]] = [
    ((README,), "with a third, 59% with the first way.", THIRD),
    ((CARD,), "and in 59% with a third (first graph only;", THIRD),
    (
        (README,),
        "about 30 minutes with 9 processes, over an hour with 3 (scripts.reproduce 3)",
        "a run time, not a result",
    ),
    ((README,), "For 11 later checks (26 to 29 December)", "a count of rule files, in CHANGELOG.md 2026-12-27"),
    ((CARD,), "For 11 later checks (26 to 29 December)", "a count of rule files, in CHANGELOG.md 2026-12-27"),
    ((CARD,), "map fitted on 3 departments", "the size of the map set, fixed in docs/prereg-part4.md"),
]
