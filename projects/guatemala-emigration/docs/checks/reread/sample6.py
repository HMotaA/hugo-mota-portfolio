"""Draw and cut round six of the re-read (RULE-6.md): the 74 cells of page 89 that have no published value.

Run from the project folder:
  python docs/checks/reread/sample6.py boxes PDF          boxes6.csv: the places of the empty cells
  python docs/checks/reread/sample6.py draw               sample6.csv: the slots of the first look
  python docs/checks/reread/sample6.py cut PDF OUT LIST   OUT/X/sheet_K.png for each reader X of LIST
  python docs/checks/reread/sample6.py whole PDF OUT.png  page 89 with three of its four tiles sharp
The second look, LIST again6.csv, is cut with more contrast. No published value is read into a sheet, a file or the
screen.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import io
import random
import struct

import pandas as pd
import place
import sample5 as five
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = Path("docs/checks/reread")
SEED, PAGE, READERS, PER_SHEET = 20270106, 89, "AB", 9
SLOT = 1000, 156  # width and height of a slot
CONTROLS = {
    "Izabal": ["jefe_hogar", "esposo_companero"],
    "Zacapa": ["esposo_companero", "hijo_hijastro"],
    "Chiquimula": ["yerno_nuera", "nieto", "hermano", "suegro_suegra"],
}
TILE = 1024 / 1275, 1024 / 1649  # right and lower edge of the page's first tile, in shares of the page


def cells() -> pd.DataFrame:
    """Return the empty cells of page 89 and their controls, with their role."""
    page = place.all_cells().query("page == @PAGE and cuadro == 'A3'")
    empty = page.loc[~page["published"], ["cell_id"]].assign(role="new")
    wanted = [v in CONTROLS.get(d, []) for d, v in zip(page["departamento"], page["variable"], strict=True)]
    return pd.concat([empty, page.loc[wanted, ["cell_id"]].assign(role="control")], ignore_index=True)


def draw() -> pd.DataFrame:
    """Return the slots of the first look: every cell once for each reader, in another order."""
    rng = random.Random(SEED)  # noqa: S311 - a seeded draw, not a secret
    rows = []
    for reader in READERS:
        order = sorted(cells().to_records(index=False).tolist())
        rng.shuffle(order)
        rows += [(reader, slot, *cell) for slot, cell in enumerate(order, 1)]
    return pd.DataFrame(rows, columns=["reader", "slot", "cell_id", "role"])


def slot_image(page: Image.Image, number: place.Box, name: place.Box, label: str) -> Image.Image:
    """Return one slot: its label, the printed name of the row, and its number twice, larger and smaller."""
    w, h = page.size
    out = Image.new("RGB", SLOT, "white")
    pen = ImageDraw.Draw(out)
    pen.rectangle((0, 0, SLOT[0] - 1, SLOT[1] - 1), outline=(150, 150, 150))
    pen.text((8, SLOT[1] // 2 - 12), label, fill=(0, 0, 160), font=ImageFont.load_default(22))
    for box, left, width, height, half in (
        (name, 70, 330, 148, 0.0056),
        (number, 430, 360, 148, 0.0048),
        (number, 820, 170, 64, 0.0048),
    ):
        edges = ((box[0] - 0.003) * w, (box[1] - half) * h, (box[2] + 0.003) * w, (box[1] + half) * h)
        crop = page.crop(tuple(int(e) for e in edges))
        k = min(width / crop.width, height / crop.height)
        crop = crop.resize((int(crop.width * k), int(crop.height * k)), Image.Resampling.LANCZOS)
        out.paste(crop, (left, (SLOT[1] - crop.height) // 2))
    return out


def sheets(slots: pd.DataFrame, page: Image.Image, folder: Path) -> int:
    """Write the slots on sheets of nine larger crops; return how many sheets."""
    spots = pd.concat([pd.read_csv(HERE / f"boxes{n}.csv") for n in (5, 6)]).set_index("cell_id")
    folder.mkdir(parents=True, exist_ok=True)
    rows = slots.to_dict("records")
    for start in range(0, len(rows), PER_SHEET):
        images = []
        for slot in rows[start : start + PER_SHEET]:
            p = spots.loc[slot["cell_id"]]
            number, name = ([p[k + "left"], p[k + "down"], p[k + "right"]] for k in ("", "name_"))
            images.append(slot_image(page, number, name, str(slot["slot"])))
        w, h = images[0].size
        sheet = Image.new("RGB", (w, h * PER_SHEET), "white")
        for i, image in enumerate(images):
            sheet.paste(image, (0, i * h))
        sheet.save(folder / f"sheet_{start // PER_SHEET + 1}.png")
    return -(-len(rows) // PER_SHEET)


def without_empty_part(stream: bytes) -> bytes:
    """Return a JPEG 2000 file without the tile parts that hold only zeros, so that a decoder reads the others."""
    start = stream.find(b"\xff\x4f\xff\x51")  # start of the code, then its size marker
    at = stream.find(b"\xff\x90", start)
    head, parts = stream[:at], []
    while stream[at : at + 2] == b"\xff\x90":
        _, tile, length = struct.unpack(">HHI", stream[at + 2 : at + 10])
        if not length:
            raise ValueError("a tile part gives no length")
        parts.append((tile, stream[at : at + length]))
        at += length
    kept = [(t, p) for t, p in parts if p[12:].strip(b"\0")]
    count = {t: sum(k == t for k, _ in kept) for t, _ in kept}
    body = b"".join(p[:11] + bytes([count[t]]) + p[12:] for t, p in kept)  # the last byte of a part's head: how many
    box = head.rfind(b"jp2c")
    out = head + body + stream[at:]
    return out if box < 0 else out[: box - 4] + struct.pack(">I", len(out) - box + 4) + out[box:]


def whole(pdf_path: str) -> Image.Image:
    """Return page 89 with every tile as sharp as the file holds it."""
    import pypdfium2 as pdfium  # Mac only, as in sample5.py

    scan = next(o for o in pdfium.PdfDocument(pdf_path)[PAGE - 1].get_objects() if o.type == 3)
    return Image.open(io.BytesIO(without_empty_part(bytes(scan.get_data(decode_simple=False))))).convert("L")


def main(argv: list[str]) -> int:
    """CLI: boxes PDF; draw; cut PDF OUT LIST; whole PDF OUT."""
    if argv[0] == "boxes":
        found = five.boxes(argv[1])
        empty = cells().query("role == 'new'")["cell_id"]
        found[found["cell_id"].isin(empty)].to_csv(HERE / "boxes6.csv", index=False, lineterminator="\n")
    elif argv[0] == "draw":
        draw().to_csv(HERE / "sample6.csv", index=False, lineterminator="\n")
    elif argv[0] == "cut":
        page = five.draw_page(argv[1], PAGE)
        if Path(argv[3]).name.startswith("again"):
            page = ImageEnhance.Contrast(page.filter(ImageFilter.UnsharpMask(radius=5, percent=180))).enhance(1.3)
        for reader, slots in pd.read_csv(argv[3]).groupby("reader"):
            print(reader, sheets(slots, page, Path(argv[2]) / str(reader)), "sheets")
    else:
        whole(argv[1]).save(argv[2])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
