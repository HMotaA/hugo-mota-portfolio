"""Blind eye for the doubtful ordinary-page cells the eye never read (fixed boxes, run 2),
mixed with 24 verified decoys boxed the same way. Shuffled with Random(2002); ids T001... Run from scratch."""
import json
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, "tilt")
from tilt_boxes_v2 import make_box, raw  # noqa: E402

a = json.load(open("ocr/muni_a1_r3.json"))
ver = {(c, b["dept"]): b for c, t in json.load(open("ocr/muni_verified_r2.json")).items() for b in t["blocks"]}
B = json.load(open("tilt/boxes.json"))
rng = random.Random(2003)
targets = [k for k, c in a.items() if c["status"] == "dudoso" and k in B and c.get("E") is None]
pages = sorted({B[k][0] for k in targets})
pool = []
for (code, dept), b in ver.items():
    if code == "A12" or len(raw.get((code, dept), [])) != len(b["cells"]):
        continue
    for j, st in enumerate(b["colstat"]):
        if st != "verificado":
            continue
        for i in range(len(b["cells"])):
            v = b["cells"][i][j]
            if raw[(code, dept)][i]["page"] in pages and isinstance(v, int) and not b["status"][i][j]:
                pool.append((code, dept, i, j, v))
decoys = []
for code, dept, i, j, v in rng.sample(pool, 60):
    bx = make_box(code, dept, i, j)
    if bx is not None and len(decoys) < 24:
        decoys.append((f"{code}|{dept}|{i}|{j}", v, bx))
items = [(k, None, B[k]) for k in targets] + decoys
rng.shuffle(items)
ims, key = {}, {}
for n, (k, v, bx) in enumerate(items, 1):
    p, x0, y0, x1, y1, _ = bx
    if p not in ims:
        ims[p] = Image.open(f"ocr/mh/png/p{p:03d}.png").convert("RGB")
    im = ims[p]
    W, H = im.size
    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
    X0, X1, Y0, Y1 = xc - 0.06, xc + 0.06, yc - 0.017, yc + 0.017
    c = im.crop((int(X0 * W), int(Y0 * H), int(X1 * W), int(Y1 * H)))
    s = 660 / c.size[0]
    c = c.resize((660, int(c.size[1] * s)), Image.LANCZOS)
    ImageDraw.Draw(c).rectangle([(x0 - X0) * W * s, (y0 - Y0) * H * s, (x1 - X0) * W * s, (y1 - Y0) * H * s],
                                outline=(220, 0, 0), width=2)
    cid = f"T{n:03d}"
    c.save(f"tilt_read/{cid}.png")
    key[cid] = {"key": k, "decoy_value": v}
json.dump(key, open("tilt/blind_key.json", "w"), ensure_ascii=False, indent=1)
print(len(targets), "targets,", len(decoys), "decoys")
