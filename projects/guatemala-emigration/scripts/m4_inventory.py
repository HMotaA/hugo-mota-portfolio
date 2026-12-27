"""M4 T-401 (judge): inventory of the 2002 report's cells at risk and of every value a reader recorded for them.

Reads only the public 2002 report's cell index and the extraction and M1 reading records (no census microdata, no
sealed file). Writes `data/budget/candidates.jsonl` (one line per cell at risk: class, published value, the other
recorded values with the reader letter that recorded each) and prints counts by class. EVALS section 5, rules 1-2.
Usage: python scripts/m4_inventory.py
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("m1_score", ROOT / "scripts" / "m1_score.py")
if _spec is None or _spec.loader is None:
    raise ImportError("scripts/m1_score.py")
m1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m1)

A1_FILE = "extraction/records/tilt/run1_rowshift/muni_a1_r5.json"
P89_FILE = "extraction/records/page89/a3_a1.json"
OUT = ROOT / "data/budget/candidates.jsonl"
Rates = dict[str, dict[str, list[int]]]
LETTER = {"vision_ocr": "V", "qwen": "Q", "claude_blind": "E", "row_qwen": "R"}


def cell_class(estado: str) -> str:
    """Return the sampler class of a cell from its acceptance label (EVALS 5, rule 1), or "fixed"."""
    if estado.startswith("dudoso"):
        return "empty"
    if "derivado" in estado:
        return "derived"
    if "variantes" in estado or "lectura que cuadra la columna" in estado:
        return "one_variant"
    if estado.startswith("verificado A1") or estado.startswith("verificado A4"):
        return "two_readers"
    if estado.startswith("verificado: suma de municipios"):
        return "one_reader"  # one Vision reading, accepted by the column sum
    raise ValueError(f"unknown acceptance label: {estado!r}")


def variable_order(index: list[dict[str, Any]]) -> dict[str, list[str]]:
    """Return each table's variables in index order (the column number j of the extraction records)."""
    order: dict[str, list[str]] = defaultdict(list)
    for r in index:
        if r["variable"] not in order[r["cuadro"]]:
            order[r["cuadro"]].append(r["variable"])
    return order


def _add(out: dict[str, set[tuple[str, int]]], cid: str, rec: dict[str, Any]) -> None:
    """Add every V, Q and E value of one extraction record (a value or a list of values) to cell cid."""
    for letter in ("V", "Q", "E"):
        got = rec.get(letter)
        for v in got if isinstance(got, list) else [got]:
            if v is not None:
                out[cid].add((letter, int(v)))


def _records(rel: str) -> list[tuple[list[str], dict[str, Any]]]:
    """Return (key parts, record) for every entry of an extraction record file."""
    return [(k.split("|"), v) for k, v in json.loads((ROOT / rel).read_text(encoding="utf-8")).items()]


def recorded(index: list[dict[str, Any]]) -> dict[str, set[tuple[str, int]]]:
    """Return {cell_id: {(reader letter, value)}} from the A1 records, the page-89 records and M1's reads."""
    order = variable_order(index)
    ids = {r["cell_id"] for r in index}
    out: dict[str, set[tuple[str, int]]] = defaultdict(set)
    page89 = [(["A3", *parts], rec) for parts, rec in _records(P89_FILE)]  # page 89 is table A3
    for (code, dept, row, col), rec in [*_records(A1_FILE), *page89]:
        cid = f"{code}|{dept}|{row}|{order[code][int(col)]}" if int(col) < len(order[code]) else ""
        if cid in ids:
            _add(out, cid, rec)
    reads = m1.load_reads()
    for reader, letter in LETTER.items():
        for cid, value in reads.get(reader, {}).items():
            if value is not None and cid in ids:
                out[cid].add((letter, value))
    return out


def reader_rates(index: list[dict[str, Any]]) -> dict[str, dict[str, list[int]]]:
    """Return {letter: {family: [wrong, read]}}: parsable M1 readings of the representative set vs published values."""
    published = {r["cell_id"]: r["value"] for r in index}
    reads = m1.load_reads()
    out: dict[str, dict[str, list[int]]] = {k: {f: [0, 0] for f in "ABCD"} for k in LETTER.values()}
    for row in m1.jl("data/eval/representative.jsonl"):
        cid = row["cell_id"]
        for reader, letter in LETTER.items():
            value = reads.get(reader, {}).get(cid)
            if value is None or published[cid] is None:
                continue  # a missing or unparsable reading is no reading
            out[letter][cid[0]][1] += 1
            out[letter][cid[0]][0] += int(value != published[cid])
    return out


def weights(cell_id: str, published: int, others: list[tuple[str, int]], rates: Rates) -> dict[int, float]:
    """Return {value: weight} for one cell under the rule's rule 2 (judge's own implementation)."""
    by_reader: dict[str, set[int]] = defaultdict(set)
    for letter, v in others:
        if v != published:
            by_reader[letter].add(v)
    out: dict[int, float] = defaultdict(float)
    for letter, vs in by_reader.items():
        wrong, read = rates[letter][cell_id[0]]
        for v in vs:
            out[v] += wrong / read / len(vs)
    total = sum(out.values())
    scale = 0.5 / total if total > 0.5 else 1.0  # noqa: PLR2004 - the rule's cap
    return {published: 1 - total * scale} | {v: w * scale for v, w in out.items()}


def moved_share(opts: list[list[tuple[int, float]]], published: tuple[int, ...], total: int) -> float:
    """Return, among the ways to fill the movable cells that keep the total, the weight of those that move one."""
    p_all = p_moved = 0.0
    for combo in itertools.product(*opts):
        values = tuple(v for v, _ in combo)
        if sum(values) == total:
            p = float(np.prod([w for _, w in combo]))
            p_all += p
            p_moved += p if values != published else 0.0
    return p_moved / p_all if p_moved > 0 else 0.0


def column_chance(cells: list[dict[str, Any]], check: int, rec: dict[str, set[tuple[str, int]]], rates: Rates) -> float:
    """Return the chance that a draw moves one column, 0 when it has an empty cell or no other value."""
    if any(c["value"] is None for c in cells):
        return 0.0
    movable = [c for c in cells if any(v != c["value"] for _, v in rec.get(c["cell_id"], set()))]
    opts = [list(weights(c["cell_id"], c["value"], sorted(rec[c["cell_id"]]), rates).items()) for c in movable]
    published = tuple(c["value"] for c in movable)
    fixed = sum(c["value"] for c in cells) - sum(published)
    return moved_share(opts, published, check - fixed)


def moving_chance(index: list[dict[str, Any]], rec: dict[str, set[tuple[str, int]]], rates: Rates) -> list[float]:
    """Return, per column that can move, the chance a draw moves it (accepted tries only; the 1,000-try cap ignored)."""
    checks = m1_checks()
    cols: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in index:
        cols[(r["cuadro"], r["departamento"], r["variable"])].append(r)
    chances = [column_chance(cells, checks[key], rec, rates) for key, cells in cols.items()]
    return [p for p in chances if p > 0]


def m1_checks() -> dict[tuple[str, str, str], int]:
    """Return the printed department totals (src/eval_sets.printed_checks)."""
    sys.path.insert(0, str(ROOT))
    from src.eval_sets import printed_checks  # noqa: PLC0415 - the project package, found from ROOT

    return printed_checks(ROOT / "data/ine2002")


def main() -> int:
    """Write the candidate inventory and print counts by class."""
    index = m1.jl("data/cells/index.jsonl")
    rec = recorded(index)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    n_class: Counter[str] = Counter()
    n_alt: Counter[str] = Counter()
    with OUT.open("w", encoding="utf-8") as fh:
        for r in index:
            cls = cell_class(r["estado"])
            n_class[cls] += 1
            others = sorted({(k, v) for k, v in rec.get(r["cell_id"], set()) if v != r["value"]})
            if others:
                n_alt[cls] += 1
            if cls == "one_reader" and not others:
                continue
            fh.write(
                json.dumps(
                    {"cell_id": r["cell_id"], "class": cls, "published": r["value"], "others": others},
                    ensure_ascii=False,
                )
                + "\n"
            )
    summary = {"cells": len(index), "by_class": dict(n_class), "with_another_value": dict(n_alt)}
    rates = reader_rates(index)
    chances = moving_chance(index, rec, rates)
    p_any = 1 - float(np.prod([1 - p for p in chances]))
    moving = {"columns": len(chances), "p_any_per_draw": round(p_any, 6), "expected_of_200": round(200 * p_any, 3)}
    print(json.dumps(summary | {"rates": rates, "moving": moving}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
