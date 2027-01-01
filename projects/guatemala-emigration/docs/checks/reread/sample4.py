"""Draw round four of the re-read (RULE-4.md): the published cells of 2002 that the study does not use.

Run from the project folder:
  python docs/checks/reread/sample4.py draw                       sample4.csv.gz and left_out4.csv
  python docs/checks/reread/sample4.py cut PDF OUT_DIR WAVE       OUT_DIR/batch_NNN/sheet_K.png of one wave
  python docs/checks/reread/sample4.py wide PDF OUT_DIR LIST      the slots of LIST (batch,slot) again, larger and wider
  python docs/checks/reread/sample4.py closed PDF                 how many slots could show a set-aside row: must be 0
  python docs/checks/reread/sample4.py trial PDF OUT_DIR          108 cells read in earlier rounds, to test the placing
The place of each number comes from place.py. No published value is read into a sheet, a file or the screen.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import random

import numpy as np
import pandas as pd
import place
import sample2 as two
import sample3 as three
from PIL import Image, ImageDraw, ImageFont

HERE = Path("docs/checks/reread")
SEED = 20270101
SIZE, FIRST_BATCH, WAVE = 100, 301, 100  # new cells in a batch, number of the first batch, batches in a wave
HALF, SIDE = 0.0056, 0.010  # half the height of a crop, and the margin beside a number, as shares of the page
RED = (220, 0, 0)


def to_read() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the cells of round four, and those left out with the reason."""
    cells = place.all_cells()
    cells = cells[~cells["departamento"].isin(two.one.SET_ASIDE)]
    used = set(two.one.population(two.one.index())["cell_id"])
    rest = cells[~cells["cell_id"].isin(used)]
    beside = [tuple(c.split("|")[:3]) in three.UNPAINTED for c in rest["cell_id"]]
    reason = rest["box_missing_reason"].where(rest["box"].isna(), "")
    reason = reason.mask(pd.Series(beside, index=rest.index) & rest["box"].notna(), "set-aside row beside it")
    reason = reason.mask(~rest["published"], "no published value")
    out = rest.assign(reason=reason)
    return out[out["reason"] == ""], out.loc[out["reason"] != "", ["cell_id", "reason"]]


def draw() -> pd.DataFrame:
    """Return the slots of all batches in their random order."""
    new = sorted(to_read()[0]["cell_id"])
    before = [pd.read_csv(HERE / "sample.csv").query("stratum != 'planted'")["cell_id"]]
    before += [pd.read_csv(HERE / f"sample{n}.csv").query("role == 'new'")["cell_id"] for n in (2, 3)]
    asked = pd.read_csv(HERE / "verdicts3.csv")["cell_id"]
    boxed = set(place.all_cells().dropna(subset="box")["cell_id"])
    known = sorted((set(pd.concat(before)) & boxed) - set(asked))
    known = [c for c in known if tuple(c.split("|")[:3]) not in three.UNPAINTED]
    rng = random.Random(SEED)  # noqa: S311 - a seeded draw, not a secret
    rng.shuffle(new)
    parts = [new[i : i + SIZE] for i in range(0, len(new), SIZE)]
    plants = rng.sample(known, two.PLANTS * len(parts))
    rows = []
    for b, part in enumerate(parts):
        partner = b ^ 1 if b ^ 1 < len(parts) else b - 1
        slots = [(c, "new") for c in part]
        slots += [(c, "planted") for c in plants[b * two.PLANTS : (b + 1) * two.PLANTS]]
        slots += [(c, "repeat") for c in rng.sample(parts[partner], two.SLOTS - len(slots))]
        rng.shuffle(slots)
        rows += [(b // WAVE + 1, b + FIRST_BATCH, s, c, role) for s, (c, role) in enumerate(slots, 1)]
    return pd.DataFrame(rows, columns=["wave", "batch", "slot", "cell_id", "role"])


def slot_image(page: Image.Image, number: place.Box, name: place.Box, label: str, wide: bool) -> Image.Image:
    """Return one slot: its label, the printed name of the row, and the number between red brackets."""
    w, h = page.size
    zoom = 2 if wide else 1
    side, half = (0.03, HALF + 0.002) if wide else (SIDE, HALF)
    height = two.SLOT_H * zoom
    out = Image.new("RGB", (two.SLOT_W * zoom, height), "white")
    pen = ImageDraw.Draw(out)
    pen.rectangle((0, 0, out.width - 1, height - 1), outline=(150, 150, 150))
    pen.text((6, height // 2 - 12), label, fill=(0, 0, 160), font=ImageFont.load_default(22))

    def piece(box: place.Box, margin: float, width: int) -> tuple[Image.Image, float]:
        """Return a crop scaled to its place, and its scale."""
        x0, x1 = int((box[0] - margin) * w), int((box[2] + margin) * w)
        crop = page.crop((x0, int((box[1] - half) * h), x1, int((box[1] + half) * h)))
        k = min(width / crop.width, (height - 6) / crop.height)
        return crop.resize((int(crop.width * k), int(crop.height * k)), Image.Resampling.LANCZOS), k

    words, _ = piece(name, 0.003, two.NAME_W * zoom)
    out.paste(words, (two.NAME_X * zoom, (height - words.height) // 2))
    cell, k = piece(number, side, two.CELL_W * zoom)
    start, top = two.CELL_X * zoom, (height - cell.height) // 2
    out.paste(cell, (start, top))
    margin = (side - 0.6 * SIDE) * w * k
    for x, step in ((start + margin, 6), (start + cell.width - margin, -6)):
        for y, turn in ((top, 8), (top + cell.height - 1, -8)):
            pen.line((x, y, x, y + turn), fill=RED, width=2)
            pen.line((x, y, x + step, y), fill=RED, width=2)
    return out


def shown(number: place.Box, name: place.Box) -> list[place.Box]:
    """Return the two parts of the page that the widest crop of a slot can show: left, top, right, bottom."""
    half = HALF + 0.002
    return [[b[0] - m, b[1] - half, b[2] + m, b[1] + half] for b, m in ((number, 0.03), (name, 0.003))]


def paint(page: Image.Image, number: int, aside: pd.DataFrame) -> None:
    """Paint the set-aside rows white: the boxes of round three, and each row from the page's edge to its first box."""
    pen, (w, h) = ImageDraw.Draw(page), page.size
    blocks = place.blocks_of(place.ink_of(page), aside) if len(aside) else {}
    for boxes in (two.hidden_boxes(), three.totals_above()):
        for b in boxes.get(number, []):
            pen.rectangle(((b[0] - 0.02) * w, (b[1] - 0.002) * h, (b[2] + 0.02) * w, (b[3] + 0.002) * h), fill=255)
    for block in blocks.values():
        for fila in range(-1, block.rows):  # -1: the department's total stands one row higher
            ends = [(x, block.down(fila, x) + block.moved.get(0, 0.0) * (fila < 0)) for x in (0.0, block.left + 0.02)]
            line = [(x * w, (y + half) * h) for half in (-0.0052, 0.0052) for x, y in ends[:: 1 if half < 0 else -1]]
            pen.polygon(line, fill=255)


def cut(slots: pd.DataFrame, pdf_path: str, folder: Path, wide: bool = False) -> int:
    """Write the sheets of the batches, or the wide sheets of the slots listed; return how many."""
    import pypdfium2 as pdfium  # Mac only: the tests on GitHub load this file without it

    cells = place.all_cells()
    cells = cells[cells["box"].notna()]
    hidden = cells["departamento"].isin(two.one.SET_ASIDE)
    aside, cells = cells[hidden], cells[~hidden]
    if not set(slots["cell_id"]) <= set(cells["cell_id"]):
        raise ValueError("a slot has no box, or belongs to a set-aside department")
    pdf, zoom, down = pdfium.PdfDocument(pdf_path), 2 if wide else 1, 9 if wide else two.ROWS
    size, per = (two.SLOT_W * zoom, two.SLOT_H * zoom), down * (1 if wide else two.COLS)
    at = slots.reset_index(drop=True).assign(place=lambda d: d.index if wide else d["slot"] - 1)
    todo = at.merge(cells, on="cell_id", validate="many_to_one")
    sheets: dict[Path, Image.Image] = {}
    for number, part in todo.groupby("page"):
        page = pdf[int(str(number)) - 1].render(scale=8, grayscale=True).to_pil()
        paint(page, int(str(number)), aside[aside["page"] == number])
        ink = place.ink_of(page)
        blocks = place.blocks_of(ink, cells[cells["page"] == number])
        for c in part.to_dict("records"):
            block = blocks[c["cuadro"], c["departamento"]]
            box, name, _ = place.cell_place(ink, block, c["fila"], c["variable"])
            n, i = divmod(c["place"], per)
            file = folder / ("" if wide else f"batch_{c['batch']}") / f"sheet_{n + 1}.png"
            if file not in sheets:
                sheets[file] = Image.new("RGB", (size[0] * (per // down), size[1] * down), "white")
            label = f"{c['batch']}-{c['slot']}" if wide else str(c["slot"])
            image = slot_image(page, box, name, label, wide)
            sheets[file].paste(image, (i // down * size[0], i % down * size[1]))
    for file, sheet in sheets.items():
        file.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(file)
    return len(sheets)


def closed(slots: pd.DataFrame, pdf_path: str) -> dict[str, int]:
    """Count the slots whose widest crop reaches a printed line of a set-aside department, or its total line.

    The lines are found on the page before anything is painted, by place.py, and only counts leave this function.
    """
    import pypdfium2 as pdfium  # Mac only: the tests on GitHub load this file without it

    cells = place.all_cells()
    cells = cells[cells["box"].notna()]
    aside = cells["departamento"].isin(two.one.SET_ASIDE)
    pdf = pdfium.PdfDocument(pdf_path)
    todo = slots.drop_duplicates("cell_id").merge(cells[~aside], on="cell_id", validate="one_to_one")
    out = {
        "slots": len(todo),
        "pages": 0,
        "lines": 0,
        "reach a line": 0,
        "ink left on a line": 0,
        "print painted over": 0,
    }
    for number, part in todo.groupby("page"):
        out["pages"] += 1
        here = cells[(cells["page"] == number) & aside]
        if here.empty:
            continue
        page = pdf[int(str(number)) - 1].render(scale=8, grayscale=True).to_pil()
        ink = place.ink_of(page)
        lines = []
        for key, block in place.blocks_of(ink, here).items():
            rows = here[(here["cuadro"] == key[0]) & (here["departamento"] == key[1])]
            for fila, column in zip(rows["fila"], rows["variable"], strict=True):
                box, name, _ = place.cell_place(ink, block, fila, column)
                lines += [[b[0], b[1] - 0.0028, b[2], b[1] + 0.0028] for b in (box, name)]
                if fila == 0:  # the department's total stands one row higher
                    lines += [[b[0], b[1] - place.ROW - 0.0028, b[2], b[1] - place.ROW + 0.0028] for b in (box, name)]
        w, h = page.size
        paint(page, int(str(number)), here)
        after = place.ink_of(page)
        out["lines"] += len(lines)
        out["ink left on a line"] += sum(
            int(after[int(b[1] * h) : int(b[3] * h), int(b[0] * w) : int(b[2] * w)].sum() > 0) for b in lines
        )
        own = cells[(cells["page"] == number) & ~aside]
        blocks = place.blocks_of(after, own)
        edge = np.array(lines)
        for c in part.to_dict("records"):
            places = place.cell_place(after, blocks[c["cuadro"], c["departamento"]], c["fila"], c["variable"])[:2]
            out["reach a line"] += any(
                bool(((edge[:, 0] < b[2]) & (edge[:, 2] > b[0]) & (edge[:, 1] < b[3]) & (edge[:, 3] > b[1])).any())
                for b in shown(*places)
            )
            for b in places:  # the painting must not touch the print a reader has to see
                spot = np.s_[int((b[1] - 0.003) * h) : int((b[1] + 0.003) * h), int(b[0] * w) : int(b[2] * w)]
                out["print painted over"] += int(ink[spot].sum() != after[spot].sum())
    return out


def trial() -> pd.DataFrame:
    """Return 108 cells read before: 54 in the tables and blocks whose boxes failed in round three, 54 at random."""
    known = pd.read_csv(HERE / "sample3.csv").query("role == 'new'")["cell_id"]
    boxes = place.all_cells().set_index("cell_id")["box"]
    known = known[[boxes[c] is not None for c in known]]
    tall = known[[boxes[c][3] - boxes[c][1] > place.NORMAL for c in known]]
    moved = known[known.str.match(r"(B3|D3)\|(Jutiapa|Totonicapán|Sololá|Huehuetenango)\|")]
    asked = pd.read_csv(HERE / "verdicts3.csv")["cell_id"]
    hard = pd.concat([asked, tall.sample(20, random_state=SEED), moved.sample(40, random_state=SEED)]).drop_duplicates()
    other = known[~known.isin(hard)].sample(54, random_state=SEED)
    mixed = pd.concat([hard.head(54), other]).sample(frac=1, random_state=SEED).reset_index(drop=True)
    return pd.DataFrame({"batch": 300, "slot": range(1, len(mixed) + 1), "cell_id": mixed})


def main(argv: list[str]) -> int:
    """CLI: draw; cut PDF OUT_DIR WAVE; wide PDF OUT_DIR LIST; closed PDF; trial PDF OUT_DIR."""
    if argv[0] == "draw":
        slots, (_, out) = draw(), to_read()
        slots.to_csv(
            HERE / "sample4.csv.gz", index=False, lineterminator="\n", compression={"method": "gzip", "mtime": 0}
        )
        out.to_csv(HERE / "left_out4.csv", index=False, lineterminator="\n")
        print(slots.groupby(["wave", "role"]).size().unstack(), out["reason"].value_counts().to_dict())
        return 0
    if argv[0] == "trial":
        slots = trial()
        slots.to_csv(Path(argv[2]) / "trial.csv", index=False)
    else:
        slots = pd.read_csv(HERE / "sample4.csv.gz")
        if argv[0] == "wide":
            slots = pd.read_csv(argv[3])[["batch", "slot"]].merge(slots, on=["batch", "slot"], validate="one_to_one")
        elif argv[0] == "cut":
            slots = slots[slots["wave"] == int(argv[3])]
    if argv[0] == "closed":
        print(closed(slots, argv[1]))
        return 0
    print(cut(slots, argv[1], Path(argv[2]), argv[0] == "wide"), "sheets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
