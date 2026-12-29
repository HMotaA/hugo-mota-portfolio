"""Box accuracy on verified cells: the OCR number whose centre lies inside the box must equal the verified value.
usage: python3 tilt/box_test.py <module> [n]"""
import importlib
import json
import random
import re
import sys

sys.path.insert(0, "tilt")
sys.path.insert(0, "ocr")
from export_cells import cell_box  # noqa: E402

T = importlib.import_module(sys.argv[1])
N = int(sys.argv[2]) if len(sys.argv) > 2 else 600
ver = {(c, b["dept"]): b for c, t in json.load(open("ocr/muni_verified_r2.json")).items() for b in t["blocks"]}
pages_doubt = {v[0] for v in json.load(open("tilt/boxes_v1.json")).values()}
pool = []
for (code, dept), b in ver.items():
    if code == "A12" or len(T.raw.get((code, dept), [])) != len(b["cells"]):
        continue
    for j, st in enumerate(b["colstat"]):
        if st != "verificado":
            continue
        for i in range(len(b["cells"])):
            v = b["cells"][i][j]
            if T.raw[(code, dept)][i]["page"] in pages_doubt and isinstance(v, int) and not b["status"][i][j]:
                pool.append((code, dept, i, j, v))
rng = random.Random(11)
sample = rng.sample(pool, min(N, len(pool)))
words = {}
res = {"right": 0, "wrong": 0, "none": 0, "old right": 0}
wrong = []
for code, dept, i, j, v in sample:
    bx = T.make_box(code, dept, i, j)
    p = T.raw[(code, dept)][i]["page"]
    if p not in words:
        words[p] = T.words(f"ocr/mh/t2/p{p:03d}.tsv")

    def inside(b):
        got = [t for x, y, w, h, t in words[p] if T.NUM.match(t) and b[0] <= x + w / 2 <= b[2]
               and b[1] <= y + h / 2 <= b[3]]
        return [int(re.sub(r"[,.]", "", t)) for t in got]
    got = inside(bx[1:5]) if bx else []
    old = inside(cell_box(T.raw[(code, dept)][i], j))
    res["old right"] += old == [v]
    if not got:
        res["none"] += 1
    elif got == [v]:
        res["right"] += 1
    else:
        res["wrong"] += 1
        wrong.append((code, dept, i, j, v, got))
print(len(sample), res)
for w in wrong[:8]:
    print("  ", w)
