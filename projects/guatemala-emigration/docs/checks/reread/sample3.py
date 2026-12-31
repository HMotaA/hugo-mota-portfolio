"""Draw round three of the re-read (RULE-3.md): every development cell that rounds one and two left unread.

Run from the project folder:
  python docs/checks/reread/sample3.py draw                   docs/checks/reread/sample3.csv and left_out3.csv
  python docs/checks/reread/sample3.py cut PDF OUT_DIR        OUT_DIR/batch_NNN/sheet_K.png, batches 101 to 204
  python docs/checks/reread/sample3.py wide PDF OUT_DIR LIST  the slots of LIST (batch,slot) again, larger and wider
  python docs/checks/reread/sample3.py settle PDF OUT_DIR LIST  the same, with the brackets put where the other rows of the
                                                              column and the other columns of the row say the cell is
The slots are cut by sample2.py. No published value is read into a sheet, a file or the screen.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import random

import numpy as np
import pandas as pd
import sample2 as two
from PIL import Image, ImageDraw

HERE = Path("docs/checks/reread")
SEED = 20261231
SIZE, FIRST_BATCH = 100, 101
# The last row of Guatemala stands right above a set-aside block whose places are not in the index (pages 180 and 204).
UNPAINTED = {("B3", "Guatemala", "16"), ("C2", "Guatemala", "16")}
ROW = 0.0112  # height of a printed row, as a share of the page


def left_unread(cells: pd.DataFrame) -> tuple[list[str], list[str]]:
    """Return the cells to read, and those left out because a set-aside row that cannot be painted is beside them."""
    first, second = pd.read_csv(HERE / "sample.csv"), pd.read_csv(HERE / "sample2.csv")
    seen = {*first.loc[first["stratum"] != "planted", "cell_id"], *second.loc[second["role"] == "new", "cell_id"]}
    left = sorted(set(two.one.population(cells)["cell_id"]) - seen)
    out = [c for c in left if tuple(c.split("|")[:3]) in UNPAINTED]
    return [c for c in left if c not in out], out


def draw(cells: pd.DataFrame) -> pd.DataFrame:
    """Return the slots of all batches; the last one is filled up to 108 with more repeats."""
    new, _ = left_unread(cells)
    first = pd.read_csv(HERE / "sample.csv")
    stratum = two.one.population(cells).set_index("cell_id")["stratum"]
    rng = random.Random(SEED)  # noqa: S311 - a seeded draw, not a secret
    rng.shuffle(new)
    parts = [new[i : i + SIZE] for i in range(0, len(new), SIZE)]
    count = len(parts)
    plants = rng.sample(sorted(first.loc[first["stratum"] != "planted", "cell_id"]), two.PLANTS * count)
    rows = []
    for b, part in enumerate(parts):
        slots = [(c, "new") for c in part]
        slots += [(c, "planted") for c in plants[b * two.PLANTS : (b + 1) * two.PLANTS]]
        slots += [(c, "repeat") for c in rng.sample(parts[b ^ 1], two.SLOTS - len(slots))]
        rng.shuffle(slots)
        rows += [(b + FIRST_BATCH, s, c, role) for s, (c, role) in enumerate(slots, 1)]
    out = pd.DataFrame(rows, columns=["batch", "slot", "cell_id", "role"])
    out.insert(3, "stratum", out["cell_id"].map(stratum))
    return out


def totals_above() -> dict[int, list[list[float]]]:
    """Return, per page, the strip above each set-aside block, up to the row before it: their department's total."""
    rows: dict[tuple[int, str, bool], list[list[float]]] = {}
    for line in Path("data/cells/index.jsonl").read_text(encoding="utf-8").splitlines():
        c = json.loads(line)
        if c["box"] is not None:
            aside = c["departamento"] in two.one.SET_ASIDE
            rows.setdefault((c["page"], c["cell_id"].rsplit("|", 1)[0], aside), []).append(c["box"])
    boxes = {key: [*found, two.one.name_box(key[1] + "|", {key[1]: found})] for key, found in rows.items()}
    out: dict[int, list[list[float]]] = {}
    for (page, row, aside), found in boxes.items():
        if not aside or not row.endswith("|0"):
            continue
        others = [b for (p, _, a), many in boxes.items() if p == page and not a for b in many]
        for box in found:
            near = [b[3] for b in others if b[0] < box[2] and b[2] > box[0] and b[1] < box[1] - ROW / 2]
            top = max([*near, box[1] - 4 * ROW]) + 0.0022
            if top < box[1]:
                out.setdefault(page, []).append([box[0], top, box[2], box[1]])
    return out


def placed(page: Image.Image, cells: pd.DataFrame, cell: str) -> tuple[list[float], list[float]]:
    """Return the box of a cell and of its row name from the rest of its block on the page, not from its own box.

    Across: the median middle of the numbers printed in that column. Down: a plane through the boxes of normal height.
    """
    table, dept, fila, variable = cell.split("|")
    here = cells[cells["page"] == cells.loc[cells["cell_id"] == cell, "page"].iloc[0]]
    block = here[(here["cuadro"] == table) & (here["departamento"] == dept)].dropna(subset="box")
    box = np.array(block["box"].to_list())
    flat = box[:, 3] - box[:, 1] < 1.1 * ROW
    plane = np.column_stack([np.ones(len(box)), block["fila"], (box[:, 0] + box[:, 2]) / 2])
    level = np.linalg.lstsq(plane[flat], (box[flat, 1] + box[flat, 3]) / 2, rcond=None)[0]
    same = block["variable"] == variable
    across = float(np.median([sum(two.snap(page, b)) / 2 for b in block.loc[same & (block["cell_id"] != cell), "box"]]))
    left = float(box[:, 0].min()) - 0.002

    def middle(x: float) -> float:
        """Return the height of the row at this place."""
        return float(level @ [1, int(fila), x])

    down, name = middle(across), middle(left - 0.12)
    half = 0.0043
    return [across - 0.014, down - half, across + 0.014, down + half], [left - 0.19, name - half, left, name + half]


def settle(slots: pd.DataFrame, cells: pd.DataFrame, pdf_path: str, folder: Path) -> int:
    """Write the slots listed as wide crops with the brackets placed again; return how many sheets."""
    import pypdfium2 as pdfium  # Mac only: the tests on GitHub load this file without it

    pdf, down, height = pdfium.PdfDocument(pdf_path), 9, two.SLOT_H * 2
    paint = [two.hidden_boxes(), totals_above()]
    images = []
    for c in slots.join(cells.set_index("cell_id")["page"], on="cell_id").to_dict("records"):
        page = pdf[c["page"] - 1].render(scale=8, grayscale=True).to_pil()
        pen, (w, h) = ImageDraw.Draw(page), page.size
        for b in [b for boxes in paint for b in boxes.get(c["page"], [])]:
            pen.rectangle(((b[0] - 0.02) * w, (b[1] - 0.002) * h, (b[2] + 0.02) * w, (b[3] + 0.002) * h), fill=255)
        images.append(two.slot_image(page, *placed(page, cells, c["cell_id"]), f"{c['batch']}-{c['slot']}", True))
    folder.mkdir(parents=True, exist_ok=True)
    for n, start in enumerate(range(0, len(images), down), 1):
        part = images[start : start + down]
        sheet = Image.new("RGB", (part[0].width, height * len(part)), "white")
        for i, image in enumerate(part):
            sheet.paste(image, (0, i * height))
        sheet.save(folder / f"sheet_{n}.png")
    return n


def main(argv: list[str]) -> int:
    """CLI: draw; cut PDF OUT_DIR; wide PDF OUT_DIR LIST; settle PDF OUT_DIR LIST."""
    cells = two.one.index()
    if argv[0] == "draw":
        slots, out = draw(cells), left_unread(cells)[1]
        slots.to_csv(HERE / "sample3.csv", index=False, lineterminator="\n")
        pd.DataFrame({"cell_id": out}).to_csv(HERE / "left_out3.csv", index=False, lineterminator="\n")
        print(slots.groupby(["role", "stratum"]).size().to_dict(), "left out", len(out))
        return 0
    slots, wide = pd.read_csv(HERE / "sample3.csv"), argv[0] == "wide"
    if wide or argv[0] == "settle":
        slots = pd.read_csv(argv[3])[["batch", "slot"]].merge(slots, on=["batch", "slot"], validate="one_to_one")
    if argv[0] == "settle":
        print(settle(slots, cells, argv[1], Path(argv[2])), "sheets")
        return 0
    print(two.cut(slots, cells, argv[1], Path(argv[2]), wide, totals_above()), "sheets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
