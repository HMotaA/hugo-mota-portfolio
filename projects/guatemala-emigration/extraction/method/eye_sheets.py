"""Build the context sheets Claude read blind in amendment A1 (method record, Claude-written).

Order: keys of eye_queue.json (eye + audit), sorted, shuffled with random.Random(2002), saved to order.json.
Each cell: a crop of the page (cell centre +/-0.06 page width, +/-0.017 height) with the cell box in red,
24 cells per sheet (4 x 6), labelled #n. No reader values appear on the sheets.
Run from the scratch folder: python3 eye_sheets.py  (needs ocr/muni_raw.json, ocr/mh/png, ocr/eye_queue.json).
"""
import json
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, "ocr")
from export_cells import cell_box  # noqa: E402

W0, H0, C, R = 330, 150, 4, 6
q = json.load(open("ocr/eye_queue.json"))
keys = sorted(set(q["eye"]) | set(q["audit"]))
random.Random(2002).shuffle(keys)
json.dump(keys, open("eye2/order.json", "w"))
munis = {(code, b["dept"]): b["munis"] for code, t in json.load(open("ocr/muni_raw.json")).items() for b in t["blocks"]}
pages: dict[int, Image.Image] = {}


def ctx(k: str) -> Image.Image:
    """Context crop of one cell with its box drawn in red."""
    code, dept, i, j = k.split("|")
    m = munis[(code, dept)][int(i)]
    p = m["page"]
    if p not in pages:
        pages[p] = Image.open(f"ocr/mh/png/p{p:03d}.png").convert("L")
    im = pages[p]
    W, H = im.size
    b = cell_box(m, int(j))
    xc, yc = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    X0, X1, Y0, Y1 = xc - 0.06, xc + 0.06, yc - 0.017, yc + 0.017
    crop = im.crop((int(X0 * W), int(Y0 * H), int(X1 * W), int(Y1 * H))).convert("RGB").resize((W0, H0), Image.LANCZOS)
    sx, sy = W0 / ((X1 - X0) * W), H0 / ((Y1 - Y0) * H)
    ImageDraw.Draw(crop).rectangle([(b[0] - X0) * W * sx, (b[1] - Y0) * H * sy, (b[2] - X0) * W * sx, (b[3] - Y0) * H * sy],
                                   outline=(220, 0, 0), width=2)
    return crop


per = C * R
for s in range(0, len(keys), per):
    sh = Image.new("RGB", (C * (W0 + 55), R * (H0 + 8)), "white")
    dr = ImageDraw.Draw(sh)
    for n, k in enumerate(keys[s:s + per]):
        x, y = (n % C) * (W0 + 55), (n // C) * (H0 + 8)
        dr.text((x + 4, y + H0 // 2 - 5), f"#{s + n}", fill=0)
        sh.paste(ctx(k), (x + 50, y))
    sh.save(f"eye2/s{s // per:02d}.png")
