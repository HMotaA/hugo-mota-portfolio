"""Number checker for "Ask the study" answers (M6 T-606, judge-written; EVALS §4, agent-eval rule 3).

Every number written in `answer_short` and in each claim must match a number in a tool result the answer cites
(a claim: its own `citation_ids`; `answer_short`: any cited result). A written number matches a source number when
the source, times 1 or 100, rounded to as many decimals as the writer used, equals it. Study years are exempt.
"""

import json
import re
from typing import Any

MINUS = "\u2212"
NUMBER = re.compile(
    r"(?<![\w.\-\u2212])[-\u2212]?\d{1,3}(?:,\d{3})+(?:\.\d+)?(?![\w])"
    r"|(?<![\w.\-\u2212])[-\u2212]?\d+(?:\.\d+)?(?![\w])"
)
STUDY_YEARS = {1981, 1992, 1994, 2002, 2007, 2008, 2009, 2012, 2013, 2017, 2018}
SCALES = (1, 100)


def written_numbers(text: str) -> list[tuple[float, int]]:
    """Return each number in the text as (value, decimals written), study years left out."""
    out = []
    for m in NUMBER.finditer(text):
        raw = m.group(0).replace(MINUS, "-").replace(",", "")
        decimals = len(raw.split(".")[1]) if "." in raw else 0
        value = float(raw)
        if decimals == 0 and abs(value) in STUDY_YEARS:
            continue
        out.append((value, decimals))
    return out


def source_numbers(result: object) -> list[float]:
    """Return every number in a tool result: JSON numbers, numeric strings and numbers inside text."""
    if isinstance(result, bool) or result is None:
        return []
    if isinstance(result, int | float):
        return [float(result)]
    if isinstance(result, str):
        return [v for v, _ in written_numbers(result)] + [
            float(y) for y in re.findall(r"\b\d{4}\b", result) if int(y) in STUDY_YEARS
        ]
    if isinstance(result, dict):
        return [n for v in result.values() for n in source_numbers(v)]
    if isinstance(result, list):
        return [n for v in result for n in source_numbers(v)]
    return source_numbers(json.dumps(result, default=str))


def supported(number: tuple[float, int], sources: list[float]) -> bool:
    """Return True when a source, times 1 or 100 and rounded to the written decimals, equals the number.

    A number written without sign may match a negative source ("5.55 points lower"); never the reverse.
    """
    value, decimals = number
    for s in sources:
        for k in SCALES:
            if round(s * k, decimals) == round(value, decimals) or round(abs(s) * k, decimals) == value:
                return True
    return False


def check(answer: dict[str, Any], results: dict[str, object]) -> dict[str, Any]:
    """Return {"ok", "unsupported", "claims"}: unsupported numbers by place, and per claim whether its numbers hold."""
    cited = {c["id"] for c in answer.get("citations", [])}
    unknown = sorted(cited - set(results))
    all_sources = [n for cid in sorted(cited & set(results)) for n in source_numbers(results[cid])]
    unsupported = [
        ("answer_short", v)
        for v, d in written_numbers(answer.get("answer_short", ""))
        if not supported((v, d), all_sources)
    ]
    per_claim = []
    for i, claim in enumerate(answer.get("claims", [])):
        ids = [c for c in claim["citation_ids"] if c in results]
        srcs = [n for c in ids for n in source_numbers(results[c])]
        bad = [v for v, d in written_numbers(claim["text"]) if not supported((v, d), srcs)]
        bad_ids = [c for c in claim["citation_ids"] if c not in cited]
        unsupported += [(f"claims[{i}]", v) for v in bad]
        per_claim.append(not bad and not bad_ids)
        unknown += bad_ids
    return {
        "ok": not unsupported and not unknown,
        "unsupported": unsupported,
        "unknown_citations": sorted(set(unknown)),
        "claims": per_claim,
    }
