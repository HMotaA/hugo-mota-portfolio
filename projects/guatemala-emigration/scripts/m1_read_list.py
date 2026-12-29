"""M1 T-108 prep: page-89 crops from the screenshot, and the read list every reader reads (judge-written).

The read list holds every cell of the drawn sets and the decoy pools (data/eval/*.jsonl), each with its crop:
- boxed cells: the 4.4-scale crop that T-104 wrote (`s44/pNNN/<crop_name>.png`), checked against crops.sha256;
- page-89 cells (A3 only, no box on the rendered page): a plain grey crop of the recorded box on the page-89
  screenshot (`extraction/records/page89/p89_screenshot.webp`, boxes keyed "screenshot row|column"), written to
  `p89/<crop_name>.png`. Screenshot rows run department row, then its municipalities, in the order below; the mapping
  was checked against the method's own Vision reads (378 of 423 accepted values found under it, 1 under the
  no-department-row alternative).
The list carries no value, status or set name: readers see only crop paths. Order: sorted by crop path.
"""

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.crops import crop_44, crop_name  # noqa: E402 - after the path insert

P89_BLOCKS = (("Izabal", 5), ("Zacapa", 10), ("Chiquimula", 11), ("Jalapa", 7), ("Jutiapa", 17))
SET_FILES = ("representative.jsonl", "hard_set.jsonl", "decoys.jsonl")
COLUMN_FILES = ("columns_test.jsonl", "columns_validation.jsonl")


def p89_row(departamento: str, fila: int) -> int:
    """Return the screenshot row of a municipality: its department's block start, + 1 for the department row."""
    start = 0
    for dept, n in P89_BLOCKS:
        if dept == departamento:
            if not 0 <= fila < n:
                raise ValueError(f"fila {fila} outside {dept}'s {n} rows")
            return start + 1 + fila
        start += n + 1
    raise ValueError(f"{departamento!r} is not on page 89")


def wanted_cells(eval_dir: Path) -> list[str]:
    """Return the sorted cell ids of every drawn set and decoy pool."""
    ids: set[str] = set()
    for name in SET_FILES:
        ids |= {json.loads(line)["cell_id"] for line in (eval_dir / name).read_text(encoding="utf-8").splitlines()}
    for name in COLUMN_FILES:
        for line in (eval_dir / name).read_text(encoding="utf-8").splitlines():
            ids |= set(json.loads(line)["cell_ids"])
    return sorted(ids)


def p89_crop(shot: Image.Image, boxes: dict[str, list[float]], cell: dict[str, Any], col: int) -> np.ndarray:
    """Return the grey screenshot crop of a page-89 cell (column = index of its variable in the A3 header)."""
    key = f"{p89_row(cell['departamento'], int(cell['fila']))}|{col}"
    return crop_44(shot, tuple(boxes[key]))  # type: ignore[arg-type]


def build(
    index: dict[str, dict[str, Any]], ids: list[str], a3_vars: list[str], crops: Path, records: Path
) -> list[dict[str, Any]]:
    """Write the page-89 crops and return the read list rows (cell_id, crop, crop_sha256)."""
    listed = {}
    for line in (crops.parent / "crops.sha256").read_text(encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    shot = Image.open(records / "page89" / "p89_screenshot.webp")
    boxes = json.loads((records / "page89" / "boxes.json").read_text(encoding="utf-8"))["boxes"]
    rows = []
    for cid in ids:
        cell = index[cid]
        if cell["box"] is not None:
            rel = f"s44/p{cell['page']:03d}/{crop_name(cid)}.png"
            digest = hashlib.sha256((crops / rel).read_bytes()).hexdigest()
            if digest != listed[rel]:
                raise ValueError(f"{rel} differs from crops.sha256")
        elif cell["page"] == 89 and cell["cuadro"] == "A3":  # noqa: PLR2004 - the screenshot page
            rel = f"p89/{crop_name(cid)}.png"
            (crops / "p89").mkdir(parents=True, exist_ok=True)
            Image.fromarray(p89_crop(shot, boxes, cell, a3_vars.index(cell["variable"]))).save(
                crops / rel, format="PNG"
            )
            digest = hashlib.sha256((crops / rel).read_bytes()).hexdigest()
        else:
            raise ValueError(f"{cid} has no box and is not a page-89 A3 cell")
        rows.append({"cell_id": cid, "crop": rel, "crop_sha256": digest})
    return sorted(rows, key=lambda r: r["crop"])


def main(argv: list[str]) -> int:
    """CLI: [index eval_dir crops_dir records_dir out_jsonl]; writes p89 crops and data/eval/read_list.jsonl."""
    defaults = [
        "data/cells/index.jsonl",
        "data/eval",
        "data/cells/crops",
        "extraction/records",
        "data/eval/read_list.jsonl",
    ]
    index_p, eval_dir, crops, records, out = [Path(a) for a in (argv or defaults)]
    index = {}
    for line in index_p.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        index[row["cell_id"]] = row
    header = (ROOT / "data" / "ine2002" / "cuadro_A3_departamentos.csv").read_text(encoding="utf-8").splitlines()[0]
    rows = build(index, wanted_cells(eval_dir), header.split(",")[1:], crops, records)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    p89 = sum(r["crop"].startswith("p89/") for r in rows)
    print(json.dumps({"cells": len(rows), "page_89": p89}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
