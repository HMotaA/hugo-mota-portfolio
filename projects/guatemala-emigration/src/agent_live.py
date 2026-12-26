"""The live number check of "Ask the study": what may count as evidence, and how a written number must match it.

Stricter than `src/agent_check.py`, which stays as it was because `src/eval_agent.py` scored the published results
with it (docs/prereg-agent.md). Only `src/agent_loop.py` uses this module. Limits: words such as "half" or "a third"
are not read, and a query that hides a literal inside arithmetic on a column is not seen through.
"""

import math
import re
from dataclasses import dataclass
from typing import Any

from src.agent_check import MINUS, STUDY_YEARS
from src.agent_tools import sql_literals

CODE_COLUMNS = {"muni_2002", "departamento", "dep", "t"}  # codes and years, never figures
COUNT_COLUMNS = {
    *("y", "n", "si", "base", "hogares", "hogares_base", "persona_anios", "eventos", "municipios"),
    *("no_declarado", "2008-2012", "2013-2018"),
}
SHARE_COLUMNS = {"cuota", "cuota_2018", "cuota_sup", "tasa_observada", "p_modelo"}  # fractions of 1
PERCENT_COLUMNS = {"observado", "predicho", "brecha", "brecha_lo", "brecha_hi"}  # already in percent
SCALES = {"k": 1e3, "K": 1e3, "M": 1e6, "thousand": 1e3, "mil": 1e3, "million": 1e6, "millones": 1e6, "billion": 1e9}
WORDS = (
    "zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
    "seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|"
    "dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|catorce|quince|veinte|treinta|cuarenta|"
    "cincuenta|sesenta|setenta|ochenta|noventa|cien"
)
VALUES = [*range(21), *range(30, 101, 10), *range(2, 16), *range(20, 101, 10)]
WORD_VALUES = dict(zip(WORDS.split("|"), VALUES, strict=True))
PERCENT = r"%|(?:percent|per cent|percentage points?|points?|por ciento|puntos)\b"
COUNTED = (
    r"(?:\w+ )?(?:households|people|persons|emigrants|municipalities|places|women|men|"
    r"hogares|personas|emigrantes|municipios|lugares|mujeres|hombres)\b"
)
NUMBER = re.compile(
    r"(?<![\w.])(?<![A-Za-z_]-)(?P<sign>(?<!\d)[-\u2212+])?"
    r"(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)(?P<exp>[eE][-+]?\d+)?"
    rf"(?P<scale>[kKM]\b| ?(?:thousand|mil|million|millones|billion)\b)?(?=\s*(?P<pct>{PERCENT})?)"
    rf"(?=\s*(?P<counted>{COUNTED})?)"
)
WORD_NUMBER = re.compile(rf"\b(?P<word>{WORDS})\b(?=[ -]+(?:(?P<pct>{PERCENT})|{COUNTED}))", re.IGNORECASE)
YEAR_BEFORE = re.compile(
    r"\b(?:in|since|during|by|until|en|desde|durante|hasta)\s+$|\b(?:19|20)\d\d\s*(?:[-\u2013]|to|and|through|a|y|al)\s*$",
    re.IGNORECASE,
)
LABEL_BEFORE = re.compile(r"\b(?:code|código|aged?|ages|edad|edades)\s+(?:\d+\s*[-\u2013]\s*)?$", re.IGNORECASE)
LABEL_AFTER = re.compile(r"(?:\s*[-\u2013]\s*\d+)?\s*(?:age (?:band|group)|years old|años)\b", re.IGNORECASE)
WINDOW = range(2008, 2019)  # any year of the study's window, when written as a date ("in 2016")
UP = re.compile(r"\b(?:rose|rise|rises|above|higher|more|increased?|up|gained|subi\w*|encima|mayor|aument\w*)\b", re.I)


@dataclass(frozen=True)
class Written:
    """One number as the text states it: its value in its own unit, and what the words around it say it is."""

    value: float
    decimals: int
    scale: float = 1.0
    percent: bool = False
    counted: bool = False
    positive: bool = False


def _is_label(m: re.Match[str], text: str) -> bool:
    """Return True for a number that names something: a code, an age, or a year.

    A bare study year is one, unless a unit follows it and nothing before it ("in", "since", a range) says it is a date.
    """
    raw, before = m.group("num"), text[: m.start()]
    if m.group("sign") or m.group("exp") or m.group("scale") or not raw.isdigit():
        return False
    if LABEL_BEFORE.search(before) or LABEL_AFTER.match(text, m.end()):
        return True
    if YEAR_BEFORE.search(before):
        return int(raw) in STUDY_YEARS or int(raw) in WINDOW
    return int(raw) in STUDY_YEARS and not (m.group("pct") or m.group("counted"))


def numbers(text: str) -> list[Written]:
    """Return every number the text states, labels left out (`_is_label`, and digits inside names)."""
    out = []
    for m in NUMBER.finditer(text):
        if _is_label(m, text):
            continue
        sign, num = (m.group("sign") or "").replace(MINUS, "-"), m.group("num").replace(",", "")
        value = float(f"{sign}{num}{m.group('exp') or ''}")
        decimals = len(num.partition(".")[2])
        clause = re.split(r"[.;,]\s", text[: m.start()])[-1] + re.split(r"[.;,]\s|\d", text[m.end() :])[0]
        out.append(
            Written(
                value,
                decimals,
                SCALES[(m.group("scale") or "").strip()] if m.group("scale") else 1.0,
                percent=bool(m.group("pct")),
                counted=bool(m.group("counted")),
                positive=sign == "+" or bool(UP.search(clause)),
            )
        )
    for m in WORD_NUMBER.finditer(text):
        value = float(WORD_VALUES[m.group("word").lower()])
        if value > 1:  # "one household" is an article, not a count
            out.append(Written(value, 0, percent=bool(m.group("pct")), counted=not m.group("pct")))
    return out


def _text_sources(text: str) -> list[tuple[float, str]]:
    return [(w.value * w.scale, "") for w in numbers(text)]


def evidence(call: tuple[str, dict[str, Any], dict[str, Any]]) -> list[tuple[float, str]]:
    """Return the (number, column) pairs one tool call gives as evidence.

    Only values the study holds count: cells of a query's rows or of the scan, and the text of a document. Echoed
    queries, column names, errors, municipality codes and any number the SQL itself spells out do not.
    """
    name, args, result = call
    if "error" in result:
        return []
    if name == "lookup_study":
        parts = [result, *result.get("hits", []), *result.get("sections", [])]
        return [s for p in parts for key in ("title", "snippet", "text") for s in _text_sources(str(p.get(key) or ""))]
    literals = sql_literals(str(args.get("sql", ""))) if name == "query_aggregates" else set()
    if literals is None:
        return []
    out: list[tuple[float, str]] = []
    for row in [*result.get("rows", []), *result.get("cells", [])]:
        for column, value in row.items():
            if column.lower() in CODE_COLUMNS or isinstance(value, bool) or value is None:
                continue
            if isinstance(value, int | float):
                out.append((float(value), column.lower()))
            else:
                out += _text_sources(str(value))
    return [(v, c) for v, c in out if v not in literals]


def matches(w: Written, source: tuple[float, str]) -> bool:
    """Return True when the source, in the unit the text gives, rounds to the written number with the same sign."""
    value, column = source
    if not math.isfinite(value):
        return False
    small = abs(value) <= 1
    factors = []
    if not (w.percent and (column in COUNT_COLUMNS or (column in SHARE_COLUMNS and small))):
        factors.append(1)
    if small and not w.counted and column not in COUNT_COLUMNS | PERCENT_COLUMNS:
        factors.append(100)
    for k in factors:
        got = round(value * k / w.scale, w.decimals)
        if got == w.value or (w.value > 0 and -got == w.value and not w.positive):
            return True
    return False


def check_live(
    answer: dict[str, Any], calls: dict[str, tuple[str, dict[str, Any], dict[str, Any]]]
) -> tuple[bool, list[bool]]:
    """Return whether every number in answer_short is backed by a cited result, and the same for each claim."""
    sources = {c["id"]: evidence(calls[c["id"]]) for c in answer["citations"]}

    def backed(text: str, ids: list[str]) -> bool:
        pool = [s for cid in ids for s in sources.get(cid, [])]
        return all(any(matches(w, s) for s in pool) for w in numbers(text))

    claims = [set(c["citation_ids"]) <= set(sources) and backed(c["text"], c["citation_ids"]) for c in answer["claims"]]
    return backed(answer["answer_short"], list(sources)), claims
