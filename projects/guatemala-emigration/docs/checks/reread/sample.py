"""Draw the sample of RULE.md and cut its blind sheets from the scan.

Run from the project folder: python docs/checks/reread/sample.py PDF OUT_DIR
Writes docs/checks/reread/sample.csv (slot, cell, stratum, page and box) and OUT_DIR/sheet_NN.png. No published value is
read into a sheet, a file or the screen.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import random
from typing import Any

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

HERE = Path("docs/checks/reread")
SEED = 20261228
SIZES = {"twice": 500, "column": 400}
COLUMN_ONLY = {"b3__total_hogares", "b3__no_disponen", "d1__poblacion_particulares"}
SET_ASIDE = set(json.loads(Path("config/test_departments.json").read_text(encoding="utf-8"))["test_departments"])
C2_WRONG = [
    "C2|Chimaltenango|7|actividad_economica_rural",
    "C2|Chimaltenango|12|actividad_economica_rural",
    "C2|Santa Rosa|5|actividad_economica_rural",
    "C2|Santa Rosa|6|actividad_economica_rural",
    "C2|Jutiapa|12|actividad_economica_urbana",
    "C2|Jutiapa|15|actividad_economica_urbana",
]
SLOT_W, SLOT_H, COLS, ROWS = 780, 92, 2, 14
NAME_W, CELL_W = 380, 320
PAD_LEFT, PAD_RIGHT, PAD_Y = 0.014, 0.012, 0.0032
KEY = ["cuadro", "departamento", "fila"]
Rows = dict[str, list[list[float]]]  # table, department and row -> the boxes of that row
# Cells without a box in the index, measured on a 2448 x 3167 render: middle of the first and last row, number of rows,
# and per column its left and right edge and how far the row has dropped there.
PAGE_W, PAGE_H, HALF_ROW = 2448, 3167, 14
MEASURED: dict[tuple[str, str], tuple[int, int, int, dict[str, tuple[int, int, int]]]] = {
    ("B3", "Guatemala"): (
        795,
        1328,
        17,
        {
            "total_hogares": (650, 735, 0),
            "exclusivo_inodoro_drenaje": (1036, 1122, 0),
            "compartido_inodoro_drenaje": (1604, 1672, 0),
            "no_disponen": (2040, 2108, 0),
        },
    ),
    ("C2", "Sacatepéquez"): (
        1736,
        2242,
        16,
        {
            "total_hogares": (692, 756, 2),
            "servicio_municipal": (862, 930, 5),
            "servicio_privado": (1046, 1112, 7),
        },
    ),
}


def input_columns() -> set[str]:
    """Return the 2002 columns that config/themes.json names."""
    themes = json.loads(Path("config/themes.json").read_text(encoding="utf-8"))["themes"]
    return {c for t in themes.values() for s in t["shares"].values() for c in [*s["num"], s["den"]]}


def measured_box(cell: str) -> list[float] | None:
    """Return the box of a cell that the index has none for, or None when it was not measured."""
    table, dept, fila, variable = cell.split("|")
    first, last, rows, columns = MEASURED.get((table, dept), (0, 0, 2, {}))
    if variable not in columns:
        return None
    left, right, drop = columns[variable]
    middle = first + int(fila) * (last - first) / (rows - 1) + drop
    return [left / PAGE_W, (middle - HALF_ROW) / PAGE_H, right / PAGE_W, (middle + HALF_ROW) / PAGE_H]


def index() -> pd.DataFrame:
    """Return the cell index without the published values; cells with no box get the one measured above."""
    lines = Path("data/cells/index.jsonl").read_text(encoding="utf-8").splitlines()
    cells = pd.DataFrame([json.loads(line) for line in lines]).drop(columns="value")
    cells = cells[~cells["departamento"].isin(SET_ASIDE)].copy()
    cells["box"] = [
        b if b is not None else measured_box(c) for b, c in zip(cells["box"], cells["cell_id"], strict=True)
    ]
    return cells


def population(cells: pd.DataFrame) -> pd.DataFrame:
    """Return the study's input cells with their stratum."""
    col = cells["cuadro"].str.lower() + "__" + cells["variable"]
    out = cells[col.isin(input_columns())].copy()
    out["stratum"] = col[out.index].isin(COLUMN_ONLY).map({True: "column", False: "twice"})
    out.loc[out["estado"].str.contains("derivado|lectura que cuadra"), "stratum"] = "filled"
    return out


def planted(cells: pd.DataFrame) -> pd.DataFrame:
    """Return the cells whose published value was, or is, known to be wrong."""
    fixed = pd.read_csv("data/ine2002/correcciones_filas_2002.csv", usecols=[*KEY, "variable"])
    ids = fixed["cuadro"] + "|" + fixed["departamento"] + "|" + fixed["fila"].astype(str) + "|" + fixed["variable"]
    return cells[cells["cell_id"].isin([*ids, *C2_WRONG])].assign(stratum="planted")


def draw(cells: pd.DataFrame) -> pd.DataFrame:
    """Return the sample in its shuffled reading order; a cell drawn that is also planted keeps both rows."""
    pop = population(cells)
    rng = random.Random(SEED)  # noqa: S311 - a seeded draw, not a secret
    parts = [pop[pop["stratum"] == "filled"]]
    for name, size in SIZES.items():
        ids = rng.sample(sorted(pop.loc[pop["stratum"] == name, "cell_id"]), size)
        parts.append(pop[pop["cell_id"].isin(ids)])
    sample = pd.concat([*parts, planted(cells)]).sort_values(["cell_id", "stratum"]).reset_index(drop=True)
    order = list(range(len(sample)))
    rng.shuffle(order)
    sample = sample.iloc[order].reset_index(drop=True)
    sample.insert(0, "slot", range(1, len(sample) + 1))
    return sample[["slot", "cell_id", "stratum", "page", "box"]]


def name_box(cell: str, rows: Rows) -> list[float] | None:
    """Return the strip left of the row's first cell, at the height the row's tilt gives there."""
    boxes = sorted(rows.get(cell.rsplit("|", 1)[0], []))
    if not boxes:
        return None
    first, last = boxes[0], boxes[-1]
    run = last[0] - first[0]
    slope = (last[1] - first[1]) / run if run > 0 else 0.0
    shift = -slope * 0.08
    return [max(first[0] - 0.19, 0.0), first[1] + shift, first[0] - 0.002, first[3] + shift]


def cut(page: Image.Image, box: list[float], pad: tuple[float, float, float], size: tuple[int, int]) -> Image.Image:
    """Return the box with its margins, scaled to fit; ticks show the box when it has side margins."""
    w, h = page.size
    left, right, y = pad
    x0, y0, x1, y1 = (box[0] - left) * w, (box[1] - y) * h, (box[2] + right) * w, (box[3] + y) * h
    piece = page.crop((int(x0), int(y0), int(x1), int(y1)))
    k = min(size[0] / piece.width, size[1] / piece.height)
    piece = piece.resize((int(piece.width * k), int(piece.height * k)), Image.Resampling.LANCZOS)
    if left:
        pen = ImageDraw.Draw(piece)
        for x in (left * w * k, piece.width - right * w * k):
            pen.line((x, 0, x, 9), fill=0, width=3)
            pen.line((x, piece.height - 9, x, piece.height), fill=0, width=3)
    return piece


def sheet(
    chunk: list[dict[str, Any]], pages: dict[int, Image.Image], rows: dict[str, list[list[float]]]
) -> Image.Image:
    """Return one sheet: slot number, printed name of the row, and the cell."""
    out = Image.new("L", (SLOT_W * COLS, SLOT_H * ROWS), 255)
    pen, font = ImageDraw.Draw(out), ImageFont.load_default(22)
    for i, c in enumerate(chunk):
        x, y = (i % COLS) * SLOT_W, (i // COLS) * SLOT_H
        pen.rectangle((x, y, x + SLOT_W - 1, y + SLOT_H - 1), outline=150)
        pen.text((x + 5, y + 32), str(c["slot"]), fill=0, font=font)
        if c["box"] is None:
            pen.text((x + 80, y + 32), "no box", fill=0, font=font)
            continue
        name = name_box(c["cell_id"], rows)
        if name:
            out.paste(cut(pages[c["page"]], name, (0, 0, PAD_Y), (NAME_W, SLOT_H - 6)), (x + 60, y + 3))
        out.paste(cut(pages[c["page"]], c["box"], (PAD_LEFT, PAD_RIGHT, PAD_Y), (CELL_W, SLOT_H - 6)), (x + 450, y + 3))
    return out


def main(argv: list[str]) -> int:
    """CLI: PDF OUT_DIR."""
    import pypdfium2 as pdfium  # Mac only: the tests on GitHub load this file without it

    pdf, folder = pdfium.PdfDocument(argv[0]), Path(argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    cells = index()
    sample = draw(cells)
    rows: Rows = {}
    for cell, box in zip(cells["cell_id"], cells["box"], strict=True):
        if box is not None:
            rows.setdefault(cell.rsplit("|", 1)[0], []).append(box)
    sample.assign(box=sample["box"].map(json.dumps)).to_csv(HERE / "sample.csv", index=False, lineterminator="\n")
    pages = {p: pdf[p - 1].render(scale=8, grayscale=True).to_pil() for p in sorted(set(sample["page"]))}
    listed, per = sample.to_dict("records"), COLS * ROWS
    for n, start in enumerate(range(0, len(listed), per), 1):
        sheet(listed[start : start + per], pages, rows).save(folder / f"sheet_{n:02d}.png")
    print(population(cells)["stratum"].value_counts().to_dict(), sample["stratum"].value_counts().to_dict(), n)
    print("no box:", int(sample["box"].isna().sum()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
