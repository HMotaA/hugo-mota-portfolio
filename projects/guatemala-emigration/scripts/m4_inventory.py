"""M4 T-401 (judge): inventory of the 2002 report's cells at risk and of every value a reader recorded for them.

Reads only the public 2002 report's cell index and the extraction and M1 reading records (no census microdata, no
sealed file). Writes `data/budget/candidates.jsonl` (one line per cell at risk: class, published value, the other
recorded values with the reader letter that recorded each) and prints counts by class. EVALS section 5, rules 1-2.
Usage: python scripts/m4_inventory.py
"""

from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("m1_score", ROOT / "scripts" / "m1_score.py")
if _spec is None or _spec.loader is None:
    raise ImportError("scripts/m1_score.py")
m1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m1)

A1_FILE = "extraction/records/tilt/run1_rowshift/muni_a1_r5.json"
P89_FILE = "extraction/records/page89/a3_a1.json"
OUT = ROOT / "data/budget/candidates.jsonl"
LETTER = {"vision_ocr": "V", "qwen": "Q", "claude_blind": "E"}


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


def recorded(index: list[dict[str, Any]]) -> dict[str, set[tuple[str, int]]]:
    """Return {cell_id: {(reader letter, value)}} from the A1 records, the page-89 records and M1's reads."""
    order = variable_order(index)
    ids = {r["cell_id"] for r in index}
    out: dict[str, set[tuple[str, int]]] = defaultdict(set)
    a1 = json.loads((ROOT / A1_FILE).read_text(encoding="utf-8"))
    for key, rec in a1.items():
        code, dept, row, col = key.split("|")
        if int(col) >= len(order[code]):
            continue
        cid = f"{code}|{dept}|{row}|{order[code][int(col)]}"
        if cid not in ids:
            continue
        out[cid] |= {("V", v) for v in rec.get("V") or [] if v is not None}
        for letter in ("Q", "E"):
            got = rec.get(letter)
            for v in got if isinstance(got, list) else [got]:
                if v is not None:
                    out[cid].add((letter, int(v)))
    for reader, by_cell in m1.load_reads().items():
        for cid, value in by_cell.items():
            if reader in LETTER and value is not None and cid in ids:
                out[cid].add((LETTER[reader], value))
    return out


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
    print(json.dumps({"cells": len(index), "by_class": dict(n_class), "with_another_value": dict(n_alt)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
