"""Municipal rows: parse each table's municipal pages, anchor department blocks on the verified
department rows, and check that municipalities sum to their department in every column."""
import csv
import json
import re
import sys

sys.path.insert(0, ".")
import grid  # noqa: E402

grid.NUM = re.compile(r"^-?[\d.,]+[|•]?$")
DEST = "/Users/hm/Documents/Datos Guatemala/Censo Nacional de Poblacion y vivienda 2002/csv"
PAGES = {"A1": 67, "A2": 75, "A3": 83, "A4": 91, "A5": 99, "A6": 107, "A7": 115, "A8": 123,
         "A9": 131, "A10": 139, "A11": 147, "A12": 155, "B1": 163, "B2": 171, "B3": 179,
         "B4": 187, "C1": 195, "C2": 203, "D1": 211, "D2": 219, "D3": 227, "D4": 235, "D5": 243}
SRC = sys.argv[1] if len(sys.argv) > 1 else "tm"
AVG = {"B2": [8, 9], "C1": [0, 1, 2]}


def dept_rows(code):
    with open(f"{DEST}/cuadro_{code}_departamentos.csv") as f:
        r = list(csv.reader(f))
    return [[x[0]] + [float(v) if "." in v else int(v) for v in x[1:]] for x in r[2:]]  # skip header, Total País


def realign(rows, cols, ncol, deps, prev_map):
    """Page with too few columns: map each found column to its true index using a department row on the page."""
    best = None
    for r in rows:
        for d in deps:
            ref = d[1:]
            m, used = {}, set()
            for k, v in enumerate(r["cells"]):
                if v is None:
                    continue
                js = [j for j in range(ncol) if ref[j] == v and j not in used]
                if len(js) == 1:
                    m[k] = js[0]; used.add(js[0])
            if len(m) >= len(cols) - 2 and (best is None or len(m) > len(best)):
                best = m
    mapping = best or prev_map
    if mapping is None:
        return None, None
    # fill unmapped found columns monotonically between mapped neighbours
    full = {}
    for k in range(len(cols)):
        if k in mapping:
            full[k] = mapping[k]
    ks = sorted(full)
    for k in range(len(cols)):
        if k not in full:
            lo = max([x for x in ks if x < k], default=None)
            hi = min([x for x in ks if x > k], default=None)
            jlo = full[lo] if lo is not None else -1
            jhi = full[hi] if hi is not None else ncol
            cand = jlo + (k - (lo if lo is not None else -1))
            if jlo < cand < jhi:
                full[k] = cand
    xs = [None] * ncol
    for k, j in full.items():
        xs[j] = cols[k]
    for j in range(ncol):  # interpolate x for columns never read on this page
        if xs[j] is None:
            left = max([i for i in range(j) if xs[i] is not None], default=None)
            right = min([i for i in range(j + 1, ncol) if xs[i] is not None], default=None)
            if left is not None and right is not None:
                xs[j] = xs[left] + (xs[right] - xs[left]) * (j - left) / (right - left)
            elif left is not None:
                xs[j] = xs[left] + 0.05 * (j - left)
            else:
                xs[j] = xs[right] - 0.05 * (right - j)
    for r in rows:
        new = [None] * ncol
        for k, v in enumerate(r["cells"]):
            if k in full:
                new[full[k]] = v
        r["cells"] = new
    return full, xs


def page_rows(code, page, ncol, ref_cols, deps=None, prev_map=None):
    cols, rows, slope = grid.table(f"mh/{SRC}/p{page:03d}.tsv", y0=0.08, y1=0.97)
    note, mapping = "", None
    if len(cols) != ncol and deps is not None:
        mapping, xs = realign(rows, cols, ncol, deps, prev_map)
        if mapping is None:
            note = f"cols {len(cols)}!={ncol} (no realignment)"
        else:
            note = f"cols {len(cols)}!={ncol} realigned"
            cols = xs
    elif len(cols) != ncol:
        note = f"cols {len(cols)}!={ncol}"
    return [dict(r, page=page, slope=slope, cols=cols) for r in rows], cols, note, mapping


def ref_columns(code):
    p = PAGES[code]
    cols, _, _ = grid.table(f"hi/txt/p{p:03d}.tsv", y0=0.0 if p == 139 else 0.12, y1=1.0 if p == 139 else 0.95)
    return cols


def run(code):
    p0 = PAGES[code]
    deps = dept_rows(code)
    ncol = len(deps[0]) - 1
    allrows, notes = [], []
    refc = None
    prev_map = None
    for page in range(p0 + 1, p0 + 8):
        try:
            rows, cols, note, pm = page_rows(code, page, ncol, refc, deps, prev_map)
            prev_map = pm or prev_map
        except IndexError:
            notes.append(f"p{page} no numbers")
            continue
        if note:
            notes.append(f"p{page} {note}")
        allrows += [r for r in rows if len(r["cells"]) == ncol]
    # anchor department rows: most cells equal to the verified department row
    blocks, cur = [], None
    seen = set()
    for r in allrows:
        best = (0, None)
        for d in deps:
            if d[0] in seen:
                continue
            m = sum(1 for a, b in zip(r["cells"], d[1:]) if a is not None and
                    (a == b or (isinstance(b, float) and abs(a / 100 - b) < 1e-9)))
            if m > best[0]:
                best = (m, d)
        if best[0] >= max(2, (ncol + 1) // 2):
            d = best[1]; seen.add(d[0])
            cur = dict(dept=d[0], ref=d[1:], munis=[])
            blocks.append(cur)
            continue
        if cur is not None:
            cur["munis"].append(r)
    di = len(blocks)
    return dict(code=code, ncol=ncol, blocks=blocks, found=di, notes=notes)


if __name__ == "__main__":
    out = {}
    for code in PAGES:
        res = run(code)
        ok = bad = 0
        for b in res["blocks"]:
            for j in range(res["ncol"]):
                if j in AVG.get(code, []):
                    continue
                vals = [m["cells"][j] for m in b["munis"]]
                if all(v is not None for v in vals) and sum(vals) == b["ref"][j]:
                    ok += 1
                else:
                    bad += 1
        nm = sum(len(b["munis"]) for b in res["blocks"])
        print(f"{code:4} depts {res['found']:2}/22 munis {nm:3} col-checks ok {ok:3} bad {bad:3} {res['notes']}")
        out[code] = res
    json.dump({k: dict(v, blocks=[dict(b, munis=[dict(label=m['label'], cells=m['cells'], yc=m['yc'], page=m['page'],
                                                         slope=m['slope'], cols=m['cols']) for m in b['munis']])
                                    for b in v['blocks']]) for k, v in out.items()},
              open(f"muni_raw_{SRC}.json", "w"), ensure_ascii=False)
