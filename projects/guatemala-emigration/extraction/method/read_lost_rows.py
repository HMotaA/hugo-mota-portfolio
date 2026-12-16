"""Read the 5 recovered rows (method record, Claude-written; run from the OCR folder, as it was run).

1. Boxes: ink_boxes() per cell; a cell with no clean band gets a box from a line fit through the row's others.
2. Vision: cellocr2 on each box (blank text with little ink = 0, as in repair.py).
3. Qwen4: vision_reader.read_cells on the same crops (resumable log). Claude's eye readings were written to
   ../rec/eye_rows.json before steps 2-3 ran. usage: read_lost_rows.py <repo dir>
"""
import json
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path[:0] = [".", "../rec", f"{sys.argv[1]}/tools/ine2002"]
import vision_reader as vr  # noqa: E402
from export_cells import cell_box, crop  # noqa: E402
from lostrows import ink_boxes, raw, rows  # noqa: E402
from repair import to_num  # noqa: E402

boxes, crops, jobs = {}, {}, {}
for code, dept, label, after, m in rows():
    b = next(x for x in raw[code]["blocks"] if x["dept"] == dept)
    a, c = b["munis"][after], b["munis"][after + 1]
    im = Image.open(f"mh/png/p{m['page']:03d}.png")
    bx = ink_boxes(m, a, c, im, cell_box)
    xs = [(x[0] + x[2]) / 2 for x in bx if x]
    ys = [(x[1] + x[3]) / 2 for x in bx if x]
    s, i0 = np.polyfit(xs, ys, 1)
    for j, x in enumerate(bx):
        if x is None:
            ca = cell_box(a, j)
            y = s * (ca[0] + ca[2]) / 2 + i0
            bx[j] = [ca[0], y - 0.0092, ca[2], y + 0.0092]
    k0 = f"{code}|{dept}|{label}"
    boxes[k0] = bx
    for j, x in enumerate(bx):
        crops[f"{k0}|{j}"] = crop(im, x)
        jobs.setdefault(m["page"], []).append((f"{k0}|{j}", x))
json.dump(boxes, open("../rec/boxes.json", "w"))
V = {}
for p, items in jobs.items():
    inp = "\n".join(f"{k.replace(' ', '_')} " + " ".join(f"{v:.4f}" for v in b) for k, b in items)
    out = subprocess.run(["./cellocr2", f"mh/png/p{p:03d}.png"], input=inp, capture_output=True, text=True).stdout
    for ln in out.splitlines():
        k, ink, t = (ln.split("\t", 2) + ["", ""])[:3]
        v = to_num(t)
        V[k.replace("_", " ")] = 0 if v is None and ink.isdigit() and int(ink) < 40 else v
json.dump(V, open("../rec/vision.json", "w"), ensure_ascii=False)
vr.read_cells(crops, "../rec/qwen_rows.jsonl")
# San Marcos La Laguna, D1 col 4: its earlier "total minus rest" value hid the lost San Lucas Tolimán row
sm = next(x for x in raw["D1"]["blocks"] if x["dept"] == "Sololá")["munis"][12]
im = Image.open(f"mh/png/p{sm['page']:03d}.png")
vr.read_cells({"D1|Sololá|12|4": crop(im, cell_box(sm, 4))}, "../rec/qwen_rows.jsonl")
