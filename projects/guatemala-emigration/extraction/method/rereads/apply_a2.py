"""Apply the blind re-read (1 column) and amendment A2 (Hugo's readings) to muni_a1_r2.json -> muni_a1_r3.json.
Accepted columns: every cell gets its picked value, the reader pair and a note. Failing targets keep 'dudoso' and
gain their blind re-read and Hugo's reading. Run from the scratch folder."""
import json
import sys

sys.path.insert(0, "ocr")
from accept import solve  # noqa: E402

a = json.load(open("ocr/muni_a1_r2.json"))
ver = {(c, b["dept"]): b for c, t in json.load(open("ocr/muni_verified_r2.json")).items() for b in t["blocks"]}
blind = json.load(open("blind/accept_result.json"))
a2 = json.load(open("blind/a2_result.json"))


def S(v):
    return set(v) if isinstance(v, list) else ({v} if v is not None else set())


def apply(t, extra, note):
    code, dept, ti, j = t.split("|")
    ti, j = int(ti), int(j)
    b = ver[(code, dept)]
    opts = []
    for i in range(len(b["cells"])):
        c = a[f"{code}|{dept}|{i}|{j}"]
        V, Q, E = S(c["V"]), S(c["Q"]), S(c["E"])
        o = {}
        for x in sorted(V & Q):
            o[x] = "V+Q"
        for x in sorted(V & E):
            o.setdefault(x, "V+E")
        for x in sorted(Q & E):
            o.setdefault(x, "Q+E")
        if i == ti:
            o = {extra[0]: extra[1], **{k: v for k, v in o.items() if k != extra[0]}}
        opts.append(o)
    pick = solve(opts, b["ref"][j])
    assert pick, t
    for i, v in enumerate(pick):
        k = f"{code}|{dept}|{i}|{j}"
        c = a[k]
        c.update(value=v, readers=opts[i][v], status="verificado A1",
                 nota="; ".join(x for x in (c.get("nota"), note) if x))
    return len(pick)


n = 0
for t, r in blind.items():
    if r["ok"]:
        n += apply(t, (r["pick"], r["pair"]), "relectura ciega")
for t, r in a2.items():
    if r["accepted"]:
        n += apply(t, (r["value"], r["pair"]), "lectura de Hugo, A2")
    else:
        a[t]["relectura_ciega"] = r["B"]
        a[t]["hugo"] = r["H"]
json.dump(a, open("ocr/muni_a1_r3.json", "w"), ensure_ascii=False)
print("cells newly verified", n)
