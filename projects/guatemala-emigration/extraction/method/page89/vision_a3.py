"""Vision reader for the page-89 screenshot: per-cell crops (cellocr2) pooled with whole-image reads (vis.tsv)."""
import json
import os
import subprocess
import sys

import numpy as np

OCR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../ocr")
sys.path.insert(0, OCR)
from repair import to_num  # noqa: E402

B = json.load(open("boxes.json"))
g = json.load(open("grid.json"))
inp = "\n".join(f"{k} " + " ".join(f"{v:.4f}" for v in b) for k, b in B["boxes"].items())
out = subprocess.run([f"{OCR}/cellocr2", "p89x2.png"], input=inp, capture_output=True, text=True).stdout
V = {k: [] for k in B["boxes"]}
for ln in out.splitlines():
    k, ink, t = (ln.split("\t", 2) + ["", ""])[:3]
    v = to_num(t)
    if v is not None:
        V[k].append(v)
ly = np.array([r["y"] for r in g["rows"]])
lx = np.array([r["x"] for r in g["rows"]])
for ln in open("vis.tsv"):
    x, y, w, h, t = ln.rstrip("\n").split("\t")
    x, y, w, h = map(float, (x, y, w, h))
    if x < 0.15 or (v := to_num(t)) is None:
        continue
    i = int(np.argmin(abs(ly + g["skew"] * (x + w / 2 - lx) - (y + h / 2))))
    j = int(np.argmin([abs(x + w - e) for e in B["edges"]]))
    if abs(x + w - B["edges"][j]) < 0.02 and v not in V[f"{i}|{j}"]:
        V[f"{i}|{j}"].append(v)
json.dump(V, open("vision_a3.json", "w"))
print("cells", len(V), "with a Vision value", sum(bool(v) for v in V.values()), "with 2 different values", sum(len(v) > 1 for v in V.values()))
