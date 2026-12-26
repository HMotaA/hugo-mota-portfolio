"""Blind sheets for the nine 2002 columns that no row total checks (docs/rule-unchecked-columns.md).

Usage: python -m scripts.unchecked_sheets PDF OUT_DIR first | PDF OUT_DIR second|third|fourth IDS_JSON
       python -m scripts.unchecked_sheets PDF OUT_DIR fifth|sixth
Writes OUT_DIR/<pass>/r<NN>/sheet_<NNN>.png, ten sheets to a reader's folder, and OUT_DIR/keys/<pass>.json (cell ids
in reading order). No value is read or printed.
"""

import argparse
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
WITH_IDS = {"second", "third", "fourth"}
PASSES = ("first", "second", "third", "fourth", "fifth", "sixth")
LEFT, RIGHT, EDGE, INK = 0.018, 0.006, 4, 140
LAST = {"fifth", "sixth"}  # Amendment 3: the cells without a box, and one whose crop was still cut
STILL_CUT = "C1|Alta Verapaz|0|hogares_con_discapacidad"
# Page 204 on a render of 1347 x 1742 pixels: left, right, middle of the first row, middle of the last row, rows.
GRID = {
    ("El Progreso", "actividad_economica_urbana"): (1022, 1076, 776, 905, 8),
    ("El Progreso", "actividad_economica_rural"): (1112, 1160, 776, 906, 8),
    ("Sacatepéquez", "actividad_economica_urbana"): (1022, 1076, 960, 1236, 16),
}
GRID_W, GRID_H, HALF_ROW = 1347, 1742, 8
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


def grid_box(cell: str) -> list[float]:
    """Return the box of a cell the index has none for, from the even grid of Amendment 3."""
    _, dept, fila, variable = cell.split("|")
    left, right, first, last, rows = GRID[dept, variable]
    middle = first + int(fila) * (last - first) / (rows - 1)
    return [left / GRID_W, (middle - HALF_ROW) / GRID_H, right / GRID_W, (middle + HALF_ROW) / GRID_H]


def last_cells(every: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the 33 cells of Amendment 3 with the box each one is cut with."""
    out = [c | {"page": 204, "box": grid_box(c["cell_id"])} for c in every if not c["box"]]
    cut = next(c for c in every if c["cell_id"] == STILL_CUT)
    left, *rest = cut["box"]
    return [*out, cut | {"box": [left - LEFT, *rest]}]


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


def parse(argv: list[str]) -> argparse.Namespace:
    """Return the checked arguments; a wrong or missing one ends the run with exit 2 and a message."""
    ap = argparse.ArgumentParser(prog="unchecked_sheets", description="Blind sheets of the nine unchecked columns.")
    ap.add_argument("pdf", type=Path, help="the scanned 2002 report")
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("name", metavar="PASS", choices=PASSES, help="one of " + ", ".join(PASSES))
    ap.add_argument("ids", metavar="IDS_JSON", nargs="?", type=Path, help="for second, third and fourth only")
    args = ap.parse_args(argv)
    if (args.name in WITH_IDS) != (args.ids is not None):
        ap.error(f"the {args.name} pass " + ("needs IDS_JSON" if args.name in WITH_IDS else "takes no IDS_JSON"))
    for path in (args.pdf, args.ids):
        if path is not None and not path.is_file():
            ap.error(f"no such file: {path}")
    return args


def read_ids(ids_file: Path, known: set[str]) -> set[str]:
    """Return the cells IDS_JSON lists; raise when it lists none, or one that is not in known."""
    ids = set(json.loads(ids_file.read_text(encoding="utf-8")))
    if not ids:
        raise ValueError(f"{ids_file}: holds no cell")
    if ids - known:
        raise ValueError(f"{ids_file}: not cells of a boxed column: {sorted(ids - known)[:3]}")
    return ids


def choose(name: str, every: list[dict[str, Any]], ids_file: Path | None) -> list[dict[str, Any]]:
    """Return the cells of one pass; raise when IDS_JSON names a cell that has no box in the nine columns."""
    boxed = [c for c in every if c["box"]]
    if name in LAST:
        return last_cells(every)
    if ids_file is None:
        return boxed
    ids = read_ids(ids_file, {c["cell_id"] for c in boxed})
    return [c for c in boxed if c["cell_id"] in ids]


def main(argv: list[str]) -> int:
    """CLI: PDF OUT_DIR first|fifth|sixth, or PDF OUT_DIR second|third|fourth IDS_JSON."""
    args = parse(argv)
    every = cells()
    chosen = choose(args.name, every, args.ids)
    pdf = pdfium.PdfDocument(args.pdf)
    pages = {p: pdf[p - 1].render(scale=8, grayscale=True).to_pil() for p in sorted({c["page"] for c in chosen})}
    sheets = write_pass(args.name, chosen, pages, args.out_dir)
    print(
        json.dumps({"cells": len(chosen), "no_box": len(every) - sum(1 for c in every if c["box"]), "sheets": sheets})
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
