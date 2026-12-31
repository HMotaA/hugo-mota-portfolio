"""Draw the second round of RULE-2.md and cut its blind batches from the scan.

Run from the project folder:
  python docs/checks/reread/sample2.py draw              docs/checks/reread/sample2.csv: batch, slot, cell and role
  python docs/checks/reread/sample2.py cut PDF OUT_DIR   OUT_DIR/batch_NN/sheet_K.png
  python docs/checks/reread/sample2.py wide PDF OUT_DIR LIST   the slots of LIST (batch,slot) again, larger and wider
  python docs/checks/reread/sample2.py trial PDF OUT_DIR one batch of cells already read in round one, for legibility
No published value is read into a sheet, a file or the screen. Every row of a set-aside department is painted white on
the page image before anything is cut from it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import importlib.util
import json
import random
from typing import Any

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont

HERE = Path("docs/checks/reread")
_spec = importlib.util.spec_from_file_location("reread_round_one", Path(__file__).with_name("sample.py"))
if _spec is None or _spec.loader is None:
    raise ImportError("sample.py of round one is missing")
one = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(one)

SEED = 20261230
CELLS, BATCHES = 4000, 40
PLANTS, REPEATS = 3, 5  # per batch, on top of its 100 new cells
SLOTS = CELLS // BATCHES + PLANTS + REPEATS
SLOT_W, SLOT_H, COLS, ROWS = 520, 72, 3, 18
NAME_X, NAME_W, CELL_X, CELL_W = 52, 280, 342, 172
SIDE, TOP, BOTTOM = 0.010, 0.0025, 0.0018  # margins around a cell, as shares of the page
REACH, GAP = 0.025, 0.007  # how far from the box a number is looked for, and the widest gap inside one number
WORD_GAP = 0.12  # share of the name strip: a wider gap ends the name


def draw(cells: pd.DataFrame, first: pd.DataFrame) -> pd.DataFrame:
    """Return the slots of all batches: new cells in random order, cells of round one as plants, and repeats."""
    pop = one.population(cells).set_index("cell_id")
    read = sorted(first.loc[first["stratum"] != "planted", "cell_id"])
    left = pop.drop(index=read)
    rng = random.Random(SEED)  # noqa: S311 - a seeded draw, not a secret
    column = sorted(left.index[left["stratum"] == "column"])
    new = column + rng.sample(sorted(left.index[left["stratum"] == "twice"]), CELLS - len(column))
    rng.shuffle(new)
    size = CELLS // BATCHES
    parts = [new[i * size : (i + 1) * size] for i in range(BATCHES)]
    again = [rng.sample(part, REPEATS) for part in parts]
    plants = rng.sample(read, PLANTS * BATCHES)
    rows = []
    for b, part in enumerate(parts):
        slots = [(c, "new") for c in part]
        slots += [(c, "planted") for c in plants[b * PLANTS : (b + 1) * PLANTS]]
        slots += [(c, "repeat") for c in again[b ^ 1]]  # batches 1 and 2 share cells, 3 and 4, and so on
        rng.shuffle(slots)
        rows += [(b + 1, s, c, role) for s, (c, role) in enumerate(slots, 1)]
    out = pd.DataFrame(rows, columns=["batch", "slot", "cell_id", "role"])
    out.insert(3, "stratum", out["cell_id"].map(pop["stratum"]))
    return out


def hidden_boxes() -> dict[int, list[list[float]]]:
    """Return, per page, the boxes of the set-aside departments' cells and of their row names."""
    rows: dict[str, tuple[int, list[list[float]]]] = {}
    for line in Path("data/cells/index.jsonl").read_text(encoding="utf-8").splitlines():
        c = json.loads(line)
        if c["departamento"] in one.SET_ASIDE and c["box"] is not None:
            rows.setdefault(c["cell_id"].rsplit("|", 1)[0], (c["page"], []))[1].append(c["box"])
    out: dict[int, list[list[float]]] = {}
    for row, (page, boxes) in rows.items():
        name = one.name_box(row + "|", {row: boxes})
        out.setdefault(page, []).extend([*boxes, name])
    return out


def trim(piece: Image.Image) -> Image.Image:
    """Return a name strip without its white margins and without what follows the name (the start of a number)."""
    inked = np.flatnonzero((np.asarray(piece) < 110).sum(axis=0) >= 2)
    if not len(inked):
        return piece
    breaks = np.flatnonzero(np.diff(inked) > WORD_GAP * piece.width)
    words = [part for part in np.split(inked, breaks + 1) if len(part) > 0.05 * piece.width]
    kept = words[0] if words else inked
    return piece.crop((max(int(kept[0]) - 8, 0), 0, min(int(kept[-1]) + 8, piece.width), piece.height))


def shrink(piece: Image.Image, width: int, height: int) -> Image.Image:
    """Return the piece scaled to fit its place on the sheet."""
    k = min(width / piece.width, (height - 6) / piece.height)
    return piece.resize((int(piece.width * k), int(piece.height * k)), Image.Resampling.LANCZOS)


def snap(page: Image.Image, box: list[float]) -> tuple[float, float]:
    """Return the left and right edge of the printed number that lies most under the box, found by its ink alone.

    Some boxes of the index sit a digit too far to one side. Columns of ink closer than GAP belong to one number.
    """
    w, h = page.size
    x0, x1 = max(int((box[0] - REACH) * w), 0), min(int((box[2] + REACH) * w), w)
    middle, half = (box[1] + box[3]) / 2, (box[3] - box[1]) / 4
    band = page.crop((x0, int((middle - half) * h), x1, int((middle + half) * h)))
    dark = (np.asarray(band) < 130).sum(axis=0) >= 3
    runs: list[list[int]] = []
    for x in np.flatnonzero(dark):
        if runs and x - runs[-1][1] <= GAP * w:
            runs[-1][1] = int(x)
        else:
            runs.append([int(x), int(x)])
    left, right = box[0] * w - x0, box[2] * w - x0
    under = [min(r[1], right) - max(r[0], left) for r in runs]
    if not runs or max(under) <= 0:
        return box[0], box[2]
    best = runs[under.index(max(under))]
    return (x0 + best[0]) / w, (x0 + best[1]) / w


def slot_image(page: Image.Image, box: list[float], name: list[float], label: str, wide: bool = False) -> Image.Image:
    """Return one slot: its label, the printed name of the row, and the cell between two red brackets."""
    w, h = page.size
    zoom, side, more = (2, 0.03, 0.001) if wide else (1, SIDE, 0.0)
    height = SLOT_H * zoom
    out = Image.new("RGB", (SLOT_W * zoom, height), "white")
    pen, red = ImageDraw.Draw(out), (220, 0, 0)
    pen.rectangle((0, 0, out.width - 1, height - 1), outline=(150, 150, 150))
    pen.text((6, height // 2 - 12), label, fill=(0, 0, 160), font=ImageFont.load_default(22))
    x0, y0, x1, y1 = name[0] * w, (name[1] - TOP) * h, name[2] * w, (name[3] + BOTTOM) * h
    words = shrink(trim(page.crop((int(x0), int(y0), int(x1), int(y1)))), NAME_W * zoom, height)
    out.paste(words, (NAME_X * zoom, (height - words.height) // 2))
    left, right = snap(page, box)
    x0, y0, x1, y1 = (left - side) * w, (box[1] - TOP - more) * h, (right + side) * w, (box[3] + BOTTOM + more) * h
    piece = page.crop((int(x0), int(y0), int(x1), int(y1)))
    cell = shrink(piece, CELL_W * zoom, height)
    k = cell.width / piece.width
    start, top = CELL_X * zoom, (height - cell.height) // 2
    out.paste(cell, (start, top))
    margin = (side - 0.6 * SIDE) * w * k
    for x, step in ((start + margin, 6), (start + cell.width - margin, -6)):
        for y, turn in ((top, 8), (top + cell.height - 1, -8)):
            pen.line((x, y, x, y + turn), fill=red, width=2)
            pen.line((x, y, x + step, y), fill=red, width=2)
    return out


def cut(
    slots: pd.DataFrame,
    cells: pd.DataFrame,
    pdf_path: str,
    folder: Path,
    wide: bool = False,
    also: dict[int, list[list[float]]] | None = None,
) -> int:
    """Write the sheets of every batch, or the wide sheets of the slots listed; return how many.

    The boxes in also (page: boxes) are painted white beside the set-aside rows.
    """
    import pypdfium2 as pdfium  # Mac only: the tests on GitHub load this file without it

    if slots["cell_id"].str.split("|").str[1].isin(one.SET_ASIDE).any():
        raise ValueError("a set-aside department is in the sample")
    pdf, hidden = pdfium.PdfDocument(pdf_path), hidden_boxes()
    rows: dict[str, list[list[float]]] = {}
    for cell, box in zip(cells["cell_id"], cells["box"], strict=True):
        if box is not None:
            rows.setdefault(cell.rsplit("|", 1)[0], []).append(box)
    where = cells.set_index("cell_id")[["page", "box"]]
    slots = slots.reset_index(drop=True).assign(place=lambda d: d.index if wide else d["slot"] - 1)
    todo: list[dict[str, Any]] = slots.join(where, on="cell_id").sort_values(["page", "place"]).to_dict("records")
    zoom, down = (2, 9) if wide else (1, ROWS)
    size, per = (SLOT_W * zoom, SLOT_H * zoom), down * (1 if wide else COLS)
    sheets: dict[Path, Image.Image] = {}
    held, page = 0, Image.new("L", (1, 1))
    for c in todo:
        if c["page"] != held:
            held = c["page"]
            page = pdf[held - 1].render(scale=8, grayscale=True).to_pil()
            pen, (w, h) = ImageDraw.Draw(page), page.size
            for b in [*hidden.get(held, []), *(also or {}).get(held, [])]:
                pen.rectangle(((b[0] - 0.02) * w, (b[1] - 0.002) * h, (b[2] + 0.02) * w, (b[3] + 0.002) * h), fill=255)
        name = one.name_box(c["cell_id"], rows)
        if name is None:
            raise ValueError(f"no row name for slot {c['slot']} of batch {c['batch']}")
        n, at = divmod(c["place"], per)
        file = folder / ("" if wide else f"batch_{c['batch']:02d}") / f"sheet_{n + 1}.png"
        if file not in sheets:
            sheets[file] = Image.new("RGB", (size[0] * (per // down), size[1] * down), "white")
        label = f"{c['batch']}-{c['slot']}" if wide else str(c["slot"])
        sheets[file].paste(slot_image(page, c["box"], name, label, wide), (at // down * size[0], at % down * size[1]))
    for file, sheet in sheets.items():
        file.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(file)
    return len(sheets)


def main(argv: list[str]) -> int:
    """CLI: draw; cut PDF OUT_DIR; wide PDF OUT_DIR LIST; trial PDF OUT_DIR."""
    cells, first = one.index(), pd.read_csv(HERE / "sample.csv")
    if argv[0] == "draw":
        slots = draw(cells, first)
        slots.to_csv(HERE / "sample2.csv", index=False, lineterminator="\n")
        print(slots.groupby(["role", "stratum"]).size().to_dict())
        return 0
    if argv[0] == "trial":
        read = first[first["stratum"] != "planted"].sample(SLOTS, random_state=SEED + 1)
        slots = read[["cell_id", "slot"]].rename(columns={"slot": "slot_round_one"}).reset_index(drop=True)
        slots.insert(0, "slot", range(1, SLOTS + 1))
        slots.insert(0, "batch", 0)
        slots.to_csv(Path(argv[2]) / "trial.csv", index=False)
    else:
        slots = pd.read_csv(HERE / "sample2.csv")
    wide = argv[0] == "wide"
    if wide:
        slots = pd.read_csv(argv[3])[["batch", "slot"]].merge(slots, on=["batch", "slot"], validate="one_to_one")
    print(cut(slots, cells, argv[1], Path(argv[2]), wide), "sheets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
