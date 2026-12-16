"""New boxes for the doubtful cells: a line per printed row through its label (left side) and its printed numbers,
page tilt model as fallback; one row tall. Writes tilt/boxes.json {cell key: [page or image, x0, y0, x1, y1, how]}.
Run from the scratch folder."""
import json
import re
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, "ocr")
from export_cells import cell_box  # noqa: E402

a = json.load(open("ocr/muni_a1_r3.json"))
raw = {(c, b["dept"]): b["munis"] for c, t in json.load(open("ocr/muni_raw.json")).items() for b in t["blocks"]}
NUM = re.compile(r"^[0-9][0-9,.]*$")


def words(path):
    out = []
    for ln in open(path):
        x, y, w, h, t = ln.rstrip("\n").split("\t", 4)
        out.append((float(x), float(y), float(w), float(h), t))
    return out


def row_line(W, lx, ly, s0, span=0.008):
    """Tilt search: the slope (within s0 +/- span) that lines up the most of this row's printed numbers,
    then a least-squares refit on those numbers. Returns (s, c, n, nums) with y = c + s*(x - lx)."""
    nums = [(x + w, y + h / 2) for x, y, w, h, t in W if NUM.match(t) and x > lx + 0.05]
    if not nums:
        return s0, ly, 0, nums
    xs = np.array([n[0] for n in nums]) - lx
    ys = np.array([n[1] for n in nums])
    best = None
    for s in np.arange(s0 - span, s0 + span + 1e-9, 0.0002):
        hit = np.abs(ys - (ly + s * xs)) < 0.0022
        score = (int(hit.sum()), -abs(s - s0))
        if best is None or score > best[0]:
            best = (score, s, hit)
    (_, s, hit) = best
    c = ly
    if hit.sum() >= 3:
        s, c = np.polyfit(np.r_[0.0, xs[hit]], np.r_[ly, ys[hit]], 1)
    return float(s), float(c), int(hit.sum()), nums


def page_model(W):
    """Tilt as a linear function of height, from every label row on the page."""
    labs = [(x, y + h / 2) for x, y, w, h, t in W if x < 0.2 and not NUM.match(t)]
    rows = []
    for lx, ly in labs:
        s, c, n, _ = row_line(W, lx, ly, 0.0, span=0.03)
        if n >= 5:
            rows.append((ly, s))
    if len(rows) < 5:
        return lambda y: 0.0
    k = np.polyfit([r[0] for r in rows], [r[1] for r in rows], 1)
    return lambda y: float(np.polyval(k, y))


def find_label(W, m):
    """The OCR word that is this row's label: same text, nearest the pipeline's row height."""
    cands = [(x, y + h / 2) for x, y, w, h, t in W if t.strip() == m["label"].strip() and x < 0.25]
    if not cands:
        return None
    return min(cands, key=lambda c: abs(c[1] - m["yc"]))


IMS = {}


def runs(prof, thr, gap):
    """[start, end) runs where prof > thr, merging gaps of at most `gap`."""
    out, st, last = [], None, -10**9
    for n, v in enumerate(prof):
        if v > thr:
            if st is not None and n - last > gap:
                out.append((st, last + 1))
                st = None
            if st is None:
                st = n
            last = n
    if st is not None:
        out.append((st, last + 1))
    return out


def blob(p, x0, xr, yc, half, xmin):
    """Tight box on the printed number in this row band whose right edge is nearest the column edge xr."""
    if p not in IMS:
        IMS[p] = np.asarray(Image.open(f"ocr/mh/png/p{p:03d}.png").convert("L")) < 140
    a = IMS[p]
    H, W = a.shape
    ya, yb = int((yc - half) * H), int((yc + half) * H)
    xa, xb = int((xr - 0.06) * W), int((xr + 0.02) * W)
    bl = runs(a[ya:yb, xa:xb].sum(0), 0, int(0.005 * W))
    bl = [r for r in bl if r[1] - r[0] > 2]
    if not bl:
        return [x0, yc - half, xr + 0.004, yc + half]
    b0, b1 = min(bl, key=lambda r: abs(xa + r[1] - xr * W))
    if abs(xa + b1 - xr * W) > 0.015 * W:
        return [x0, yc - half, xr + 0.004, yc + half]
    return [max((xa + b0) / W - 0.004, xmin), yc - half, (xa + b1) / W + 0.004, yc + half]


models, pages = {}, {}


def make_box(code, dept, i, j):
    """Per-row tilt box for one cell: [page, x0, y0, x1, y1, how] or None."""
    m = raw[(code, dept)][i]
    p = m["page"]
    if p not in pages:
        pages[p] = words(f"ocr/mh/t2/p{p:03d}.tsv")
        models[p] = page_model(pages[p])
    W = pages[p]
    lab = find_label(W, m)
    old = cell_box(m, j)
    xr = m["cols"][j]
    if lab is None:
        return None
    lx, ly = lab
    s, c, n, nums = row_line(W, lx, ly, models[p](ly))
    how = "row fit"
    if n < 3:
        s, c, how = models[p](ly), ly, "page model"
    near = [xx for xx, yy in nums if abs(xx - xr) < 0.012 and abs(yy - (c + s * (xx - lx))) < 0.004]
    if near:
        xr = min(near, key=lambda xx: abs(xx - xr))
    x0 = max(old[0], xr - 0.05)
    yc = c + s * ((x0 + xr) / 2 - lx)
    return [p, *blob(p, x0, xr, yc, 0.0048, old[0]), how]


if __name__ == "__main__":
    targets = sorted(k for k, c in a.items()
                     if c["status"] == "dudoso" and not (c.get("nota") or "").startswith("página 89"))
    out, stats = {}, {"row fit": 0, "page model": 0, "no label": 0}
    for k in targets:
        code, dept, i, j = k.split("|")
        bx = make_box(code, dept, int(i), int(j))
        stats["no label" if bx is None else bx[5]] += 1
        if bx is not None:
            out[k] = bx
    json.dump(out, open("tilt/boxes.json", "w"))
    print(len(targets), stats)
