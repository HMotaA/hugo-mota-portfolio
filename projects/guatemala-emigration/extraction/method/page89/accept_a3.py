"""A1 acceptance for A3, page 89 (Izabal, Zacapa, Chiquimula, Jalapa, Jutiapa), read from the owner's screenshot.

Run from rec/a3. Readers: V (vision_a3.json), Q (qwen_a3.jsonl), E (eye_a3.tsv, written first). Rows 0-28 were
also read from a sharper zoomed screenshot (top/); V and Q readings from both images are pooled per reader. Each column of
each department needs one unique combination of two-reader values summing to the verified department value.
Then adds the five blocks to A3 in muni_verified_r.json / muni_a1_r.json -> *_r2.json (in ../../ocr).
"""
import copy
import csv
import json
import sys

sys.path.insert(0, "../../ocr")
from accept import solve  # noqa: E402

DATA = sys.argv[1]
DEPTS = {0: "Izabal", 6: "Zacapa", 17: "Chiquimula", 29: "Jalapa", 37: "Jutiapa"}
V = {k: set(v) for k, v in json.load(open("vision_a3.json")).items()}
Q = {k: set() for k in V}


def load_q(path):
    """Qwen4 log -> {key: value}."""
    return {json.loads(x)["key"]: json.loads(x)["value"] for x in open(path)}


for k, v in load_q("qwen_a3.jsonl").items():
    if v is not None:
        Q[k].add(v)
for k, v in json.load(open("top/vision_a3.json")).items():
    V[k] |= set(v)
for k, v in load_q("top/qwen_a3.jsonl").items():
    if v is not None:
        Q[k].add(v)


def backed(vs, qs, e):
    """Values two readers agree on (V and Q are sets pooled over both images; E is one reading)."""
    out = {v: "V+Q" for v in sorted(vs & qs)}
    if e in vs:
        out.setdefault(e, "V+E")
    if e in qs:
        out.setdefault(e, "Q+E")
    return out
eye = [ln.rstrip("\n").split("\t") for ln in open("eye_a3.tsv")]
ref = {r["departamento"]: [int(v) for v in list(r.values())[1:]]
       for r in csv.DictReader(open(f"{DATA}/cuadro_A3_departamentos.csv"))}
blocks, a1, stats = [], {}, {"ok": 0, "fail": 0, "pairs": {}, "dept_row": [0, 0]}
starts = sorted(DEPTS) + [55]
e_i = 0
for n, r0 in enumerate(starts[:-1]):
    dept = DEPTS[r0]
    rows = list(range(r0 + 1, starts[n + 1]))
    E = eye[e_i:e_i + len(rows)]
    e_i += len(rows)
    assert all(x[0] == dept for x in E), dept
    for j in range(11):  # the department row itself: does each reader match the verified total?
        k = f"{r0}|{j}"
        stats["dept_row"][0] += ref[dept][j] in Q[k] or ref[dept][j] in V[k]
        stats["dept_row"][1] += 1
    cells = [[None] * 11 for _ in rows]
    for j in range(11):
        opts = [backed(V[f"{r}|{j}"], Q[f"{r}|{j}"], int(E[i][2 + j])) for i, r in enumerate(rows)]
        pick = solve(opts, ref[dept][j])
        stats["ok" if pick else "fail"] += 1
        for i, r in enumerate(rows):
            if pick:
                cells[i][j] = pick[i]
                stats["pairs"][opts[i][pick[i]]] = stats["pairs"].get(opts[i][pick[i]], 0) + 1
            a1[(dept, i, j)] = {"value": pick[i] if pick else None, "readers": opts[i][pick[i]] if pick else "",
                                "V": sorted(V[f"{r}|{j}"]), "Q": sorted(Q[f"{r}|{j}"]), "E": int(E[i][2 + j]),
                                "status": "verificado A1" if pick else "dudoso", "nota": "página 89, captura"}
    blocks.append({"dept": dept, "ref": ref[dept], "labels": [x[1] for x in E], "pages": [89] * len(rows),
                   "cells": cells, "status": [[""] * 11 for _ in rows], "colstat": ["falla: página 89 sin OCR"] * 11,
                   "reads": {}})
print(stats)
ver = copy.deepcopy(json.load(open("../../ocr/muni_verified_r.json")))
a1all = json.load(open("../../ocr/muni_a1_r.json"))
ver["A3"]["blocks"] = [b for b in ver["A3"]["blocks"] if b["dept"] not in DEPTS.values()] + blocks
for (dept, i, j), v in a1.items():
    a1all[f"A3|{dept}|{i}|{j}"] = v
json.dump(ver, open("../../ocr/muni_verified_r2.json", "w"), ensure_ascii=False)
json.dump(a1all, open("../../ocr/muni_a1_r2.json", "w"), ensure_ascii=False)
json.dump({f"{d}|{i}|{j}": v for (d, i, j), v in a1.items()}, open("a3_a1.json", "w"), ensure_ascii=False)
