"""Re-box round for D1 `poblacion_colectivos` (column index 4) in Retalhuleu and Suchitepéquez, page 214: the 29
doubtful cells boxed with tilt_boxes_v3 (a box takes only a number ending at or left of its column edge), plus 10
verified decoys from D1 on page 214 (columns 3-6, at least 4 in column 4), shuffled with Random(2028), ids D01-D39.
Writes manual2/d1_boxes.json (targets, for the machine readers), manual2/d1_key.json and the HTML page.
Run from the scratch folder: python3 manual2/make_sheet_d1.py <out.html>"""
import base64
import io
import json
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, "manual2")
sys.path.insert(0, "tilt")
from tilt_boxes_v3 import make_box, raw  # noqa: E402

OUT = sys.argv[1]
a = json.load(open("ocr/muni_a1_r6.json"))
ver = {(c, b["dept"]): b for c, t in json.load(open("ocr/muni_verified_r2.json")).items() for b in t["blocks"]}
rng = random.Random(2028)
targets = sorted((k for k, c in a.items() if c["status"] == "dudoso" and k.startswith("D1|")),
                 key=lambda k: (k.split("|")[1], int(k.split("|")[2])))
assert len(targets) == 29 and all(k.split("|")[3] == "4" for k in targets), targets
pool4, pool = [], []
for (code, dept), b in ver.items():
    if code != "D1" or len(raw.get((code, dept), [])) != len(b["cells"]):
        continue
    for j in (3, 4, 5, 6):
        if b["colstat"][j] != "verificado":
            continue
        for i in range(len(b["cells"])):
            v = b["cells"][i][j]
            if raw[(code, dept)][i]["page"] == 214 and isinstance(v, int) and not b["status"][i][j]:
                (pool4 if j == 4 else pool).append((f"{code}|{dept}|{i}|{j}", v))
decoys = []
for src, n in ((pool4, 4), (pool, 6)):
    got = 0
    for k, v in rng.sample(src, len(src)):
        if got == n:
            break
        if make_box(*k.split("|")[:2], int(k.split("|")[2]), int(k.split("|")[3])) is not None:
            decoys.append((k, v))
            got += 1
boxes = {k: make_box(*k.split("|")[:2], int(k.split("|")[2]), int(k.split("|")[3])) for k in targets}
assert all(boxes.values())
json.dump(boxes, open("manual2/d1_boxes.json", "w"), ensure_ascii=False)
items = [(k, None) for k in targets] + decoys
rng.shuffle(items)
im = Image.open("ocr/mh/png/p214.png").convert("RGB")
W, H = im.size
rows, key = [], {}
for n, (k, v) in enumerate(items, 1):
    code, dept, i, j = k.split("|")
    p, x0, y0, x1, y1, _ = boxes.get(k) or make_box(code, dept, int(i), int(j))
    assert p == 214
    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
    X0, X1, Y0, Y1 = xc - 0.06, xc + 0.06, yc - 0.017, yc + 0.017
    W0 = 560
    H0 = int(W0 * (Y1 - Y0) * H / ((X1 - X0) * W))
    c = im.crop((int(X0 * W), int(Y0 * H), int(X1 * W), int(Y1 * H))).resize((W0, H0), Image.LANCZOS)
    sx, sy = W0 / ((X1 - X0) * W), H0 / ((Y1 - Y0) * H)
    ImageDraw.Draw(c).rectangle([(x0 - X0) * W * sx, (y0 - Y0) * H * sy, (x1 - X0) * W * sx, (y1 - Y0) * H * sy],
                                outline=(220, 0, 0), width=2)
    buf = io.BytesIO()
    c.save(buf, "PNG")
    cid = f"D{n:02d}"
    key[cid] = {"key": k, "decoy": v is not None, "value": v}
    rows.append((cid, f"p.214, D1 {dept}, row {int(i) + 1}, column {int(j) + 1}",
                 base64.b64encode(buf.getvalue()).decode()))
json.dump(key, open("manual2/d1_key.json", "w"), ensure_ascii=False, indent=1)
tpl = open("manual2/page_template.html").read()
cards = "\n".join(
    f'<div class="row"><div class="id">{cid}<small>{lab}</small></div><img src="data:image/png;base64,{b64}">'
    f'<input id="{cid}" autocomplete="off" inputmode="text" placeholder="number"></div>' for cid, lab, b64 in rows)
open(OUT, "w").write(tpl.replace("CARDS", cards).replace("ine2002_round2_hugo", "ine2002_d1_rebox_hugo")
                     .replace("blind reading, round 2", "blind reading, D1 re-box"))
print(len(targets), "targets,", len(decoys), "decoys")
