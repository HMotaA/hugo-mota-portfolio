"""Repair and verify municipal rows.

For each table and department block:
  1. column check: municipalities must sum to the verified department row, column by column;
  2. failing columns get a second read of every cell (crop of the cell alone);
  3. disagreements between reads are resolved only by the combination that makes the column sum;
  4. row identities learned from the verified department table (e.g. hombres + mujeres = total)
     fill single gaps and double-check rows.
Output: muni_verified.json with a status per cell.
"""
import itertools
import json
import re
import subprocess
import sys
import unicodedata

sys.path.insert(0, ".")
from muni import AVG, dept_rows  # noqa: E402


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def to_num(t):
    t = t.strip().replace(" ", "").rstrip("|•")
    if re.fullmatch(r"-?\d{1,3}([,.]\d{3})+|-?\d+", t):
        return int(re.sub(r"[,.]", "", t))
    if re.fullmatch(r"-?\d+\.\d{2}", t):
        return float(t)
    return None


def identities(code):
    """Contiguous-range identities col[t] == sum(col[a..b]) that hold on all 23 verified department rows."""
    import csv
    path = f"/Users/hm/Documents/Datos Guatemala/Censo Nacional de Poblacion y vivienda 2002/csv/cuadro_{code}_departamentos.csv"
    rows = [[float(v) for v in r[1:]] for r in list(csv.reader(open(path)))[1:]]
    n = len(rows[0])
    avg = set(AVG.get(code, []))
    out = []
    for t in range(n):
        for a in range(t + 1, n):
            for b in range(a + 1, n):
                if t in avg or any(k in avg for k in range(a, b + 1)):
                    continue
                if all(abs(r[t] - sum(r[a:b + 1])) < 0.5 for r in rows):
                    out.append((t, a, b))
    # keep only maximal-information ones: drop ranges that are supersets of another identity with same target
    return out


import os
CACHE_FILE = "read_cache.json"
CACHE = json.load(open(CACHE_FILE)) if os.path.exists(CACHE_FILE) else {}


def cached(kind, fn):
    """Wrap a reader so each (kind, page, box) is read only once across runs."""
    def run(jobs):
        res, todo = {}, []
        for k, p, *b in jobs:
            ck = f"{kind}|{p}|" + ",".join(f"{v:.4f}" for v in b)
            if ck in CACHE:
                res[k] = CACHE[ck]
            else:
                todo.append((k, p, *b))
        if todo:
            got = fn(todo)
            for k, p, *b in todo:
                ck = f"{kind}|{p}|" + ",".join(f"{v:.4f}" for v in b)
                CACHE[ck] = got.get(k)
                res[k] = got.get(k)
            json.dump(CACHE, open(CACHE_FILE, "w"))
        return res
    return run


def crop_reads(jobs):
    """jobs: list of (key, page, x0, y0, x1, y1) -> {key: number or None}"""
    res = {}
    bypage = {}
    for k, p, *box in jobs:
        bypage.setdefault(p, []).append((k, box))
    for p, items in bypage.items():
        inp = "\n".join(f"{k} " + " ".join(f"{v:.4f}" for v in b) for k, b in items)
        out = subprocess.run(["./cellocr2", f"mh/png/p{p:03d}.png"], input=inp, capture_output=True, text=True).stdout
        for ln in out.splitlines():
            k, ink, t = (ln.split("\t", 2) + ["", ""])[:3]
            v = to_num(t)
            if v is None and ink.isdigit() and int(ink) < 40:
                v = 0  # no ink in the cell: printed blank, i.e. zero
            res[k] = v
    return res


def composite_reads(jobs):
    """Third read: each cell pasted after a context number ('88,888') on its own line, ~30 lines per image."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 44)
    res, bypage = {}, {}
    for k, p, *b in jobs:
        bypage.setdefault(p, []).append((k, b))
    for p, items in bypage.items():
        im = Image.open(f"mh/png/p{p:03d}.png"); W, H = im.size
        for s in range(0, len(items), 30):
            batch = items[s:s + 30]
            crops = [im.crop((int(b[0]*W), int(b[1]*H), int(b[2]*W), int(b[3]*H))) for _, b in batch]
            cw = max(c.width for c in crops); lh = max(c.height for c in crops) + 40
            comp = Image.new("L", (260 + cw + 60, lh * len(batch) + 40), 255)
            d = ImageDraw.Draw(comp)
            for i, c in enumerate(crops):
                y = 20 + i * lh
                d.text((20, y + (c.height - 44) // 2), "88,888", fill=0, font=font)
                comp.paste(c, (260 + cw - c.width, y))
            comp = comp.resize((comp.width * 2, comp.height * 2))
            comp.save("comp_batch.png")
            out = subprocess.run(["./ocr", "comp_batch.png"], capture_output=True, text=True).stdout
            lines = {}
            for ln in out.splitlines():
                x, y, w, h, t = ln.split("\t", 4)
                i = int((float(y) + float(h) / 2) * comp.height / 2 // lh) if False else int(((float(y) + float(h) / 2) * comp.height / 2 - 20) // lh)
                lines.setdefault(i, []).append((float(x), t))
            for i, (k, _) in enumerate(batch):
                toks = [t for x, t in sorted(lines.get(i, []))]
                txt = " ".join(toks)
                txt = txt.replace("88,888", "", 1).strip()
                res[k] = to_num(txt)
    return res


def box(m, j):
    cols = m["cols"]
    left = cols[j - 1] if j > 0 else cols[0] - 0.06
    xc = (left + cols[j]) / 2
    yc = m["yc"] + m["slope"] * xc
    return (left + 0.006, yc - 0.0048, cols[j] + 0.005, yc + 0.0048)


def solve_column(vals, alts, target, alts2=None):
    """Pick one read per cell so the column sums to target.
    Accept only the unique best-supported combination (support = number of reads agreeing);
    a single unread cell may be derived from the total."""
    alts2 = alts2 or [None] * len(vals)
    votes = []
    for v, a, a2 in zip(vals, alts, alts2):
        c = {}
        for x in (v, a, a2):
            if x is not None:
                c[x] = c.get(x, 0) + 1
        votes.append(c)
    missing = [i for i, c in enumerate(votes) if not c]
    if len(missing) > 1:
        return None, f"{len(missing)} celdas sin lectura"
    amb = [i for i, c in enumerate(votes) if len(c) > 1]
    if len(amb) > 10:
        return None, f"{len(amb)} celdas con lecturas distintas"
    base = [max(c, key=c.get) if c else None for c in votes]
    hits = []
    for combo in itertools.product(*[sorted(votes[i]) for i in amb]):
        trial = list(base)
        for i, v in zip(amb, combo):
            trial[i] = v
        if missing:
            rest = target - sum(x for k, x in enumerate(trial) if k != missing[0])
            if rest < 0:
                continue
            trial[missing[0]] = rest
        elif sum(trial) != target:
            continue
        support = sum(votes[i][trial[i]] for i in amb)
        hits.append((support, trial))
    if not hits:
        return None, "ninguna combinación de lecturas cuadra"
    hits.sort(key=lambda h: -h[0])
    if len(hits) > 1 and hits[0][0] == hits[1][0]:
        return None, f"ambiguo: {len(hits)} combinaciones cuadran"
    trial = hits[0][1]
    how = {i: "resuelto: lectura que cuadra la columna" for i in amb}
    if missing:
        how[missing[0]] = "derivado: total del departamento − resto"
    return trial, how


def main():
    raw = json.load(open("muni_raw.json"))
    out = {}
    for code, t in raw.items():
        ncol = t["ncol"]
        avg = set(AVG.get(code, []))
        ids = identities(code)
        blocks = []
        for bi, b in enumerate(t["blocks"]):
            munis = b["munis"]
            cells = [[c for c in m["cells"]] for m in munis]
            status = [["" for _ in range(ncol)] for _ in munis]
            # 1) single gaps from row identities (exact, from verified department structure)
            for i, row in enumerate(cells):
                for (tt, a, bb) in ids:
                    idx = [tt] + list(range(a, bb + 1))
                    miss = [k for k in idx if row[k] is None]
                    if len(miss) == 1:
                        k = miss[0]
                        parts = sum(row[x] for x in range(a, bb + 1) if x != k and row[x] is not None)
                        row[k] = (row[tt] - parts) if k != tt else parts
                        status[i][k] = "derivado de identidad de fila"
            colstat = []
            reads = {}
            bad = [j for j in range(ncol) if j not in avg and not (
                all(r[j] is not None for r in cells) and sum(r[j] for r in cells) == b["ref"][j])]
            if bad:
                jobs = [(f"{i}_{j}", munis[i]["page"], *box(munis[i], j)) for i in range(len(munis)) for j in bad]
                alt = cached("crop", crop_reads)(jobs)
                alt2 = cached("comp", composite_reads)(jobs)
            for j in range(ncol):
                if j in avg:
                    colstat.append("promedio")
                    continue
                if j not in bad:
                    colstat.append("verificado")
                    continue
                vals = [r[j] for r in cells]
                alts = [alt.get(f"{i}_{j}") for i in range(len(munis))]
                alts2 = [alt2.get(f"{i}_{j}") for i in range(len(munis))]
                pick, how = solve_column(vals, alts, b["ref"][j], alts2)
                if pick is None:
                    colstat.append(f"falla: {how}")
                    reads.setdefault(str(j), [vals, alts, alts2])
                    continue
                for i, v in enumerate(pick):
                    cells[i][j] = v
                for i, h in how.items():
                    status[i][j] = h
                colstat.append("verificado")
            blocks.append(dict(dept=b["dept"], ref=b["ref"], labels=[m["label"] for m in munis],
                               pages=[m["page"] for m in munis], cells=cells, status=status, colstat=colstat,
                               reads=reads))
        out[code] = dict(ncol=ncol, blocks=blocks, identities=ids)
        nb = sum(1 for bl in blocks for s in bl["colstat"] if s == "verificado")
        nf = sum(1 for bl in blocks for s in bl["colstat"] if s.startswith("falla"))
        print(f"{code:4} depts {len(blocks):2}/22 munis {sum(len(bl['labels']) for bl in blocks):3} "
              f"block-columns verified {nb:3} failing {nf:3} identities {len(ids)}")
    json.dump(out, open("muni_verified.json", "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
