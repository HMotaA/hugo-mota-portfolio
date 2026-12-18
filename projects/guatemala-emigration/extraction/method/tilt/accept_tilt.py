"""Acceptance for the per-row tilt re-read (A1 rule unchanged; readers' terms as in the prereg section of
2026-12-08). New Vision/Qwen4 readings replace the old ones of these cells; E, the blind re-read (B) and Hugo (H)
keep their terms. Writes ocr/muni_a1_r4.json and tilt/result.json. Run from the scratch folder."""
import json
import sys

sys.path.insert(0, "ocr")
from accept import solve  # noqa: E402

a = json.load(open("ocr/muni_a1_r3.json"))
ver = {(c, b["dept"]): b for c, t in json.load(open("ocr/muni_verified_r2.json")).items() for b in t["blocks"]}
V1 = json.load(open("tilt/vision.json"))
V89 = json.load(open("tilt/vision_p89.json"))


def qlog(path):
    out = {}
    for ln in open(path):
        r = json.loads(ln)
        out.setdefault(r["key"], set())
        if r["value"] is not None:
            out[r["key"]].add(r["value"])
    return out


Q1 = qlog("tilt/qwen.jsonl")
EYE2 = {}
if len(sys.argv) > 1:  # stage 2: tilt/blind_key.json + the blind reader's answers
    _key = json.load(open("tilt/blind_key.json"))
    for ln in open(sys.argv[1]):
        f = ln.rstrip("\n").split("\t")
        if len(f) >= 2 and f[0] in _key and _key[f[0]]["decoy_value"] is None and f[1].isdigit():
            EYE2[_key[f[0]]["key"]] = int(f[1])
Q89a, Q89b = qlog("tilt/qwen_p89_a3.jsonl"), qlog("tilt/qwen_p89_top.jsonl")


def readers(k, c):
    p89 = (c.get("nota") or "").startswith("página 89")
    if p89:
        V = {v for v in V89.get(k, {}).values() if v is not None}
        Q = Q89a.get(k, set()) | Q89b.get(k, set())
    else:
        V = {V1[k]} if V1.get(k) is not None else set()
        Q = Q1.get(k, set())
    E = c.get("E")
    if E is None and not p89:
        E = EYE2.get(k)  # blind read of the new box fills the eye's role where the eye never read the cell
    B = c.get("relectura_ciega")
    H = c.get("hugo")
    o = {}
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
        if H == E and (not p89 or H == B):
            o.setdefault(H, "E+H")
        if p89 and H == B:
            o.setdefault(H, "B+H")
    return o, sorted(V), sorted(Q)


cols = {}
for k, c in a.items():
    if c["status"] == "dudoso":
        code, dept, i, j = k.split("|")
        cols.setdefault((code, dept, int(j)), []).append(int(i))
res, n_cells = {}, 0
for (code, dept, j), rows in sorted(cols.items()):
    b = ver[(code, dept)]
    assert sorted(rows) == list(range(len(b["cells"]))), (code, dept, j)
    opts, newr = [], []
    for i in range(len(b["cells"])):
        k = f"{code}|{dept}|{i}|{j}"
        o, V, Q = readers(k, a[k])
        opts.append(o)
        newr.append((k, V, Q))
    pick = solve(opts, b["ref"][j])
    res[f"{code}|{dept}|{j}"] = bool(pick)
    for i, (k, V, Q) in enumerate(newr):
        c = a[k]
        c["V_inclinacion"], c["Q_inclinacion"] = V, Q
        if k in EYE2:
            c["ojo_ciego_inclinacion"] = EYE2[k]
        if pick:
            c.update(value=pick[i], readers=opts[i][pick[i]], status="verificado A1",
                     nota="; ".join(x for x in (c.get("nota"), "relectura con inclinación por fila") if x))
            n_cells += 1
json.dump(a, open("ocr/muni_a1_r5.json" if EYE2 else "ocr/muni_a1_r4.json", "w"), ensure_ascii=False)
json.dump(res, open("tilt/result2.json" if EYE2 else "tilt/result.json", "w"), ensure_ascii=False, indent=1)
print(f"columns accepted {sum(res.values())} of {len(res)}; cells {n_cells}")
for k, v in res.items():
    print("  ", "OK  " if v else "fail", k)
