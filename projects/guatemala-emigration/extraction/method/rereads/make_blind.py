"""Blind third read: context crops of the 24 cells that each block one doubtful column, mixed with 12 decoy cells
whose value is already verified (6 by sum, 6 by A1 on page 89). Shuffled with Random(2026); ids B01..B36.
No values, totals, labels or reader outputs appear in the images. Run from the scratch folder."""
import json
import random
import sys

import numpy as np

from PIL import Image, ImageDraw

sys.path.insert(0, "ocr")
from export_cells import cell_box  # noqa: E402

TARGETS = ['A2|Huehuetenango|18|11', 'A6|Huehuetenango|30|9', 'A8|Huehuetenango|19|12', 'B1|Sololá|16|5',
           'B3|Sololá|14|8', 'B3|San Marcos|6|9', 'B3|San Marcos|7|10', 'B3|Baja Verapaz|4|9', 'B3|Jutiapa|6|10',
           'B4|Huehuetenango|16|12', 'C2|Sacatepéquez|4|8', 'C2|Sololá|7|5', 'D3|Sololá|15|1',
           'D3|Quetzaltenango|2|7', 'A3|Izabal|4|3', 'A3|Izabal|0|4', 'A3|Izabal|4|5', 'A3|Izabal|0|8',
           'A3|Zacapa|9|1', 'A3|Zacapa|7|2', 'A3|Zacapa|2|5', 'A3|Jalapa|0|2', 'A3|Jalapa|0|5', 'A3|Jalapa|1|7']
P89 = {"Izabal": 0, "Zacapa": 6, "Chiquimula": 17, "Jalapa": 29, "Jutiapa": 37}
rng = random.Random(2026)
raw = {(c, b["dept"]): b["munis"] for c, t in json.load(open("ocr/muni_raw.json")).items() for b in t["blocks"]}
ver = {(c, b["dept"]): b for c, t in json.load(open("ocr/muni_verified_r2.json")).items() for b in t["blocks"]}
a1 = json.load(open("ocr/muni_a1_r2.json"))

# decoys: 6 plain sum-verified cells in the same blocks as ordinary-page targets, 6 A1 cells from page 89
decoys = []
ordinary = [t for t in TARGETS if not t.startswith("A3|")]
for t in rng.sample(ordinary, 6):
    code, dept, _, _ = t.split("|")
    b = ver[(code, dept)]
    opts = [(i, j) for j, s in enumerate(b["colstat"]) if s == "verificado" for i in range(len(b["cells"]))
            if not b["status"][i][j] and isinstance(b["cells"][i][j], int)]
    i, j = rng.choice(opts)
    decoys.append((f"{code}|{dept}|{i}|{j}", b["cells"][i][j]))
p89ok = sorted(k for k, v in a1.items() if k.startswith("A3|") and v.get("nota") == "página 89, captura"
               and v["status"] == "verificado A1" and k.split("|")[1] in ("Izabal", "Zacapa", "Jalapa"))
for k in rng.sample(p89ok, 6):
    decoys.append((k, a1[k]["value"]))
for t in ordinary:  # row lists must line up with the verified blocks
    code, dept, _, _ = t.split("|")
    assert len(raw[(code, dept)]) == len(ver[(code, dept)]["cells"]), t

pages = {}
b89 = json.load(open("rec/a3/boxes.json"))["boxes"]
b89t = json.load(open("rec/a3/top/boxes.json"))["boxes"]


def img(path):
    if path not in pages:
        pages[path] = Image.open(path).convert("L")
    return pages[path]


def runs(prof, thr, gap):
    """[start, end) runs where prof > thr, merging gaps shorter than `gap`."""
    out, st, last = [], None, -10**9
    for n, v in enumerate(prof):
        if v > thr:
            if st is None or n - last > gap:
                if st is not None:
                    out.append((st, last + 1))
                st = n
            last = n
    if st is not None:
        out.append((st, last + 1))
    return out


def snap(im, b):
    """Tight box on the text line nearest the cell centre, around the number whose right edge is nearest the
    column edge (the OCR row box is ~1.8 rows tall, which made some crops ambiguous)."""
    W, H = im.size
    a = np.asarray(im, dtype=np.uint8) < 140
    yc = (b[1] + b[3]) / 2
    x0, x1 = int((b[0] - 0.01) * W), int((b[2] + 0.03) * W)
    y0, y1 = int((yc - 0.012) * H), int((yc + 0.012) * H)
    lines = runs(a[y0:y1, x0:x1].sum(1), 1, 1)
    if not lines:
        return b
    ly0, ly1 = min(lines, key=lambda r: abs(y0 + (r[0] + r[1]) / 2 - yc * H))
    blobs = runs(a[y0 + ly0:y0 + ly1, x0:x1].sum(0), 0, int(0.006 * W))
    if not blobs:
        return b
    bx0, bx1 = min(blobs, key=lambda r: abs(x0 + r[1] - b[2] * W + 0.004 * W))
    p = 0.004
    return ((x0 + bx0) / W - p, (y0 + ly0) / H - p / 2, (x0 + bx1) / W + p, (y0 + ly1) / H + p / 2)


def ctx(k):
    code, dept, i, j = k.split("|")
    i, j = int(i), int(j)
    if code == "A3" and dept in P89:
        r = P89[dept] + 1 + i
        key = f"{r}|{j}"
        if key in b89t:
            im, b = img("rec/a3/top/p89x2.png"), b89t[key]
        else:
            im, b = img("rec/a3/p89x2.png"), b89[key]
        dx, dy = 0.07, 0.03 if im.size[0] > im.size[1] else 0.02
    else:
        m = raw[(code, dept)][i]
        im = img(f"ocr/mh/png/p{m['page']:03d}.png")
        b = snap(im, cell_box(m, j))
        dx, dy = 0.06, 0.017
    W, H = im.size
    xc, yc = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    X0, X1, Y0, Y1 = xc - dx, xc + dx, yc - dy, yc + dy
    W0 = 660
    H0 = int(W0 * (Y1 - Y0) * H / ((X1 - X0) * W))
    c = im.crop((int(X0 * W), int(Y0 * H), int(X1 * W), int(Y1 * H))).convert("RGB").resize((W0, H0), Image.LANCZOS)
    sx, sy = W0 / ((X1 - X0) * W), H0 / ((Y1 - Y0) * H)
    ImageDraw.Draw(c).rectangle([(b[0] - X0) * W * sx, (b[1] - Y0) * H * sy, (b[2] - X0) * W * sx,
                                 (b[3] - Y0) * H * sy], outline=(220, 0, 0), width=2)
    return c


items = [(t, None) for t in TARGETS] + decoys
rng.shuffle(items)
key = {}
for n, (k, v) in enumerate(items, 1):
    cid = f"B{n:02d}"
    ctx(k).save(f"blind/cells/{cid}.png")
    key[cid] = {"key": k, "decoy_value": v}
json.dump(key, open("blind/key.json", "w"), ensure_ascii=False, indent=1)
print(len(items), "cells;", sum(v is not None for _, v in items), "decoys")
