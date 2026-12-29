"""Cell index of the 2002 report: joins the published long CSV with the box records (brief B-056, M1 T-103)."""

import csv
import json
import sys
from pathlib import Path
from typing import Any

from src.cli import arguments

SCHEMA_VERSION = "1.0"
REASON_NOT_PARSED = "block not parsed by the T-102 rebuild"
REASON_SCREENSHOT = "page 89: box is on a screenshot, not the rendered page"
REASON_NO_RECORD = "no box record"
DEFAULT_ARGS = [
    "data/ine2002/censo2002_municipios_formato_largo.csv",
    "data/work/boxes.jsonl",
    "extraction/records/tilt/boxes_v2.json",
    "data/cells/index.jsonl",
]


def load_published(path: Path) -> list[dict[str, str]]:
    """Return the long CSV's count cells in file order (rows whose estado starts with 'promedio' left out)."""
    with path.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if not r["estado"].startswith("promedio")]


def load_boxes(path: Path) -> dict[tuple[str, str, int, str], dict[str, Any]]:
    """Return the box records of boxes.jsonl keyed by (cuadro, departamento, fila, variable)."""
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    boxes = {(b["cuadro"], b["departamento"], b["fila"], b["variable"]): b for b in records}
    if len(boxes) != len(records):
        raise ValueError(f"{path}: {len(records) - len(boxes)} box records repeat a cell")
    return boxes


def tilted_pages(path: Path) -> set[int]:
    """Return the pages that hold a per-row tilt box (the first item of every value in boxes_v2.json)."""
    return {int(v[0]) for v in json.loads(path.read_text(encoding="utf-8")).values()}


def cell_row(pub: dict[str, str], box: dict[str, Any] | None, tilted: set[int]) -> dict[str, Any]:
    """Return the index row (cell.schema.json v1.0) of one published cell and its box record."""
    reason: str | None = None
    page = int(pub["pagina_pdf"])
    coords: list[float] | None = None
    if box is None:
        reason = REASON_NO_RECORD
    elif box["image"] == "page" and box["box"] is not None:
        page = int(box["page"])
        coords = [float(x) for x in box["box"]]
    elif box["image"] == "page89_screenshot":
        reason = REASON_SCREENSHOT
    else:
        reason = REASON_NOT_PARSED
    return {
        "schema_version": SCHEMA_VERSION,
        "cell_id": f"{pub['cuadro']}|{pub['departamento']}|{pub['fila']}|{pub['variable']}",
        "cuadro": pub["cuadro"],
        "departamento": pub["departamento"],
        "municipio_ocr": pub["municipio_ocr"],
        "fila": int(pub["fila"]),
        "variable": pub["variable"],
        "page": page,
        "box": coords,
        "box_missing_reason": reason,
        "value": int(pub["valor"]) if pub["valor"] != "" else None,
        "estado": pub["estado"],
        "lectores": pub["lectores"],
        "tilted_page": page in tilted,
        "split": "none",
    }


def main(argv: list[str]) -> int:
    """CLI: [long_csv boxes_jsonl tilt_json out_jsonl]; writes the cell index."""
    given = arguments(argv or DEFAULT_ARGS, "long_csv boxes_jsonl tilt_json out_jsonl")
    long_csv, boxes_jsonl, tilt_json, out_jsonl = (Path(a) for a in given)
    boxes = load_boxes(boxes_jsonl)
    tilted = tilted_pages(tilt_json)
    rows = [
        cell_row(p, boxes.get((p["cuadro"], p["departamento"], int(p["fila"]), p["variable"])), tilted)
        for p in load_published(long_csv)
    ]
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    with out_jsonl.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n")
    print(json.dumps({"cells": len(rows), "with_box": sum(r["box"] is not None for r in rows)}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
