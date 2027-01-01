"""Draw and cut round five of the re-read (RULE-5.md): the published 2002 cells that had no box in the index.

Run from the project folder:
  python docs/checks/reread/sample5.py boxes PDF          boxes5.csv: where each number and its row's name are printed
  python docs/checks/reread/sample5.py draw               sample5.csv: the batches
  python docs/checks/reread/sample5.py cut PDF OUT_DIR    OUT_DIR/batch_NNN/sheet_K.png
  python docs/checks/reread/sample5.py wide PDF OUT LIST  the cells of LIST (slot, cell_id) again, larger
Page 89 does not open in the program that draws the other pages; ffmpeg's own JPEG 2000 decoder opens it. No published
value is read into a sheet, a file or the screen.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import random
import subprocess
import tempfile

import numpy as np
import pandas as pd
import place
import sample2 as two
import sample3 as three
import sample4 as four
from PIL import Image, ImageDraw

HERE = Path("docs/checks/reread")
SEED, PASSES = 20270105, 2
SIZE, FIRST_BATCH = 100, 801  # new cells in a batch, number of the first batch
FULL = (4896, 6333)  # every page is drawn at this size; the scan itself has 1275 x 1649 points
GREY = 170  # darker than this is print
# Set by hand on the page images, in shares of the page: rows = heights of the first and last name of each department's
# block and how many names; names = the strip they stand in; edges = the white gaps between columns at height at;
# lean = how far a column moves across per unit of height; fall = how far a row moves down from its name to the first
# number, and then from one column to the next.
PAGES = {
    89: {
        "table": "A3",
        "rows": {
            "Izabal": (0.2358, 0.2831, 5),
            "Zacapa": (0.3184, 0.4239, 10),
            "Chiquimula": (0.4591, 0.5767, 11),
            "Jalapa": (0.6119, 0.6816, 7),
            "Jutiapa": (0.7174, 0.8993, 17),
        },
        "names": (0.1375, 0.258),
        "edges": (0.2745, 0.345, 0.412, 0.471, 0.535, 0.577, 0.633, 0.687, 0.7365, 0.783, 0.832, 0.885),
        "at": 0.2244,
        "lean": 0.0128,
        "fall": (-0.0035, -0.0004),
    },
    180: {
        "table": "B3",
        "rows": {"Guatemala": (0.2508, 0.4191, 17)},
        "names": (0.122, 0.25),
        "edges": (0.2585, 0.314, 0.370, 0.421, 0.471, 0.520, 0.565, 0.610, 0.654, 0.6965, 0.741, 0.785, 0.829, 0.882),
        "at": 0.63,
        "lean": 0.0078,
        "fall": (0.0, -0.0001),
    },
    204: {
        "table": "C2",
        "rows": {"Sacatepéquez": (0.5485, 0.7070, 16)},
        "names": (0.122, 0.262),
        "edges": (0.2675, 0.3325, 0.4075, 0.480, 0.550, 0.6245, 0.692, 0.752, 0.814, 0.885),
        "at": 0.63,
        "lean": 0.0,
        "fall": (0.0002, 0.0002),
    },
}
LOGO = (0.866, 0.8978, 0.930, 0.935)  # the publisher's mark on page 89, painted white: it touches the last number
# The rows of a set-aside department and its total line: top and bottom at the left edge, and the fall to the right one.
ASIDE = {180: (0.4298, 0.535, -0.0014), 204: (0.421, 0.527, 0.0035)}


def to_read() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return the cells of round five, and the published ones still left out with the reason."""
    left = pd.read_csv(HERE / "left_out4.csv").merge(place.all_cells(), on="cell_id", validate="one_to_one")
    left = left[left["published"]]
    beside = [tuple(c.split("|")[:3]) in three.UNPAINTED for c in left["cell_id"]]
    out = left.loc[beside, ["cell_id"]].assign(reason="row beside a set-aside department")
    return left[~np.array(beside)], out


def draw_page(pdf_path: str, number: int) -> Image.Image:
    """Return a page in grey, with the rows of a set-aside department painted white."""
    import pypdfium2 as pdfium  # Mac only: the tests on GitHub load this file without it

    page = pdfium.PdfDocument(pdf_path)[number - 1]
    if number != 89:
        image = page.render(scale=8, grayscale=True).to_pil()
    else:
        scan = next(o for o in page.get_objects() if o.type == 3)
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / "page.jp2", Path(folder) / "page.png"
            source.write_bytes(bytes(scan.get_data(decode_simple=False)))
            order = ["ffmpeg", "-v", "error", "-i", str(source), "-frames:v", "1", "-update", "1", str(target)]
            subprocess.run(order, check=True, capture_output=True)  # noqa: S603, S607
            image = Image.open(target).convert("L").resize(FULL, Image.Resampling.LANCZOS)
            box = tuple(int(s * side) for s, side in zip(LOGO, FULL * 2, strict=True))
            ImageDraw.Draw(image).rectangle(box, fill=255)
    w, h = image.size
    if number in ASIDE:
        top, bottom, fall = ASIDE[number]
        ends = [(0, top * h), (w, (top + fall) * h), (w, (bottom + fall) * h), (0, bottom * h)]
        ImageDraw.Draw(image).polygon(ends, fill=255)
    return image


def line_near(ink: np.ndarray, left: float, right: float, down: float) -> tuple[float, float, float]:
    """Return left edge, middle height and right edge of the print closest to this height between two edges."""
    h, w = ink.shape
    found = place.on_the_line(ink, left, right, down)
    if found is None:
        raise ValueError(f"no print at {down:.4f} between {left:.3f} and {right:.3f}")
    middle = (found[0] + found[1]) / 2
    strip = ink[int((middle - 0.0028) * h) : int((middle + 0.0028) * h), int(left * w) : int(right * w)]
    parts = place.runs(strip.sum(axis=0) >= 2, int((0.012 if right - left > 0.1 else place.GAP) * w), 6)
    a, b = max(parts, key=lambda p: p[1] - p[0])
    return left + a / w, middle, left + b / w


def boxes(pdf_path: str) -> pd.DataFrame:
    """Return the place of every number and name of the blocks without boxes, walking along each row from its name."""
    every = place.all_cells()
    columns = {n: every.loc[every["cuadro"] == p["table"], "variable"].unique() for n, p in PAGES.items()}
    out = []
    for number, page in PAGES.items():
        ink = np.asarray(draw_page(pdf_path, number)) < GREY
        edges = page["edges"]
        for dept, (first, last, rows) in page["rows"].items():
            for fila in range(rows):
                rough = first + fila * (last - first) / (rows - 1)
                name = line_near(ink, *page["names"], rough)
                down = name[1] + page["fall"][0]
                for k, column in enumerate(columns[number]):
                    lean = page["lean"] * (down - page["at"])
                    spot = line_near(ink, edges[k] + lean, edges[k + 1] + lean, down)
                    down = spot[1] + page["fall"][1]
                    out.append([f"{page['table']}|{dept}|{fila}|{column}", number, *spot, *name])
    head = ["cell_id", "page", "left", "down", "right", "name_left", "name_down", "name_right"]
    return pd.DataFrame(out, columns=head).round(5)


def draw() -> pd.DataFrame:
    """Return the slots: every cell in two batches of different readers, and planted errors from earlier rounds."""
    new = sorted(to_read()[0]["cell_id"])
    plants = planted()
    rng = random.Random(SEED)  # noqa: S311 - a seeded draw, not a secret
    rng.shuffle(new)
    parts = [new[i : i + SIZE] for i in range(0, len(new), SIZE)]
    groups = [parts[0:2], parts[2:4], parts[4:7]]
    readers = ["ABC", "BCA"]  # who reads each group, first and second time
    extra = iter(rng.sample(plants, (two.SLOTS - SIZE) * PASSES * len(parts)))
    rows, batch = [], FIRST_BATCH
    for turn in range(PASSES):
        for group, reader in zip(groups, readers[turn], strict=True):
            cells = [c for part in group for c in part]
            if turn:
                rng.shuffle(cells)
            for start in range(0, len(cells), SIZE):
                slots = [(c, "new") for c in cells[start : start + SIZE]]
                slots += [(next(extra), "planted") for _ in range(two.SLOTS - len(slots))]
                rng.shuffle(slots)
                rows += [(turn + 1, batch, s, c, role, reader) for s, (c, role) in enumerate(slots, 1)]
                batch += 1
    return pd.DataFrame(rows, columns=["pass", "batch", "slot", "cell_id", "role", "reader"])


def planted() -> list[str]:
    """Return the cells of tables A3, B3 and C2 that rounds one to four read, and no reader doubted."""
    known = [pd.read_csv(HERE / f"sample{n}").query("role == 'new'")["cell_id"] for n in ("2.csv", "3.csv", "4.csv.gz")]
    doubted = set()
    for n in ("3", "4"):
        doubted |= set(pd.read_csv(HERE / f"verdicts{n}.csv")["cell_id"])
    cells = place.all_cells()
    boxed = set(cells.loc[cells["box"].notna() & cells["page"].isin(PLANT_PAGES), "cell_id"])
    keep = {c for c in pd.concat(known) if c[:3] in ("A3|", "B3|", "C2|")}
    return sorted(c for c in (keep & boxed) - doubted if tuple(c.split("|")[:3]) not in three.UNPAINTED)


PLANT_PAGES = (88, 181, 205)  # the next page of the same three tables


def places(cells: list[str], pdf_path: str) -> dict[str, tuple[Image.Image, place.Box, place.Box]]:
    """Return, for each cell, its page and the places of its number and name."""
    own = pd.read_csv(HERE / "boxes5.csv").set_index("cell_id")
    index = place.all_cells().set_index("cell_id", drop=False)
    hidden = index["departamento"].isin(two.one.SET_ASIDE)
    wanted = index.loc[cells]
    if wanted["departamento"].isin(two.one.SET_ASIDE).any():
        raise ValueError("a cell belongs to a set-aside department")
    out = {}
    for key, part in wanted.groupby("page"):
        number = int(str(key))
        page = draw_page(pdf_path, number)
        if number in PAGES:
            for c in part["cell_id"]:
                p = own.loc[c]
                out[c] = page, [p["left"], p["down"], p["right"]], [p["name_left"], p["name_down"], p["name_right"]]
            continue
        here = index[(index["page"] == number) & index["box"].notna()]
        four.paint(page, number, here[hidden[here.index]])
        ink = place.ink_of(page)
        blocks = place.blocks_of(ink, here[~hidden[here.index]])
        for c in part.to_dict("records"):
            block = blocks[c["cuadro"], c["departamento"]]
            out[c["cell_id"]] = page, *place.cell_place(ink, block, c["fila"], c["variable"])[:2]
    return out


def sheets(slots: pd.DataFrame, pdf_path: str, folder: Path, wide: bool) -> int:
    """Write the slots on sheets of 54, or of 9 when wide; return how many sheets."""
    found = places(sorted(set(slots["cell_id"])), pdf_path)
    zoom, across, down = (2, 1, 9) if wide else (1, two.COLS, two.ROWS)
    size, per = (two.SLOT_W * zoom, two.SLOT_H * zoom), across * down
    folder.mkdir(parents=True, exist_ok=True)
    rows = slots.to_dict("records")
    for n, start in enumerate(range(0, len(rows), per), 1):
        sheet = Image.new("RGB", (size[0] * across, size[1] * down), "white")
        for i, slot in enumerate(rows[start : start + per]):
            image = four.slot_image(*found[slot["cell_id"]], str(slot["slot"]), wide)
            sheet.paste(image, (i // down * size[0], i % down * size[1]))
        sheet.save(folder / f"sheet_{n}.png")
    return -(-len(rows) // per)


def main(argv: list[str]) -> int:
    """CLI: boxes PDF; draw; cut PDF OUT_DIR; wide PDF OUT_DIR LIST."""
    if argv[0] == "boxes":
        found = boxes(argv[1])
        found[found["cell_id"].isin(to_read()[0]["cell_id"])].to_csv(
            HERE / "boxes5.csv", index=False, lineterminator="\n"
        )
    elif argv[0] == "draw":
        slots, (_, out) = draw(), to_read()
        slots.to_csv(HERE / "sample5.csv", index=False, lineterminator="\n")
        out.to_csv(HERE / "left_out5.csv", index=False, lineterminator="\n")
        print(slots.groupby(["reader", "role"]).size().unstack(), "left out", len(out))
    elif argv[0] == "cut":
        for batch, slots in pd.read_csv(HERE / "sample5.csv").groupby("batch"):
            sheets(slots, argv[1], Path(argv[2]) / f"batch_{batch}", False)
    else:
        print(sheets(pd.read_csv(argv[3]), argv[1], Path(argv[2]), True), "sheets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
