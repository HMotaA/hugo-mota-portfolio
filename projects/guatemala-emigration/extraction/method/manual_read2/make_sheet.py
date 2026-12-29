"""Blind reading page for Hugo (round 2): the 197 doubtful cells plus 20 verified decoys (10 on page 89,
10 on pages 205/214/237), boxed with the per-row tilt method, shuffled with Random(2027), ids H001...
Each crop sits beside its own answer box. No values, totals or reader outputs appear on the page.
Writes manual2/key.json (never shown to Hugo) and the HTML page. Run from the scratch folder."""
import base64
import io
import json
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "tilt")

from tilt_boxes_v2 import make_box, raw, row_line, runs, words  # noqa: E402

OUT = sys.argv[1]
P89 = {"Izabal": 0, "Zacapa": 6, "Chiquimula": 17, "Jalapa": 29, "Jutiapa": 37}
a = json.load(open("ocr/muni_a1_r5.json"))
BV2 = json.load(open("tilt/boxes_v2.json"))
rng = random.Random(2027)


def is89(k):
    return (a.get(k, {}).get("nota") or "").startswith("página 89")


g89 = {}
for d in ("rec/a3/top", "rec/a3"):
    g = json.load(open(f"{d}/grid.json"))
    ink = np.asarray(Image.open(f"{d}/p89x2.png").convert("L")) < 140
    g89[d] = (g, json.load(open(f"{d}/boxes.json"))["boxes"], words(f"{d}/vis.tsv"), ink,
              0.45 * float(np.median(np.diff([r["y"] for r in g["rows"]]))))


def p89_box(k):
    """Same per-row tilt box as tilt_p89.py; prefers the zoomed screenshot. (dir, [x0, y0, x1, y1]) or None."""
    _, dept, i, j = k.split("|")
    r = P89[dept] + 1 + int(i)
    for d, (g, B, W, ink, half) in g89.items():
        if r >= len(g["rows"]) or f"{r}|{j}" not in B:
            continue
        H, Wd = ink.shape
        row = g["rows"][r]
        s, c, n, _ = row_line(W, row["x"], row["y"], g["skew"])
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
        return d, box
    return None


imgs = {}


def crop(path, b, dx, dy):
    if path not in imgs:
        imgs[path] = Image.open(path).convert("RGB")
    im = imgs[path]
    W, H = im.size
    xc, yc = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    X0, X1, Y0, Y1 = xc - dx, xc + dx, yc - dy, yc + dy
    W0 = 560
    H0 = int(W0 * (Y1 - Y0) * H / ((X1 - X0) * W))
    c = im.crop((int(X0 * W), int(Y0 * H), int(X1 * W), int(Y1 * H))).resize((W0, H0), Image.LANCZOS)
    sx, sy = W0 / ((X1 - X0) * W), H0 / ((Y1 - Y0) * H)
    ImageDraw.Draw(c).rectangle([(b[0] - X0) * W * sx, (b[1] - Y0) * H * sy, (b[2] - X0) * W * sx,
                                 (b[3] - Y0) * H * sy], outline=(220, 0, 0), width=2)
    return c


def render(k):
    """(image, page number) for a cell key."""
    if k.startswith("A3|") and k.split("|")[1] in P89 and (is89(k) or k not in BV2):
        hit = p89_box(k)
        if hit is None:
            return None
        d, b = hit
        dy = 0.03 if imgs.get(f"{d}/p89x2.png", Image.open(f"{d}/p89x2.png")).size[0] > \
            imgs.get(f"{d}/p89x2.png", Image.open(f"{d}/p89x2.png")).size[1] else 0.02
        return crop(f"{d}/p89x2.png", b, 0.07, dy), 89
    bx = BV2.get(k) or make_box(*k.split("|")[:2], int(k.split("|")[2]), int(k.split("|")[3]))
    if bx is None:
        return None
    p, x0, y0, x1, y1, _ = bx
    return crop(f"ocr/mh/png/p{p:03d}.png", [x0, y0, x1, y1], 0.06, 0.017), p


targets = sorted(k for k, c in a.items() if c["status"] == "dudoso")
d89 = sorted(k for k, c in a.items() if c["status"] == "verificado A1" and is89(k))
dord = sorted(k for k, c in a.items() if c["status"] == "verificado A1" and not is89(k)
              and k.split("|")[:2] in [t.split("|")[:2] for t in targets if not is89(t)])
decoys = []
for pool in (d89, dord):
    got = 0
    for k in rng.sample(pool, len(pool)):
        if got == 10:
            break
        if render(k) is not None:
            decoys.append(k)
            got += 1
items = targets + decoys
rng.shuffle(items)

rows, key = [], {}
for n, k in enumerate(items, 1):
    cid = f"H{n:03d}"
    r = render(k)
    assert r is not None, k
    im, p = r
    buf = io.BytesIO()
    im.save(buf, "PNG")
    code, dept, i, j = k.split("|")
    lab = f"p.{p}, {code} {dept}, row {int(i) + 1}, column {int(j) + 1}"
    key[cid] = {"key": k, "decoy": k in decoys, "value": a[k]["value"] if k in decoys else None}
    rows.append((cid, lab, base64.b64encode(buf.getvalue()).decode()))
json.dump(key, open("manual2/key.json", "w"), ensure_ascii=False, indent=1)

cards = "\n".join(
    f'<div class="row"><div class="id">{cid}<small>{lab}</small></div><img src="data:image/png;base64,{b64}">'
    f'<input id="{cid}" autocomplete="off" inputmode="text" placeholder="number"></div>' for cid, lab, b64 in rows)
html = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Census 2002: blind reading, round 2</title>
<style>
:root{color-scheme:light}body{font:15px/1.4 -apple-system,system-ui,sans-serif;margin:0;background:#f6f5f2;color:#1d1d1b}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #ddd;padding:10px 18px;z-index:2}
header p{margin:4px 0;font-size:13px;color:#555}#count{font-weight:600}
.row{display:grid;grid-template-columns:150px 560px 150px;gap:16px;align-items:center;padding:8px 18px;
border-bottom:1px solid #e4e2dc;background:#fff}.row:nth-child(even){background:#fbfaf8}
.id{font-weight:600}.id small{display:block;font-weight:400;color:#666;font-size:12px}
img{width:560px;display:block;border:1px solid #ddd}
input{font:20px ui-monospace,Menlo,monospace;width:140px;padding:6px 8px;border:2px solid #bbb;border-radius:4px}
input:focus{outline:none;border-color:#b3261e}input.done{border-color:#2e7d32}
button{font:14px inherit;padding:6px 12px;margin-left:8px}
</style></head><body>
<header><strong>Read the number inside the red box.</strong> <span id="count"></span>
<button onclick="copyAll()">Copy all answers</button>
<p>Digits only (1,230 &rarr; 1230). Add ? if unsure. Press Enter or Tab to go to the next one.
Page 89: you may zoom on the original page in your PDF viewer. Answers save in this page as you type.</p></header>
<main>CARDS</main>
<script>
const K='ine2002_round2_hugo',inputs=[...document.querySelectorAll('input')];
const saved=JSON.parse(localStorage.getItem(K)||'{}');
function upd(){const s={};inputs.forEach(i=>{const v=i.value.trim();if(v)s[i.id]=v;i.classList.toggle('done',!!v)});
localStorage.setItem(K,JSON.stringify(s));document.getElementById('count').textContent=
Object.keys(s).length+' of '+inputs.length+' answered';}
inputs.forEach((i,n)=>{i.value=saved[i.id]||'';i.addEventListener('input',upd);
i.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();const nx=inputs[n+1];if(nx){nx.focus();
nx.scrollIntoView({block:'center'})}}})});
function answers(){return inputs.map(i=>i.id+'\\t'+i.value.trim()).join('\\n')}
function copyAll(){navigator.clipboard.writeText(answers())}
upd();
</script></body></html>""".replace("CARDS", cards)
open(OUT, "w").write(html)
print(len(targets), "targets,", len(decoys), "decoys,", len(items), "cells")
