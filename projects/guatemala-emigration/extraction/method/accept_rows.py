"""A1 acceptance for the three blocks whose rows were lost (A7 Santa Rosa, A4 Baja Verapaz, D1 Sololá).

Recovered rows are inserted; every failing column of those blocks (and D1 Sololá col 4, whose earlier
'total minus rest' fill hid a lost row) must have one unique combination of two-reader values that sums to
the department value. Run from ocr/: python3 ../rec/accept_rows.py -> ../rec/rows_a1.json
"""
import json
import sys

sys.path[:0] = [".", "../rec"]
from accept import backed, columns, load_jsonl, solve  # noqa: E402
from lostrows import rows  # noqa: E402

q = load_jsonl("../qwen_doubtful.jsonl") | load_jsonl("../rec/qwen_rows.jsonl")
e = load_jsonl("../eye_doubtful.jsonl")
eye_rows = json.load(open("../rec/eye_rows.json"))
V = json.load(open("../rec/vision.json"))
ver = json.load(open("muni_verified.json"))
new = {}
for code, dept, label, after, _ in rows():
    new.setdefault((code, dept), []).append((after, label))
fail = {(code, b["dept"], j): cells for code, b, j, cells in columns() if (code, b["dept"]) in new}
out = {}
for (code, dept), ins in new.items():
    b = next(x for x in ver[code]["blocks"] if x["dept"] == dept)
    for j in range(len(b["colstat"])):
        cells = []  # (key, options {value: how})
        if (code, dept, j) in fail:
            for k, vs in fail[(code, dept, j)]:
                cells.append((k, backed(vs, q.get(k), e.get(k))))
        else:  # verified column: keep sum-verified cells, re-read derived ones
            for i, row in enumerate(b["cells"]):
                k = f"{code}|{dept}|{i}|{j}"
                if b["status"][i][j].startswith("derivado"):
                    cells.append((k, backed(set(), q.get(k), eye_rows.get(k))))
                else:
                    cells.append((k, {row[j]: "suma"}))
        for after, label in ins:
            k = f"{code}|{dept}|{label}|{j}"
            vs = {V[k]} - {None}
            cells.append((k, backed(vs, q.get(k), eye_rows[f"{code}|{dept}|{label}"][j])))
        pick = solve([o for _, o in cells], b["ref"][j])
        for n, (k, o) in enumerate(cells):
            out[k] = {"value": pick[n] if pick else None, "readers": o[pick[n]] if pick else "",
                      "options": {str(x): h for x, h in o.items()}, "status": "verificado A1" if pick else "dudoso"}
        print(code, dept, j, "OK" if pick else "FAIL", [k.split("|")[2] for k, o in cells if not o])
json.dump(out, open("../rec/rows_a1.json", "w"), ensure_ascii=False)
