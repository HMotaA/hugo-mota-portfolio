"""Per-row tilt boxes for the doubtful page-89 cells on both screenshots (full page; zoom of rows 0-28).
Writes tilt/boxes_p89.json {cell key: {image dir: [x0, y0, x1, y1, how]}}. Run from the scratch folder."""
import json
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, "tilt")
from tilt_boxes import row_line, runs, words  # noqa: E402

P89 = {"Izabal": 0, "Zacapa": 6, "Chiquimula": 17, "Jalapa": 29, "Jutiapa": 37}
a = json.load(open("ocr/muni_a1_r3.json"))
targets = sorted(k for k, c in a.items() if c["status"] == "dudoso" and (c.get("nota") or "").startswith("página 89"))
out = {}
for d in ("rec/a3", "rec/a3/top"):
    g = json.load(open(f"{d}/grid.json"))
    B = json.load(open(f"{d}/boxes.json"))["boxes"]
    W = words(f"{d}/vis.tsv")
    ink = np.asarray(Image.open(f"{d}/p89x2.png").convert("L")) < 140
    H, Wd = ink.shape
    ys = [r["y"] for r in g["rows"]]
    half = 0.45 * float(np.median(np.diff(ys)))
    for k in targets:
        _, dept, i, j = k.split("|")
        r = P89[dept] + 1 + int(i)
        if r >= len(g["rows"]) or f"{r}|{j}" not in B:
            continue
        row = g["rows"][r]
        s, c, n, nums = row_line(W, row["x"], row["y"], g["skew"])
        how = "row fit" if n >= 3 else "grid skew"
        if n < 3:
            s, c = g["skew"], row["y"]
        b = B[f"{r}|{j}"]
        xr = b[2] - 0.012
        yc = c + s * ((b[0] + xr) / 2 - row["x"])
        ya, yb = int((yc - half) * H), int((yc + half) * H)
        xa, xb = int((xr - 0.07) * Wd), int((xr + 0.03) * Wd)
        bl = [q for q in runs(ink[ya:yb, xa:xb].sum(0), 0, int(0.008 * Wd)) if q[1] - q[0] > 3]
        box = [b[0], yc - half, b[2], yc + half]
        if bl:
            b0, b1 = min(bl, key=lambda q: abs(xa + q[1] - xr * Wd))
            if abs(xa + b1 - xr * Wd) < 0.02 * Wd:
                box = [max((xa + b0) / Wd - 0.005, b[0] - 0.01), yc - half, (xa + b1) / Wd + 0.005, yc + half]
        out.setdefault(k, {})[d] = box + [how]
json.dump(out, open("tilt/boxes_p89.json", "w"))
print(len(targets), len(out), sum(len(v) for v in out.values()))
