"""Draw and cut round seven of the re-read (RULE-7.md): unsettled cells of page 89 in the tiles that open sharp.

Run from the project folder:
  python docs/checks/reread/sample7.py tiles PDF          tiles7.json: does leaving out the empty part alter the rest?
  python docs/checks/reread/sample7.py draw               sample7.csv: the slots of the first look
  python docs/checks/reread/sample7.py cut PDF OUT LIST   OUT/X/sheet_K.png for each reader X of LIST
No published value is read into a sheet, a file or the screen.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import io
import json
import random
import struct
import subprocess
import tempfile

import numpy as np
import pandas as pd
import sample5 as five
import sample6 as six
from PIL import Image, ImageDraw

HERE = Path("docs/checks/reread")
SEED, EDGE = 20270107, 1024  # EDGE: width and height of the first tile, in points of the scan
LAST = 5  # the number of a tile's last part, the finest


def cells() -> pd.DataFrame:
    """Return the unsettled cells wholly outside the first tile, and the settled ones there that may be controls."""
    spots = pd.read_csv(HERE / "boxes5.csv").query("page == @six.PAGE").set_index("cell_id")
    out = (spots["left"] > six.TILE[0]) | (spots["down"] - five.four.HALF > six.TILE[1])
    unsettled = set(pd.read_csv(HERE / "verdicts5.csv")["cell_id"])
    found = spots.index[out].sort_values()
    return pd.DataFrame({"cell_id": found, "role": ["new" if c in unsettled else "control" for c in found]})


def draw() -> pd.DataFrame:
    """Return the slots: the unsettled cells and as many controls, once for each reader, in another order."""
    rng = random.Random(SEED)  # noqa: S311 - a seeded draw, not a secret
    every = cells().to_records(index=False).tolist()
    new = [c for c in every if c[1] == "new"]
    new += rng.sample([c for c in every if c[1] == "control"], len(new))
    rows = []
    for reader in six.READERS:
        rng.shuffle(new)
        rows += [(reader, slot, *cell) for slot, cell in enumerate(new, 1)]
    return pd.DataFrame(rows, columns=["reader", "slot", "cell_id", "role"])


def stream(pdf_path: str, number: int) -> bytes:
    """Return the scan of a page as the PDF holds it."""
    import pypdfium2 as pdfium  # Mac only, as in sample5.py

    scan = next(o for o in pdfium.PdfDocument(pdf_path)[number - 1].get_objects() if o.type == 3)
    return bytes(scan.get_data(decode_simple=False))


def parts(code: bytes) -> list[tuple[int, int, bytes]]:
    """Return the tile parts of a scan: tile, number of the part, and its bytes after the head."""
    at, out = code.find(b"\xff\x90", code.find(b"\xff\x4f\xff\x51")), []
    while code[at : at + 2] == b"\xff\x90":
        _, tile, length, number = struct.unpack(">HHIB", code[at + 2 : at + 11])
        out.append((tile, number, code[at + 12 : at + length]))
        at += length
    return out


def emptied(code: bytes) -> bytes:
    """Return a whole scan with the last part of its first tile filled with zeros, as page 89 has it."""
    at = code.find(b"\xff\x90", code.find(b"\xff\x4f\xff\x51"))
    while code[at : at + 2] == b"\xff\x90":
        _, tile, length, number = struct.unpack(">HHIB", code[at + 2 : at + 11])
        if (tile, number) == (0, LAST):
            return code[: at + 12] + bytes(length - 12) + code[at + length :]
        at += length
    raise ValueError("the first tile has no last part")


def ffmpeg(code: bytes, lowres: int = 0) -> np.ndarray:
    """Return a scan as ffmpeg's own decoder opens it, in colour; lowres leaves out that many of the finest levels."""
    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder) / "page.jp2", Path(folder) / "page.png"
        source.write_bytes(code)
        order = ["ffmpeg", "-v", "error", "-c:v", "jpeg2000", "-lowres", str(lowres), "-i", str(source)]
        order += ["-frames:v", "1", "-update", "1", str(target)]
        subprocess.run(order, check=True, capture_output=True)  # noqa: S603, S607
        return np.asarray(Image.open(target).convert("RGB")).astype(int)


def openjpeg(code: bytes) -> np.ndarray:
    """Return a scan as OpenJPEG opens it, in colour."""
    return np.asarray(Image.open(io.BytesIO(code)).convert("RGB")).astype(int)


def apart(one: np.ndarray, two: np.ndarray, edge: int) -> tuple[int, int]:
    """Return the largest difference between two pictures inside the first tile, and outside it."""
    if one.shape != two.shape:
        raise ValueError(f"pictures of two sizes: {one.shape} and {two.shape}")
    gap = np.abs(one - two).max(axis=2)
    inside = np.zeros(gap.shape, dtype=bool)
    inside[:edge, :edge] = True
    return int(gap[inside].max()), int(gap[~inside].max())


def tiles(pdf_path: str) -> dict[str, int | bool]:
    """Return the checks of RULE-7.md, section 2."""
    before = stream(pdf_path, six.PAGE)
    after, sound = six.without_empty_part(before), stream(pdf_path, 88)
    others = [[p for p in parts(c) if p[0]] for c in (before, after)]
    small, full = (apart(ffmpeg(before, k), ffmpeg(after, k), EDGE >> k) for k in (1, 0))
    decoders = apart(ffmpeg(after), openjpeg(after), EDGE)
    cut = openjpeg(six.without_empty_part(emptied(sound)))
    page88 = apart(openjpeg(sound), cut, EDGE)
    found = {
        "parts_of_the_other_tiles": len(others[0]),
        "same_bytes": others[0] == others[1],
        "half_size_other_tiles": small[1],
        "full_size_first_tile": full[0],
        "full_size_other_tiles": full[1],
        "two_decoders": max(decoders),
        "page_88_other_tiles": page88[1],
        "page_88_first_tile": page88[0],
    }
    same = not (found["half_size_other_tiles"] or found["full_size_first_tile"] or found["page_88_other_tiles"])
    return {**found, "passed": bool(found["same_bytes"] and same and found["two_decoders"] <= 1)}


def page(pdf_path: str) -> Image.Image:
    """Return page 89 with every tile as sharp as the file holds it, at the size of the places in boxes5.csv."""
    image = six.whole(pdf_path).resize(five.FULL, Image.Resampling.LANCZOS)
    box = tuple(int(s * side) for s, side in zip(five.LOGO, five.FULL * 2, strict=True))
    ImageDraw.Draw(image).rectangle(box, fill=255)
    return image


def main(argv: list[str]) -> int:
    """CLI: tiles PDF; draw; cut PDF OUT LIST."""
    if argv[0] == "tiles":
        found = tiles(argv[1])
        (HERE / "tiles7.json").write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(found, indent=1))
        return 0 if found["passed"] else 1
    if argv[0] == "draw":
        draw().to_csv(HERE / "sample7.csv", index=False, lineterminator="\n")
        return 0
    for reader, slots in pd.read_csv(argv[3]).groupby("reader"):
        print(reader, six.sheets(slots, page(argv[1]), Path(argv[2]) / str(reader)), "sheets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
