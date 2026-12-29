import re, sys, json
sys.path.insert(0, ".")
import grid
from extract import DEPTS
grid.NUM = re.compile(r"^\(?-?[\d.,]+\)?[|•]?$")
_old = grid.to_int
grid.to_int = lambda t: (-_old(t) if t.strip().startswith("(") and _old(t) is not None else _old(t))
res = {}
for name, p in (("C12", 25), ("C13", 26)):
    best = None
    for src in ("txt", "hi/txt"):
        cols, rows, _ = grid.table(f"{src}/p{p:03d}.tsv", y0=0.3)
        i = [n for n, r in enumerate(rows) if r["label"].startswith("Total")]
        rows = rows[i[0]:i[0] + 23]
        cells = [r["cells"] for r in rows]
        if len(cols) != 8 or len(rows) != 23:
            print(name, src, "cols", len(cols), "rows", len(rows)); continue
        colok = [all(c[j] is not None for c in cells) and sum(c[j] for c in cells[1:]) == cells[0][j] for j in range(8)]
        rowok = [all(c[k] is not None for k in (1,2,3,5,6,7)) and c[1]-c[2]==c[3] and c[5]-c[6]==c[7] for c in cells]
        print(name, src, "columns ok", sum(colok), "/8", "rows ok", sum(rowok), "/23")
        if best is None or sum(colok)+sum(rowok) > best[0]: best = (sum(colok)+sum(rowok), cells, colok, rowok)
    res[name] = dict(rows=[[ "Total" if i == 0 else DEPTS[i-1]] + c for i, c in enumerate(best[1])], colok=best[2], rowok=best[3])
json.dump(res, open("mig.json", "w"), ensure_ascii=False, indent=1)
