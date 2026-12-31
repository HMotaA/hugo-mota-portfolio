"""Desk audit C6, D1, D4, F2 (2026-12-25): accepted columns by table and department, page overlap, label sources.
Run after recompute.py's logic, in DuckDB. Usage: python groups.py <project folder> <old index.jsonl>"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import csv, json, sys
from collections import Counter, defaultdict
P, OLD = Path(sys.argv[1]), Path(sys.argv[2])
idx = {r["cell_id"]: r for r in map(json.loads, OLD.open())}
cols = {(s, f"{c['cuadro']}|{c['departamento']}|{c['variable']}"): c["cell_ids"] for s in ("columns_test", "columns_validation") for c in map(json.loads, (P/f"data/eval/{s}.jsonl").open())}
acc = {(r["set"], r["column"]): r["accepted"] == "True" for r in csv.DictReader((P/"reports/desk/columns.csv").open())}
pages = {s: {idx[c]["page"] for k, v in cols.items() if k[0] == s for c in v} for s in ("columns_test", "columns_validation")}
sp = json.loads((P/"data/eval/page_split.json").read_text()); print("page_split keys", list(sp)[:8])
print("pages per set", {s: len(v) for s, v in pages.items()}, "shared pages", pages["columns_test"] & pages["columns_validation"])
for g, name in ((0, "table"), (1, "department")):
    for s in pages:
        d = defaultdict(lambda: [0, 0])
        for (st, k), a in acc.items():
            if st == s: d[k.split("|")[g]][0] += a; d[k.split("|")[g]][1] += 1
        print(name, s, sorted(((k, f"{a} of {n}") for k, (a, n) in d.items()), key=lambda t: int(t[1].split()[0]) / int(t[1].split()[2])))
for s in pages:
    cs = [c for k, v in cols.items() if k[0] == s and acc[k] for c in v]
    print(s, "accepted cells by lectores of the published label:", Counter(idx[c]["lectores"] or "(empty=V)" for c in cs), "derived labels:", sum("derivado" in idx[c]["estado"] for c in cs))
    n = [len(v) for k, v in cols.items() if k[0] == s and acc[k]]; m = [len(v) for k, v in cols.items() if k[0] == s and not acc[k]]
    print("   mean column length accepted / not:", round(sum(n)/len(n), 1), round(sum(m)/len(m), 1))
allc = {c for v in cols.values() for c in v}
pend = [c for c in allc if c.startswith("C2|") and "actividad_economica" in c]
print("C2 actividad_economica cells in sets:", len(pend), sorted({c.split('|')[1]+'|'+c.split('|')[3] for c in pend}))
