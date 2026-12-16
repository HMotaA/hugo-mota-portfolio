"""Amendment A4 on the 11 failing municipal columns: one cell per column may take its row-identity value (identities
that hold on all 23 verified department rows; every other cell of the identity verified); every other cell of
the column backed by two readers (A1-A3, no one-digit step); accepted only if exactly one full column sums to the
verified department value. muni_a1_r7.json -> muni_a1_r8.json, manual2/a4_result.json.
Run from the scratch folder with the repo path: python3 manual2/apply_a4.py <repo>"""
import csv
import itertools
import json
import math
import sys

REPO = sys.argv[1]
sys.path.insert(0, f"{REPO}/tools/ine2002/method")
from repair import identities  # noqa: E402

D = f"{REPO}/data/ine2002"
a = json.load(open("ocr/muni_a1_r7.json"))
ver = {(c, b["dept"]): b for c, t in json.load(open("ocr/muni_verified_r2.json")).items() for b in t["blocks"]}


def readers(k, c):
    """Two-reader backed values under A1-A3 (as accept_a3.readers, without the one-digit step)."""
    p89 = (c.get("nota") or "").startswith("página 89")
    V, Q = set(c.get("V_inclinacion") or []), set(c.get("Q_inclinacion") or [])
    E = c.get("E")
    if E is None and not p89:
        E = c.get("ojo_ciego_inclinacion")
    B = c.get("relectura_ciega")
    H = c.get("hugo_2", c.get("hugo"))
    o = {x: "V+Q" for x in V & Q}
    if E is not None:
        if E in V:
            o.setdefault(E, "V+E")
        if E in Q:
            o.setdefault(E, "Q+E")
    if p89 and B is not None:
        if B in V:
            o.setdefault(B, "V+B")
        if B in Q:
            o.setdefault(B, "Q+B")
    if H is not None:
        if H in V:
            o.setdefault(H, "V+H")
        if H in Q:
            o.setdefault(H, "Q+H")
        if H == B:
            o.setdefault(H, "B+H")
        if H == E and (not p89 or H == B):
            o.setdefault(H, "E+H")
    return o


cols = {}
for k, c in a.items():
    if c["status"] == "dudoso":
        code, dept, i, j = k.split("|")
        cols.setdefault((code, dept, int(j)), set()).add(int(i))
pub = {}
res, n_cells = {}, 0
for (code, dept, j), rows in sorted(cols.items()):
    if code not in pub:
        pub[code] = [r for r in csv.reader(open(f"{D}/cuadro_{code}_municipios.csv"))][1:]
        pub[code + "_ids"] = identities(code)
    b = ver[(code, dept)]
    prow = [r[3:] for r in pub[code] if r[0] == dept]
    assert len(prow) == len(b["cells"])
    ks = [f"{code}|{dept}|{i}|{j}" for i in range(len(b["cells"]))]
    backed = [readers(k, a[k]) for k in ks]
    derived = {}
    for i, r in enumerate(prow):
        for t, lo, hi in pub[code + "_ids"]:
            members = [t] + list(range(lo, hi + 1))
            if j not in members:
                continue
            others = [m for m in members if m != j]
            if any(r[m] == "" for m in others):
                continue  # another cell of the identity is not verified
            v = {m: int(r[m]) for m in others}
            d = (sum(v[m] for m in range(lo, hi + 1) if m != j) if j == t
                 else v[t] - sum(v[m] for m in range(lo, hi + 1) if m != j))
            if d >= 0:
                derived.setdefault(i, set()).add(d)
    sols = set()
    for i, ds in derived.items():
        if len(ds) != 1:
            continue  # two identities disagree on this cell: unusable
        d = next(iter(ds))
        choices = [[(d, "A4")] if r == i else [(x, lab) for x, lab in backed[r].items()] for r in range(len(ks))]
        if not all(choices) or math.prod(len(c) for c in choices) > 2_000_000:
            continue
        for combo in itertools.product(*choices):
            if sum(x for x, _ in combo) == b["ref"][j]:
                sols.add(combo)
    ok = len({tuple(x for x, _ in s) for s in sols}) == 1 and len(sols) == 1
    res[f"{code}|{dept}|{j}"] = {"accepted": ok, "ref": b["ref"][j], "derivable_cells": len(derived),
                                  "unbacked_cells": sum(1 for o in backed if not o), "solutions": len(sols)}
    if ok:
        combo = next(iter(sols))
        for k, (x, lab) in zip(ks, combo):
            c = a[k]
            if lab == "A4":
                c["lecturas_A4"] = sorted({*(c.get("V_inclinacion") or []), *(c.get("Q_inclinacion") or [])} |
                                          ({c["hugo_2"]} if c.get("hugo_2") is not None else set()))
                res[f"{code}|{dept}|{j}"]["derived"] = [k, x, c["lecturas_A4"]]
                note, readers_lab, st = "valor de la identidad de fila; los lectores leyeron otro", "A4", "verificado A4"
            else:
                note, readers_lab, st = "A4: resto de la columna con dos lectores", lab, "verificado A1"
            c.update(value=x, readers=readers_lab, status=st,
                     nota="; ".join(t for t in (c.get("nota"), note) if t))
            n_cells += 1
json.dump(a, open("ocr/muni_a1_r8.json", "w"), ensure_ascii=False)
json.dump(res, open("manual2/a4_result.json", "w"), ensure_ascii=False, indent=1)
print(f"columns accepted {sum(r['accepted'] for r in res.values())} of {len(res)}; cells {n_cells}")
for k, r in res.items():
    print("  ", "OK  " if r["accepted"] else "fail", k, {x: y for x, y in r.items() if x != "accepted"})
