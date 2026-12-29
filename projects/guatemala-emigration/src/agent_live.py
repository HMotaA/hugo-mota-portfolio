"""The live number check of "Ask the study": what may count as evidence, and how a written number must match it.

Stricter than `src/agent_check.py`, which stays as it was because `src/eval_agent.py` scored the published results
with it (docs/prereg-agent.md). Only `src/agent_loop.py` uses this module.

It compares numbers, not meanings, so these get past it:
- a number that is in a cited result but means something else there (a type's number as a count of households);
- a study year or a label word before an invented figure ("in 2012 municipalities", "type 9", "a 95% interval");
- a number the question itself holds, repeated as if the study had found it;
- fractions and comparisons in words ("half", "doubled"), and digits inside a name ("Q777", "group-77");
- a number in words with no listed noun after it ("seventy-seven left");
- echoes that are no literal in the SELECT list: count(*) over a LIMIT n, or the aliases of an UNPIVOT;
- a literal hidden in arithmetic on a column (`count(*) * 0 + 70 + 7.7`);
- the direction of a change when the source is positive ("fell 5.55" for a rise of 5.55).
These are refused though they may be right: a total the model worked out itself (the cost of allowing copies only), a
decimal comma ("3,83 %"), "1 in 26", and a value equal to a number in the SELECT list (100.0 from
`round(100 * share, 1)`).
"""

import re
from dataclasses import dataclass
from typing import Any

from src.agent_check import MINUS, STUDY_YEARS
from src.agent_tools import sql_literals

CODE_COLUMNS = {"muni_2002", "departamento", "dep", "t"}  # codes and years, never figures
COUNT_COLUMNS = {
    *("y", "n", "si", "base", "hogares", "hogares_base", "persona_anios", "eventos", "municipios"),
    *("no_declarado", "2008-2012", "2013-2018", "pagina_pdf"),
}
SHARE_COLUMNS = {"cuota", "cuota_2018", "cuota_sup", "tasa_observada", "p_modelo"}  # fractions of 1
PERCENT_COLUMNS = {"observado", "predicho", "brecha", "brecha_lo", "brecha_hi"}  # already in percent
THOUSAND, HUNDRED = 1000, 100
SCALES = {"k": 1e3, "K": 1e3, "M": 1e6, "thousand": 1e3, "mil": 1e3, "million": 1e6, "millones": 1e6, "billion": 1e9}
NAMES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
    "eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million "
    "dos tres cuatro cinco seis siete ocho nueve diez doce trece catorce quince "
    "veinte treinta cuarenta cincuenta sesenta setenta ochenta noventa cien mil millones"
)
VALUES = [
    *(*range(21), *range(30, 101, 10), THOUSAND, 10**6),
    *(*range(2, 11), *range(12, 16), *range(20, 101, 10), THOUSAND, 10**6),
]
WORDS = dict(zip(NAMES.split(), VALUES, strict=True))
PERCENT = r"%|(?:percent|per cent|percentage points?|points?|por ciento|puntos)\b"
COUNTED = (
    r"(?:\w+ )?(?:households|people|persons|emigrants|municipalities|places|women|men|"
    r"hogares|personas|emigrantes|municipios|lugares|mujeres|hombres)\b"
)
NUMBER = re.compile(
    r"(?:(?<![\w.])|(?<=[A-Za-z_])(?=\d+\.\d))(?P<sign>(?<![\w%])[-\u2212+])?"
    r"(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)(?P<exp>[eE][-+]?\d+)?"
    rf"(?P<scale>[kKM]\b| ?(?:thousand|mil|million|millones|billion)\b)?(?=\s*(?P<pct>{PERCENT})?)"
    rf"(?=\s*(?P<counted>{COUNTED})?)"
)
WORD = rf"(?:{'|'.join(WORDS)})"
WORD_NUMBER = re.compile(  # {0,12} keeps a long run of number words fast
    rf"(?<!\d)(?<!\d )\b(?P<words>{WORD}(?:(?:[ -]|\s+(?:and|y)\s+){WORD}){{0,12}})\b"
    rf"(?=[ -]+(?:(?P<pct>{PERCENT})|{COUNTED}))",
    re.IGNORECASE,
)
YEARS = r"(?:19|20)\d\d\s*(?:[-\u2013]|to|and|through|a|y|al)"
YEAR_BEFORE = re.compile(
    rf"(?:\b(?:in|since|during|until|en|desde|durante|hasta|the|this|that|its|their|los|las|sus)|\b{YEARS})\s*$",
    re.IGNORECASE,
)
LABEL_BEFORE = re.compile(  # "Part 2", "type 3", "codes (1/2)", "municipality 805", "aged 15-19", "children 7-14"
    r"\b(?:(?:(?P<code>codes?|código|muni_2002|municipality|municipio|department|departamento)|part|parte|type|tipo|aged"
    r"|ages|edades|age (?:group|band))\s+[(=]?\s*(?:\d+\s*[-\u2013/]\s*)?"
    r"|(?:age|edad|children|men|women|niños|hombres|mujeres)\s+\d+\s*[-\u2013]\s*)$",
    re.IGNORECASE,
)
AGES_BEFORE = re.compile(r"\b(?:age|edad|children|men|women|niños|hombres|mujeres)\s+$", re.IGNORECASE)
AGES = re.compile(r"\d+[-\u2013]\d")
LABEL_AFTER = re.compile(  # "the 20-24 age band", "a 95% interval", "the 90% flag"
    r"(?:[-\u2013]\d+)?\s*(?:age (?:band|group))\b"
    r"|(?<=9[05])%\s+(?:interval|level|flag|CI|confidence)\b",
    re.IGNORECASE,
)
MAX_CODE = 2217  # the last municipality code
MAX_LABEL = 120  # no age, part or type is higher
MUNICIPALITIES = 331.0  # the one figure of the study that config/agent_prompt.yaml gives
WINDOW = range(2008, 2019)  # any year of the study's window, when written as a date ("in 2016")
UP = re.compile(r"\b(?:rose|rises?|above|higher|more|increased?|up|gained|subi\w*|encima|mayor|aument\w*)\b", re.I)
DOWN = re.compile(r"\b(?:fell|falls?|below|lower|less|fewer|decreased?|down|baj\w*|debajo|menor|menos)\b", re.I)
NEAR = 60  # characters around a number that are read for what it is

Call = tuple[str, dict[str, Any], dict[str, Any]]  # a tool's name, arguments and result


@dataclass(frozen=True)
class Written:
    """One number as the text states it: its value in its own unit, and what the words around it say it is."""

    value: float
    decimals: int
    scale: float = 1.0
    percent: bool = False
    counted: bool = False
    positive: bool = False


def _is_year(value: int, before: str, unit: str | None) -> bool:
    """Return True for a study year; with a noun after it, or outside the study's years, only when written as a date."""
    dated = bool(YEAR_BEFORE.search(before))
    return (value in STUDY_YEARS and (dated or not unit)) or (value in WINDOW and dated and not unit)


def _is_named(m: re.Match[str], value: int, before: str, text: str, after: bool) -> bool:
    """Return True for a code, an age range, a part or a type, by the words around it."""
    named = LABEL_BEFORE.search(before)
    if (named and named.group("code")) or re.search(r"[A-Za-z_]-$", before):
        return value <= MAX_CODE
    ages = AGES_BEFORE.search(before) and AGES.match(text, m.start())
    return value <= MAX_LABEL and bool(after or named or ages)


def _is_label(m: re.Match[str], before: str, text: str) -> bool:
    """Return True for a number that names something: a code, an age range, a part, an interval's level or a year.

    Nothing that counts or measures is a label: no counted noun or percent sign may follow, but for an interval's level.
    A year keeps its noun when a word before it ("in", "the", a range) says it is a date.
    """
    raw = m.group("num")
    if text.startswith("th percentile", m.end()):
        return float(raw.replace(",", "")) <= HUNDRED
    if m.group("sign") or m.group("exp") or m.group("scale") or not raw.isdigit():
        return False
    value, unit = int(raw), m.group("pct") or m.group("counted")
    if _is_year(value, before, unit):
        return True
    after = bool(LABEL_AFTER.match(text, m.end()))
    return (after or not unit) and _is_named(m, value, before, text, after)


def numbers(text: str) -> list[Written]:
    """Return every number the text states, labels left out (`_is_label`, and digits inside names)."""
    out = []
    for m in NUMBER.finditer(text):
        before = text[max(0, m.start() - NEAR) : m.start()]
        if _is_label(m, before, text):
            continue
        sign, num = (m.group("sign") or "").replace(MINUS, "-"), m.group("num").replace(",", "")
        after = re.split(r"[.;,]\s|\d", text[m.end() : m.end() + NEAR])[0]
        clause = re.split(r"[.;,]\s", before)[-1] + after
        out.append(
            Written(
                float(f"{sign}{num}{m.group('exp') or ''}"),
                len(num.partition(".")[2]),
                SCALES[m.group("scale").strip()] if m.group("scale") else 1.0,
                percent=bool(m.group("pct")),
                counted=bool(m.group("counted")),
                positive=sign == "+" or bool(UP.search(clause) and not DOWN.search(clause)),
            )
        )
    for m in WORD_NUMBER.finditer(text):
        value = _word_value(m.group("words"))
        if value > 1:  # "one household" is an article, not a count
            out.append(Written(value, 0, percent=bool(m.group("pct")), counted=not m.group("pct")))
    return out


def _word_value(words: str) -> float:
    """Return the value of a number in words: "two hundred thousand", "seventy-seven", "cuarenta y cinco"."""
    total = current = 0
    for n in [WORDS[w] for w in re.findall(r"\w+", words.lower()) if w in WORDS]:
        if n >= THOUSAND:
            total, current = total + max(current, 1) * n, 0
        else:
            current = max(current, 1) * n if n == HUNDRED else current + n
    return float(total + current)


def _text_sources(text: str) -> list[tuple[float, str]]:
    return [(w.value * w.scale, "") for w in numbers(text)]


def _document_evidence(result: dict[str, Any]) -> list[tuple[float, str]]:
    """Return the numbers in the titles and texts that the document tool gives."""
    parts = [result, *result.get("hits", []), *result.get("sections", [])]
    return [s for p in parts for key in ("title", "snippet", "text") for s in _text_sources(str(p.get(key) or ""))]


def _cell_evidence(column: str, value: object) -> list[tuple[float, str]]:
    """Return what one table cell gives: its number, or the numbers in its text; a municipality code gives nothing."""
    if column.lower() in CODE_COLUMNS or isinstance(value, bool) or value is None:
        return []
    if isinstance(value, int | float):
        return [(float(value), column.lower())]
    return _text_sources(str(value))


def evidence(call: Call) -> list[tuple[float, str]]:
    """Return the (number, column) pairs one tool call gives as evidence.

    Only values the study holds count: cells of a query's rows or of the scan, and the text of a document. Echoed
    queries, column names, errors, municipality codes and any number the SQL itself spells out do not.
    """
    name, args, result = call
    if "error" in result:
        return []
    if name == "lookup_study":
        return _document_evidence(result)
    literals = sql_literals(str(args.get("sql", ""))) if name == "query_aggregates" else set()
    if literals is None:
        return []
    rows = [*result.get("rows", []), *result.get("cells", [])]
    out = [s for row in rows for column, value in row.items() for s in _cell_evidence(column, value)]
    return [(v, c) for v, c in out if v not in literals]


def _factors(w: Written, value: float, column: str) -> list[int]:
    """Return what the source may be multiplied by to reach the text's unit: 1 as it stands, 100 for a share."""
    small = abs(value) <= 1
    factors = []
    no_percent = column in COUNT_COLUMNS or (column in SHARE_COLUMNS and small) or (column and abs(value) > HUNDRED)
    if not (w.percent and no_percent):
        factors.append(1)
    if small and not w.counted and column not in COUNT_COLUMNS | PERCENT_COLUMNS:
        factors.append(100)
    return factors


def matches(w: Written, source: tuple[float, str]) -> bool:
    """Return True when the source, in the unit the text gives, rounds to the written number with the same sign."""
    value, column = source
    half = 0.5 * 10.0**-w.decimals * (1 + 1e-9)
    found = [value * k / w.scale for k in _factors(w, value, column)]
    return any(abs(x - w.value) <= half or (w.value > 0 and not w.positive and abs(x + w.value) <= half) for x in found)


def backed(text: str, sources: list[tuple[float, str]]) -> bool:
    """Return whether every number in the text matches one of the sources."""
    return all(any(matches(w, s) for s in sources) for w in numbers(text))


def asked(question: str) -> list[tuple[float, str]]:
    """Return the numbers the question itself holds: an answer may repeat them ("of the 16 rows", "not for 2030")."""
    return [(float(n), "") for n in re.findall(r"\d+(?:\.\d+)?", question.replace(",", ""))]


def check_live(answer: dict[str, Any], calls: dict[str, Call], question: str) -> tuple[bool, list[bool]]:
    """Return whether every number in answer_short is in a cited result or the question, and the same for each claim."""
    sources = {c["id"]: evidence(calls[c["id"]]) for c in answer["citations"]}
    given = asked(question)
    claims = [
        set(c["citation_ids"]) <= set(sources)
        and backed(c["text"], [*given, *(s for i in c["citation_ids"] for s in sources[i])])
        for c in answer["claims"]
    ]
    return backed(answer["answer_short"], [*given, *(s for found in sources.values() for s in found)]), claims


def drop_unbacked(answer: dict[str, Any], calls: dict[str, Call], question: str) -> None:
    """Empty the texts that carry no citation when they hold a number from nowhere.

    They are closest_honest_answer and, in a refusal, answer_short; the refusal itself stands. Their numbers may come
    from any tool result, from the question ("no figures for 2030") or from the prompt (MUNICIPALITIES).
    """
    sources = [*asked(question), (MUNICIPALITIES, ""), *(s for call in calls.values() for s in evidence(call))]
    if not backed(answer["closest_honest_answer"] or "", sources):
        answer["closest_honest_answer"] = None
    if answer["refused"] and not backed(answer["answer_short"], sources):
        answer["answer_short"] = ""
