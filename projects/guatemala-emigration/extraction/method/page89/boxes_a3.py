"""Cell boxes for the page-89 screenshot: Vision's column edges plus the two found from ink (cols 2, 3)."""
import json

g = json.load(open("grid.json"))
EDGES = [0.267, 0.354, 0.447, 0.526] + g["edges"][2:]
assert len(EDGES) == 11
boxes = {}
for r, row in enumerate(g["rows"]):
    for j, e in enumerate(EDGES):
        left = max(e - 0.085, (EDGES[j - 1] if j else 0.2) + 0.01)
        xc = (left + e) / 2
        yc = row["y"] + g["skew"] * (xc - row["x"])
        boxes[f"{r}|{j}"] = [left, yc - 0.0085, e + 0.012, yc + 0.0085]
json.dump({"edges": EDGES, "boxes": boxes}, open("boxes.json", "w"))
