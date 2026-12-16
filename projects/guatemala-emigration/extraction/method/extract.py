"""Extract the department page of each annex table with three OCR reads per cell and a column-sum check.

Reads: lo = full page at scale 2.2, hi = full page at scale 4.4, crop = the single cell cropped from hi.
A column is 'verified' when the 22 departments sum exactly to Total País.
"""
import itertools
import json
import re
import subprocess
import sys
from collections import Counter

sys.path.insert(0, ".")
import grid  # noqa: E402
from check_dept import PAGES  # noqa: E402

grid.NUM = re.compile(r"^-?[\d.,]+[|•]?$")
DEPTS = ["Guatemala", "El Progreso", "Sacatepéquez", "Chimaltenango", "Escuintla", "Santa Rosa",
         "Sololá", "Totonicapán", "Quetzaltenango", "Suchitepéquez", "Retalhuleu", "San Marcos",
         "Huehuetenango", "Quiché", "Baja Verapaz", "Alta Verapaz", "Petén", "Izabal", "Zacapa",
         "Chiquimula", "Jalapa", "Jutiapa"]


def parse(path):
    cols, rows, slope = grid.table(path, y0=0.0 if "p139" in path else 0.12, y1=1.0 if "p139" in path else 0.95)
    i = [n for n, r in enumerate(rows) if r["label"].lower().startswith("total")]
    rows = rows[i[0]:i[0] + 23] if i else []
    return cols, rows, slope


def to_num(t):
    t = t.strip().replace(" ", "")
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+|-?\d+", t):
        return int(t.replace(",", ""))
    if re.fullmatch(r"-?\d+\.\d{2}", t):
        return float(t)
    return None


def crop_read(png, boxes):
    inp = "\n".join(f"{k} {' '.join(f'{v:.4f}' for v in b)}" for k, b in boxes.items())
    out = subprocess.run(["./cellocr", png], input=inp, capture_output=True, text=True).stdout
    res = {}
    for ln in out.splitlines():
        k, _, t = ln.partition("\t")
        res[k] = to_num(t)
    return res


def extract(code, page):
    hcols, hrows, slope = parse(f"hi/txt/p{page:03d}.tsv")
    _, lrows, _ = parse(f"txt/p{page:03d}.tsv")
    if len(hrows) != 23:
        return dict(code=code, page=page, status=f"rows found: {len(hrows)} of 23")
    ncol = len(hcols)
    lo = [r["cells"] if len(lrows) == 23 and len(r["cells"]) == ncol else [None] * ncol
          for r in (lrows if len(lrows) == 23 else [None] * 23) for _ in [0]] \
        if len(lrows) == 23 else [[None] * ncol] * 23
    hi = [r["cells"] for r in hrows]
    left = [hcols[0] - 0.07] + hcols[:-1]
    boxes = {}
    for i, r in enumerate(hrows):
        for j in range(ncol):
            xc = (left[j] + hcols[j]) / 2
            yc = r["yc"] + slope * xc
            boxes[f"{i}_{j}"] = (left[j] + 0.004, yc - 0.0075, hcols[j] + 0.006, yc + 0.0075)
    crop = crop_read(f"hi/png/p{page:03d}.png", boxes)
    table, colstat = [], []
    for j in range(ncol):
        cand = [[v for v in (lo[i][j], hi[i][j], crop.get(f"{i}_{j}")) if v is not None] for i in range(23)]
        pick = [Counter(c).most_common(1)[0][0] if c else None for c in cand]
        status = "averages: not checkable by sum"
        if all(isinstance(v, int) for v in pick):
            status = "verified" if sum(pick[1:]) == pick[0] else "sum fails"
            if status == "sum fails":
                amb = [i for i in range(23) if len(set(cand[i])) > 1]
                if 0 < len(amb) <= 6:
                    for combo in itertools.product(*[sorted(set(cand[i])) for i in amb]):
                        trial = list(pick)
                        for i, v in zip(amb, combo):
                            trial[i] = v
                        if sum(trial[1:]) == trial[0]:
                            pick, status = trial, "verified (resolved disagreement)"
                            break
        elif any(v is None for v in pick):
            status = f"missing {sum(v is None for v in pick)} cell(s)"
        agree = sum(len(set(c)) == 1 and len(c) >= 2 for c in cand)
        colstat.append(dict(col=j, status=status, cells_where_reads_agree=agree))
        table.append(pick)
    return dict(code=code, page=page, ncol=ncol, cols=colstat,
                rows=[[DEPTS[i - 1] if i else "Total País"] + [table[j][i] for j in range(ncol)] for i in range(23)])


if __name__ == "__main__":
    out = [extract(k, p) for k, p in PAGES.items()]
    json.dump(out, open("dept_tables.json", "w"), ensure_ascii=False, indent=1)
    for t in out:
        if "cols" not in t:
            print(t["code"], t["status"])
            continue
        st = Counter(c["status"].split(" (")[0] for c in t["cols"])
        print(f"{t['code']:4} p{t['page']} {dict(st)}")
