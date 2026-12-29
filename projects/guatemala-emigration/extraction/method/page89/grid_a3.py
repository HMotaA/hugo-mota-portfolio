"""Cell grid of the page-89 screenshot from Vision's whole-image boxes: 55 label rows, 11 right-edge columns, one skew."""
import json

import numpy as np

obs = [ln.rstrip("\n").split("\t") for ln in open("vis.tsv")]
obs = [(float(x), float(y), float(w), float(h), t) for x, y, w, h, t in obs]
labels = sorted([o for o in obs if o[0] < 0.15], key=lambda o: o[1])
nums = [o for o in obs if o[0] >= 0.15]
ly = np.array([o[1] + o[3] / 2 for o in labels])
lx = np.array([o[0] + o[2] / 2 for o in labels])


def assign(s):
    """Row index and residual of each number observation for skew s (dy per unit x)."""
    out = []
    for x, y, w, h, _ in nums:
        xc, yc = x + w / 2, y + h / 2
        pred = ly + s * (xc - lx)
        i = int(np.argmin(abs(pred - yc)))
        out.append((i, yc - pred[i]))
    return out


best = min(np.linspace(-0.03, 0.03, 121), key=lambda s: sum(r * r for _, r in assign(s)))
rights = sorted(x + w for x, y, w, h, _ in nums)
edges, cur = [], [rights[0]]
for r in rights[1:]:
    if r - cur[-1] > 0.02:
        edges.append(float(np.median(cur)))
        cur = []
    cur.append(r)
edges.append(float(np.median(cur)))
print("skew", round(best, 4), "columns", len(edges), [round(e, 3) for e in edges])
res = [abs(r) for _, r in assign(best)]
print("row residual max", round(max(res), 4), "row spacing", round(float(np.median(np.diff(ly))), 4))
json.dump({"skew": best, "edges": edges, "rows": [{"label": o[4], "y": float(a), "x": float(b)}
           for o, a, b in zip(labels, ly, lx)]}, open("grid.json", "w"), ensure_ascii=False)
