"""M1 T-102 (judge-written): one box per municipal count cell, rebuilt from the method, in data/work/boxes.jsonl.

The original working folder (with muni_raw.json and muni_verified.json) is gone. The bulk geometry is rebuilt by the
method's own OCR and grid steps (scripts/m1_ocr_pages.sh, then extraction/method/combine.py in data/work); a box is
export_cells.cell_box over that geometry. Cells the method re-boxed keep the method's recorded box, in this order of
precedence: manual_read3/d1_boxes.json, tilt/boxes_v2.json, lost_rows_boxes.json (recovered rows), and
tilt/boxes_p89.json (page 89, in the screenshot's coordinates). Rows are matched to the published long CSV in order
within each department block; a recovered row has no OCR row and takes its recorded box.

usage: python scripts/m1_boxes.py [data/work]
Prints one summary line (JSON); writes data/work/boxes.jsonl and data/work/boxes_summary.json.
"""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extraction" / "method"))
from export_cells import cell_box  # noqa: E402

REC = ROOT / "extraction" / "records"
Recorded = tuple[dict[str, dict[str, object]], dict[str, list[list[float]]]]
LONG = ROOT / "data" / "ine2002" / "censo2002_municipios_formato_largo.csv"


def long_cells() -> dict[tuple[str, str], list[dict[str, str]]]:
    """Return the published count cells (averages left out) grouped by table and department, in file order."""
    out: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    with LONG.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if not r["estado"].startswith("promedio"):
                out[(r["cuadro"], r["departamento"])].append(r)
    return out


def columns() -> dict[str, list[str]]:
    """Return each table's variables in column order (the department CSV header)."""
    cols = {}
    for p in sorted((ROOT / "data" / "ine2002").glob("cuadro_*_departamentos.csv")):
        code = p.name.split("_")[1]
        with p.open(encoding="utf-8") as f:
            cols[code] = next(csv.reader(f))[1:]
    return cols


def special_boxes() -> dict[str, dict[str, object]]:
    """Return the method's recorded boxes by cell key 'code|dept|row|col', the most specific source first."""
    out: dict[str, dict[str, object]] = {}
    p89 = json.loads((REC / "tilt" / "boxes_p89.json").read_text(encoding="utf-8"))
    for key, v in p89.items():
        out[key] = {"image": "page89_screenshot", "box": v["rec/a3"][:4], "source": "tilt/boxes_p89.json"}
    for name in ("tilt/boxes_v2.json", "manual_read3/d1_boxes.json"):
        for key, v in json.loads((REC / name).read_text(encoding="utf-8")).items():
            out[key] = {"image": "page", "page": v[0], "box": v[1:5], "source": name}
    return out


def block_rows(raw: dict[str, Any], code: str, dept: str) -> list[dict[str, Any]] | None:
    """Return the rebuilt OCR rows of one department block, or None when the rebuild did not find the block."""
    blocks = [b for b in raw.get(code, {}).get("blocks", []) if b["dept"] == dept]
    return blocks[0]["munis"] if blocks else None


def cell_record(
    c: dict[str, str], j: int, m: dict[str, Any] | None, recorded: Recorded, recovered: bool
) -> dict[str, Any]:
    """Return the box record of one published cell; the method's recorded boxes win over the rebuilt geometry."""
    special, lost = recorded
    code, dept, i, label = c["cuadro"], c["departamento"], int(c["fila"]), c["municipio_ocr"]
    key = f"{code}|{dept}|{i}|{j}"
    rec: dict[str, Any] = {
        "cell": key,
        "cuadro": code,
        "departamento": dept,
        "fila": i,
        "col": j,
        "variable": c["variable"],
        "pagina_pdf": int(c["pagina_pdf"]),
        "estado": c["estado"],
    }
    if key in special:
        return rec | special[key]
    if recovered:
        return rec | {
            "image": "page",
            "page": int(c["pagina_pdf"]),
            "box": lost[f"{code}|{dept}|{label}"][j],
            "source": "lost_rows_boxes.json",
        }
    if m is not None:
        return rec | {"image": "page", "page": m["page"], "box": list(cell_box(m, j)), "source": "rebuilt"}
    return rec | {"image": None, "box": None, "source": "none"}


def build(work: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Return one box record per published count cell and a summary of sources and unmatched blocks."""
    raw = json.loads((work / "muni_raw.json").read_text(encoding="utf-8"))
    lost = json.loads((REC / "lost_rows_boxes.json").read_text(encoding="utf-8"))
    special, cols = special_boxes(), columns()
    records: list[dict[str, Any]] = []
    unmatched: list[dict[str, Any]] = []
    agree: Counter[bool] = Counter()
    for (code, dept), cells in long_cells().items():
        rows = defaultdict(list)
        for c in cells:
            rows[int(c["fila"])].append(c)
        ocr_rows = block_rows(raw, code, dept)
        lost_here = {k.split("|", 2)[2] for k in lost if k.startswith(f"{code}|{dept}|")}
        n_ocr = sum(1 for i in rows if rows[i][0]["municipio_ocr"] not in lost_here)
        if ocr_rows is None or len(ocr_rows) != n_ocr:
            unmatched.append(
                {
                    "cuadro": code,
                    "departamento": dept,
                    "filas": len(rows),
                    "ocr": None if ocr_rows is None else len(ocr_rows),
                    "recuperadas": len(lost_here),
                }
            )
            ocr_rows = None
        k = 0
        for i in sorted(rows):
            label = rows[i][0]["municipio_ocr"]
            m = None
            if label not in lost_here and ocr_rows is not None:
                m, k = ocr_rows[k], k + 1
            for c in rows[i]:
                rec = cell_record(c, cols[code].index(c["variable"]), m, (special, lost), label in lost_here)
                if rec["source"] == "rebuilt" and c["valor"] != "" and m is not None:
                    j = rec["col"]
                    if m["cells"][j] is not None:
                        agree[m["cells"][j] == int(c["valor"])] += 1
                records.append(rec)
    summary = {
        "cells": len(records),
        "sources": dict(Counter(r["source"] for r in records)),
        "unmatched_blocks": unmatched,
        "rebuilt_ocr_equals_published": {"yes": agree[True], "no": agree[False]},
    }
    return records, summary


def main(argv: list[str]) -> int:
    """CLI: [work_dir]; write boxes.jsonl and boxes_summary.json there and print the summary line."""
    work = Path(argv[0]) if argv else ROOT / "data" / "work"
    records, summary = build(work)
    with (work / "boxes.jsonl").open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n")
    (work / "boxes_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {k: v for k, v in summary.items() if k != "unmatched_blocks"}
            | {"unmatched_blocks": len(summary["unmatched_blocks"])}
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
