"""Cell boxes for the zoomed top-half screenshot (Izabal..Ipala): Vision found all 11 column edges here."""
import json

import numpy as np

g = json.load(open("grid.json"))
EDGES = g["edges"]
assert len(EDGES) == 11
half = 0.5 * float(np.median(np.diff([r["y"] for r in g["rows"]])))
boxes = {}
for r, row in enumerate(g["rows"]):
    for j, e in enumerate(EDGES):
        left = max(e - 0.085, (EDGES[j - 1] if j else 0.2) + 0.01)
        yc = row["y"] + g["skew"] * ((left + e) / 2 - row["x"])
        boxes[f"{r}|{j}"] = [left, yc - half, e + 0.012, yc + half]
json.dump({"edges": EDGES, "boxes": boxes}, open("boxes.json", "w"))
