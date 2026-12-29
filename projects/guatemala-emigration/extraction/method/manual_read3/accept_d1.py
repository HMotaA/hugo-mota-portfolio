"""Acceptance for the D1 re-box (same A3 rule): readers V, Q = the new v3-box readings, H = Hugo's reading of the
same boxes. Decoy gate 9/10. muni_a1_r6.json -> muni_a1_r7.json, manual2/d1_result.json. Run from the scratch folder."""
import itertools
import json

a = json.load(open("ocr/muni_a1_r6.json"))
ver = {(c, b["dept"]): b for c, t in json.load(open("ocr/muni_verified_r2.json")).items() for b in t["blocks"]}
key = json.load(open("manual2/d1_key.json"))
ans = json.load(open("manual2/d1_hugo_answers.json"))
V = json.load(open("manual2/d1_vision.json"))
Q = {}
for ln in open("manual2/d1_qwen.jsonl"):
    r = json.loads(ln)
    Q.setdefault(r["key"], set())
    if r["value"] is not None:
        Q[r["key"]].add(r["value"])
dec = [(c, v) for c, v in key.items() if v["decoy"]]
right = sum(ans.get(c, "").rstrip("?") == str(v["value"]) for c, v in dec)
print(f"decoys {right}/{len(dec)}", [(c, v["value"], ans.get(c)) for c, v in dec if ans.get(c, "").rstrip("?") != str(v["value"])])
assert right >= 9, "gate failed: readings recorded, nothing accepted"
H = {v["key"]: int(ans[c].rstrip("?")) for c, v in key.items() if not v["decoy"] and ans.get(c, "").rstrip("?").isdigit()}


def one_digit(h, m):
    sh, sm = str(h), str(m)
    return len(sh) == len(sm) and sum(x != y for x, y in zip(sh, sm)) == 1


res, n = {}, 0
for dept in ("Retalhuleu", "Suchitepéquez"):
    b = ver[("D1", dept)]
    ks = [f"D1|{dept}|{i}|4" for i in range(len(b["cells"]))]
    choices, rows = [], []
    for k in ks:
        v = {V[k]} if V.get(k) is not None else set()
        q = Q.get(k, set())
        h = H.get(k)
        o = {x: "V+Q" for x in v & q}
        if h is not None:
            if h in v:
                o.setdefault(h, "V+H")
            if h in q:
                o.setdefault(h, "Q+H")
        ch = [(x, lab, False) for x, lab in sorted(o.items())]
        if h is not None and h not in o and any(one_digit(h, m) for m in v | q):
            ch.append((h, "H, un dígito", True))
        choices.append(ch)
        rows.append((k, sorted(v), sorted(q), h))
    hits = [c for c in itertools.product(*choices) if sum(f for *_, f in c) <= 1
            and sum(x for x, *_ in c) == b["ref"][4]] if all(choices) else []
    ok = len(hits) == 1
    res[f"D1|{dept}|4"] = {"accepted": ok, "ref": b["ref"][4], "n_hits": len(hits),
                           "unbacked": [k for (k, *_), c in zip(rows, choices) if not c]}
    for i, (k, v, q, h) in enumerate(rows):
        c = a[k]
        c.update(V_recaja=v, Q_recaja=q, hugo_recaja=h)
        if ok:
            x, lab, _ = hits[0][i]
            c.update(value=x, readers=lab, status="verificado A1",
                     nota="; ".join(t for t in (c.get("nota"), "recaja de columna D1, A3") if t))
            n += 1
json.dump(a, open("ocr/muni_a1_r7.json", "w"), ensure_ascii=False)
json.dump(res, open("manual2/d1_result.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False), "cells", n)
for k, c in a.items():
    if k.startswith("D1|") and k.endswith("|4") and "V_recaja" in c:
        print(" ", k, "V", c["V_recaja"], "Q", c["Q_recaja"], "H", c["hugo_recaja"], "->", c["value"], c.get("readers"))
