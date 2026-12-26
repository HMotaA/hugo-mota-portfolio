"""Blind reading sheets for the 15 rows of 2002 that miss their printed total (docs/rule-row-totals.md).

Usage: python scripts/row_sheets.py PDF OUT_DIR. Writes sheets/A01.png..., sheets/B01.png... (one shuffled set per
reader) and key_A.json, key_B.json (cell ids in reading order). None of our values is read into a sheet or printed.
"""

import json
import random
import sys
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont

INDEX = Path("data/cells/index.jsonl")
SEED = 20261225
TARGETS = {
    ("A2", "Baja Verapaz"): [2, 7],
    ("A5", "Quetzaltenango"): [10, 17],
    ("A5", "Retalhuleu"): [2, 4],
    ("A8", "San Marcos"): [20, 25, 26],
    ("D1", "Huehuetenango"): [0, 1, 3, 6],
    ("D5", "Chiquimula"): [8, 9],
}
CELL_W, CELL_H, COLS, ROWS = 560, 150, 3, 10
PER_SHEET = COLS * ROWS
N_ARGS = 2


def pick_cells() -> list[dict[str, Any]]:
    """Return id, page and box of every cell of the target rows and of as many random control rows per block."""
    index = [json.loads(line) for line in INDEX.read_text(encoding="utf-8").splitlines()]
    rng = random.Random(SEED)  # noqa: S311 - a seeded draw, not a secret
    picked = set()
    for block, wanted in TARGETS.items():
        block_rows = {r["fila"] for r in index if (r["cuadro"], r["departamento"]) == block and r["box"]}
        pool = sorted(block_rows - set(wanted))
        picked |= {(*block, f) for f in wanted + rng.sample(pool, len(wanted))}
    return [
        {k: r[k] for k in ("cell_id", "page", "box")}
        for r in index
        if (r["cuadro"], r["departamento"], r["fila"]) in picked
    ]


def crop(page: Image.Image, box: list[float]) -> Image.Image:
    """Return one cell's crop with a small margin, scaled to fit its slot."""
    w, h = page.size
    left, top, right, bottom = box
    edges = ((left - 0.002) * w, (top - 0.0012) * h, (right + 0.005) * w, (bottom + 0.0012) * h)
    cut = page.crop((int(edges[0]), int(edges[1]), int(edges[2]), int(edges[3])))
    k = min((CELL_W - 110) / cut.width, (CELL_H - 16) / cut.height)
    return cut.resize((int(cut.width * k), int(cut.height * k)), Image.Resampling.LANCZOS)


def write_sheets(reader: str, cells: list[dict[str, Any]], pages: dict[int, Image.Image], out: Path) -> None:
    """Write one reader's shuffled sheets and the key that maps reading order to cell ids."""
    order = cells[:]
    random.Random(f"{SEED}{reader}").shuffle(order)  # noqa: S311 - a seeded draw, not a secret
    font = ImageFont.load_default(26)
    for start in range(0, len(order), PER_SHEET):
        sheet = Image.new("L", (CELL_W * COLS, CELL_H * ROWS), 255)
        draw = ImageDraw.Draw(sheet)
        for i, cell in enumerate(order[start : start + PER_SHEET]):
            x, y = (i % COLS) * CELL_W, (i // COLS) * CELL_H
            draw.rectangle((x, y, x + CELL_W - 1, y + CELL_H - 1), outline=120)
            draw.text((x + 8, y + 55), str(start + i + 1), fill=0, font=font)
            sheet.paste(crop(pages[cell["page"]], cell["box"]), (x + 90, y + 8))
        sheet.save(out / "sheets" / f"{reader}{start // PER_SHEET + 1:02d}.png")
    (out / f"key_{reader}.json").write_text(json.dumps([c["cell_id"] for c in order]), encoding="utf-8")


def main(argv: list[str]) -> int:
    """CLI: PDF OUT_DIR."""
    if len(argv) != N_ARGS or not Path(argv[0]).is_file():
        print("usage: python scripts/row_sheets.py PDF OUT_DIR (PDF must exist)", file=sys.stderr)
        return 2
    pdf, out = pdfium.PdfDocument(argv[0]), Path(argv[1])
    (out / "sheets").mkdir(parents=True, exist_ok=True)
    cells = pick_cells()
    pages = {p: pdf[p - 1].render(scale=8, grayscale=True).to_pil() for p in sorted({c["page"] for c in cells})}
    for reader in "AB":
        write_sheets(reader, cells, pages, out)
    print(json.dumps({"cells": len(cells)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
