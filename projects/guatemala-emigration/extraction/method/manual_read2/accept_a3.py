"""Acceptance under amendment A3 (Hugo's round-2 readings) on muni_a1_r5.json -> muni_a1_r6.json and
manual2/a3_result.json. Readers as in the tilt re-read (V, Q = the per-row tilt readings; E; B = blind re-read;
on ordinary pages the blind read of the tilt box fills E where the eye never read). H = Hugo's round-2 reading
(his A2 reading where he left round 2 blank). Run from the scratch folder: python3 manual2/accept_a3.py"""
import itertools
import json
import math

a = json.load(open("ocr/muni_a1_r5.json"))
ver = {(c, b["dept"]): b for c, t in json.load(open("ocr/muni_verified_r2.json")).items() for b in t["blocks"]}
key = json.load(open("manual2/key.json"))
ans = {**json.load(open("manual2/hugo_answers.json")), **json.load(open("manual2/hugo_answers_late.json"))}
H2 = {}
for cid, v in ans.items():
    if not key[cid]["decoy"]:
        s = v.strip().rstrip("?")
        if s.isdigit():
            H2[key[cid]["key"]] = (int(s), v.strip().endswith("?"))
NO_1D = {("A3", "Chiquimula", 3), ("A3", "Chiquimula", 7), ("A3", "Jalapa", 3)}  # A3 step 2


def one_digit(h, m):
    sh, sm = str(h), str(m)
    return len(sh) == len(sm) and sum(x != y for x, y in zip(sh, sm)) == 1


def readers(k, c):
    p89 = (c.get("nota") or "").startswith("página 89")
    V, Q = set(c.get("V_inclinacion") or []), set(c.get("Q_inclinacion") or [])
    E = c.get("E")
    if E is None and not p89:
        E = c.get("ojo_ciego_inclinacion")
    B = c.get("relectura_ciega")
    H = H2[k][0] if k in H2 else c.get("hugo")
    o, od = {}, {}
    for x in sorted(V & Q):
        o[x] = "V+Q"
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
        if B is not None and H == B and not p89:
            o.setdefault(H, "B+H")
        if p89 and H == B:
            o.setdefault(H, "B+H" if H != E else "E+H")
        if H == E and not p89:
            o.setdefault(H, "E+H")
        if H not in o:
            m = [x for x in V | Q | ({B} if B is not None else set()) if one_digit(H, x)]
            if m:
                od[H] = "H, un dígito"
    return o, od, H


def solve(opts, ods, target, allow_1d):
    """Unique combination summing to target, with at most one one-digit value. (values, flags) or None."""
    choices = []
    for o, od in zip(opts, ods):
        ch = [(v, False) for v in sorted(o)] + ([(v, True) for v in sorted(od)] if allow_1d else [])
        if not ch:
            return None
        choices.append(ch)
    if math.prod(len(c) for c in choices) > 2_000_000:
        return None
    hits = []
    for combo in itertools.product(*choices):
        if sum(f for _, f in combo) <= 1 and sum(v for v, _ in combo) == target:
            hits.append(combo)
            if len(hits) > 1:
                return None
    return hits[0] if hits else None


cols = {}
for k, c in a.items():
    if c["status"] == "dudoso":
        code, dept, i, j = k.split("|")
        cols.setdefault((code, dept, int(j)), []).append(int(i))
res, n_cells = {}, 0
for (code, dept, j), rows in sorted(cols.items()):
    b = ver[(code, dept)]
    assert sorted(rows) == list(range(len(b["cells"]))), (code, dept, j)
    ks = [f"{code}|{dept}|{i}|{j}" for i in range(len(b["cells"]))]
    rr = [readers(k, a[k]) for k in ks]
    pick = solve([r[0] for r in rr], [r[1] for r in rr], b["ref"][j], (code, dept, j) not in NO_1D)
    res[f"{code}|{dept}|{j}"] = {"accepted": bool(pick), "ref": b["ref"][j],
                                  "unbacked_cells": sum(1 for r in rr if not r[0] and not r[1]),
                                  "one_digit": [ks[i] for i, (_, f) in enumerate(pick) if f] if pick else []}
    for i, k in enumerate(ks):
        c = a[k]
        if k in H2:
            c["hugo_2"] = H2[k][0]
        if pick:
            v, f = pick[i]
            c.update(value=v, readers=rr[i][1][v] if f else rr[i][0][v], status="verificado A1",
                     nota="; ".join(x for x in (c.get("nota"), "lectura de Hugo, ronda 2, A3") if x))
            n_cells += 1
json.dump(a, open("ocr/muni_a1_r6.json", "w"), ensure_ascii=False)
json.dump(res, open("manual2/a3_result.json", "w"), ensure_ascii=False, indent=1)
print(f"columns accepted {sum(r['accepted'] for r in res.values())} of {len(res)}; cells {n_cells}")
for k, r in res.items():
    print("  ", "OK  " if r["accepted"] else "fail", k, "unbacked", r["unbacked_cells"], "1-digit", r["one_digit"])
