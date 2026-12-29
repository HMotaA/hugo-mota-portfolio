"""Insert the recovered rows into muni_verified/muni_a1 -> muni_verified_r.json, muni_a1_r.json (run from ocr/)."""
import copy
import json
import sys

sys.path[:0] = [".", "../rec"]
from lostrows import rows  # noqa: E402

ver = copy.deepcopy(json.load(open("muni_verified.json")))
a1 = json.load(open("muni_a1.json"))
acc = json.load(open("../rec/rows_a1.json"))
q = {json.loads(x)["key"]: json.loads(x)["value"] for x in open("../rec/qwen_rows.jsonl")}
eye = json.load(open("../rec/eye_rows.json"))
V = json.load(open("../rec/vision.json"))
FIX = {"San José Chacayá Santa Maria Visitación": "San José Chacayá",
       "Nahualá Santa Catarina Ixtahuacán": "Nahualá", "San Antonio Palopó San Lucas Tolimán": "San Antonio Palopó"}   # labels that swallowed a lost row's name
ins = {}
for code, dept, label, after, m in rows():
    ins.setdefault((code, dept), []).append((after, label, m["page"]))
for (code, dept), lst in ins.items():
    b = next(x for x in ver[code]["blocks"] if x["dept"] == dept)
    n = len(b["labels"])
    order = []  # entries: ("old", i) or ("new", label, page)
    for i in range(n):
        order.append(("old", i))
        order += [("new", lab, p) for a, lab, p in lst if a == i]
    old = {k: v for k, v in a1.items() if k.startswith(f"{code}|{dept}|")}
    for k in old:
        del a1[k]
    labels, cells, status, pages = [], [], [], []
    for ni, o in enumerate(order):
        if o[0] == "old":
            i = o[1]
            labels.append(FIX.get(b["labels"][i], b["labels"][i]))
            cells.append(b["cells"][i])
            status.append(b["status"][i])
            pages.append(b["pages"][i])
            src = [f"{code}|{dept}|{i}|{j}" for j in range(len(b["colstat"]))]
        else:
            labels.append(o[1])
            pages.append(o[2])
            cells.append([None] * len(b["colstat"]))
            status.append([""] * len(b["colstat"]))
            src = [f"{code}|{dept}|{o[1]}|{j}" for j in range(len(b["colstat"]))]
        for j, k in enumerate(src):
            r = acc.get(k)
            if r is None or r["readers"] == "suma":
                continue
            if o[0] == "old":
                prev = old.get(k, {})
                vq, vv, ve = prev.get("Q"), prev.get("V", [cells[-1][j]]), prev.get("E")
                if k == f"{code}|{dept}|12|4":
                    vq, ve = q.get(k), eye.get(k)
            else:
                vq, vv, ve = q.get(k), [V[k]] if V[k] is not None else [], eye[f"{code}|{dept}|{o[1]}"][j]
            a1[f"{code}|{dept}|{ni}|{j}"] = {"value": r["value"], "readers": r["readers"], "V": vv, "Q": vq,
                                             "E": ve, "status": r["status"],
                                             "nota": "fila recuperada" if o[0] == "new" else ""}
    b["labels"], b["cells"], b["status"], b["pages"] = labels, cells, status, pages
json.dump(ver, open("muni_verified_r.json", "w"), ensure_ascii=False)
json.dump(a1, open("muni_a1_r.json", "w"), ensure_ascii=False)
print("ok", sum(len(x["labels"]) for t in ver.values() for x in t["blocks"]), "rows")
