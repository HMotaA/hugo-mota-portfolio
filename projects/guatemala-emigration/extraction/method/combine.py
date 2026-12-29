"""Run muni parsing on every (source, parser) variant and keep, per table and department, the best block."""
import json, sys
sys.path.insert(0, ".")
import grid, muni
VARIANTS = [("t2", 0), ("t2", 3), ("tm", 0), ("tm", 3)]
def score(code, b, ncol):
    ok = 0
    for j in range(ncol):
        if j in muni.AVG.get(code, []): continue
        vals = [m["cells"][j] for m in b["munis"]]
        ok += all(v is not None for v in vals) and sum(vals) == b["ref"][j]
    nones = sum(c is None for m in b["munis"] for c in m["cells"])
    return (ok, -nones)
best = {}
for src, w in VARIANTS:
    muni.SRC = src; grid.CLASH_W = w
    for code in muni.PAGES:
        res = muni.run(code)
        for b in res["blocks"]:
            sc = score(code, b, res["ncol"])
            k = (code, b["dept"])
            if k not in best or sc > best[k][0]:
                best[k] = (sc, b, res["ncol"], f"{src}/{w}")
out = {}
for code in muni.PAGES:
    ncol = len(muni.dept_rows(code)[0]) - 1
    deps = [d[0] for d in muni.dept_rows(code)]
    blocks = [best[(code, d)][1] for d in deps if (code, d) in best]
    ok = sum(best[(code, d)][0][0] for d in deps if (code, d) in best)
    nm = sum(len(b["munis"]) for b in blocks)
    print(f"{code:4} depts {len(blocks):2}/22 munis {nm:3} col-checks ok {ok:3}")
    out[code] = dict(code=code, ncol=ncol, found=len(blocks), notes=[], blocks=[dict(b, munis=[dict(label=m['label'], cells=m['cells'], yc=m['yc'], page=m['page'], slope=m['slope'], cols=m['cols']) for m in b['munis']], variant=best[(code, b['dept'])][3]) for b in blocks])
json.dump(out, open("muni_raw.json", "w"), ensure_ascii=False)
