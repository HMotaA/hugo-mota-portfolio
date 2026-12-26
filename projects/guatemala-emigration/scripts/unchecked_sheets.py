"""Blind sheets for the nine 2002 columns that no row total checks (docs/rule-unchecked-columns.md).

Usage: python -m scripts.unchecked_sheets PDF OUT_DIR first | PDF OUT_DIR second|third|fourth IDS_JSON
Writes OUT_DIR/<pass>/r<NN>/sheet_<NNN>.png, ten sheets to a reader's folder, and OUT_DIR/keys/<pass>.json (cell ids
in reading order). No value is read or printed.
"""

import json
import random
import sys
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont

from scripts.row_sheets import CELL_H, CELL_W, COLS, PER_SHEET, ROWS, crop

INDEX = Path("data/cells/index.jsonl")
SEED = 20261226
SHEETS_PER_READER = 10
WIDER = {"third", "fourth"}  # Amendment 1: crops widened where ink touches the edge
LEFT, RIGHT, EDGE, INK = 0.018, 0.006, 4, 140
COLUMNS = {
    "B4": {"cuarto_exclusivo_cocinar"},
    "C1": {
        "hogares_con_discapacidad",
        "ceguera",
        "sordera",
        "extremidades",
        "deficiencia_mental",
        "otra_discapacidad",
    },
    "C2": {"actividad_economica_urbana", "actividad_economica_rural"},
}


def cells() -> list[dict[str, Any]]:
    """Return id, page and box of every cell of the nine columns; the box is None where the scan has none."""
    index = [json.loads(line) for line in INDEX.read_text(encoding="utf-8").splitlines()]
    return [
        {k: r[k] for k in ("cell_id", "page", "box")} for r in index if r["variable"] in COLUMNS.get(r["cuadro"], set())
    ]


def widened(page: Image.Image, box: list[float]) -> list[float]:
    """Return the box, wider on each side where ink touches the edge of its crop (Amendment 1)."""
    cut = crop(page, box)
    left = cut.crop((0, 0, EDGE, cut.height)).getextrema()[0]
    right = cut.crop((cut.width - EDGE, 0, cut.width, cut.height)).getextrema()[0]
    return [box[0] - LEFT * (left < INK), box[1], box[2] + RIGHT * (right < INK), box[3]]


def write_pass(name: str, chosen: list[dict[str, Any]], pages: dict[int, Image.Image], out: Path) -> int:
    """Write one pass's shuffled sheets and its key; return the number of sheets."""
    order = sorted(chosen, key=lambda c: c["cell_id"])
    random.Random(f"{SEED}{name}").shuffle(order)  # noqa: S311 - a seeded draw, not a secret
    font = ImageFont.load_default(26)
    starts = range(0, len(order), PER_SHEET)
    for number, start in enumerate(starts):
        sheet = Image.new("L", (CELL_W * COLS, CELL_H * ROWS), 255)
        draw = ImageDraw.Draw(sheet)
        for i, cell in enumerate(order[start : start + PER_SHEET]):
            x, y = (i % COLS) * CELL_W, (i // COLS) * CELL_H
            draw.rectangle((x, y, x + CELL_W - 1, y + CELL_H - 1), outline=120)
            draw.text((x + 8, y + 55), str(start + i + 1), fill=0, font=font)
            page = pages[cell["page"]]
            box = widened(page, cell["box"]) if name in WIDER else cell["box"]
            sheet.paste(crop(page, box), (x + 100, y + 8))
        folder = out / name / f"r{number // SHEETS_PER_READER + 1:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        sheet.save(folder / f"sheet_{number + 1:03d}.png")
    (out / "keys").mkdir(parents=True, exist_ok=True)
    (out / "keys" / f"{name}.json").write_text(json.dumps([c["cell_id"] for c in order]), encoding="utf-8")
    return len(starts)


def main(argv: list[str]) -> int:
    """CLI: PDF OUT_DIR first, or PDF OUT_DIR second|third|fourth IDS_JSON."""
    pdf, out, name = pdfium.PdfDocument(argv[0]), Path(argv[1]), argv[2]
    every = cells()
    chosen = [c for c in every if c["box"]]
    if name != "first":
        ids = set(json.loads(Path(argv[3]).read_text(encoding="utf-8")))
        chosen = [c for c in chosen if c["cell_id"] in ids]
    pages = {p: pdf[p - 1].render(scale=8, grayscale=True).to_pil() for p in sorted({c["page"] for c in chosen})}
    sheets = write_pass(name, chosen, pages, out)
    print(
        json.dumps({"cells": len(chosen), "no_box": len(every) - sum(1 for c in every if c["box"]), "sheets": sheets})
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
