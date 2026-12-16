"""Third repair pass: cross-table links.
Learn column pairs (table X col a == table Y col b) that hold on all 23 verified department rows.
For a failing municipal column, if a linked column in another table is verified for the same department
block (same municipality count), take its values as a strong candidate and solve again."""
import csv
import json
import sys

sys.path.insert(0, ".")
from muni import AVG, DEST  # noqa: E402
from repair import solve_column  # noqa: E402


def load(code):
    return [[float(x) for x in r[1:]] for r in list(csv.reader(open(f"{DEST}/cuadro_{code}_departamentos.csv")))[1:]]


def links(codes):
    data = {c: load(c) for c in codes}
    out = {}
    for x in codes:
        for a in range(len(data[x][0])):
            if a in AVG.get(x, []):
                continue
            col = [r[a] for r in data[x]]
            for y in codes:
                if y == x:
                    continue
                for b in range(len(data[y][0])):
                    if b in AVG.get(y, []):
                        continue
                    if all(abs(r[b] - v) < 0.5 for r, v in zip(data[y], col)):
                        out.setdefault((x, a), []).append((y, b))
    return out


def main():
    v = json.load(open("muni_verified.json"))
    codes = [c for c in v if c != "A12"]
    L = links(codes)
    print("links:", sum(len(x) for x in L.values()))
    fixed = still = 0
    for _round in range(3):  # a fix in one table can unlock another
        for code in codes:
            for b in v[code]["blocks"]:
                n = len(b["labels"])
                for j, st in enumerate(b["colstat"]):
                    if not st.startswith("falla"):
                        continue
                    for (y, bb) in L.get((code, j), []):
                        ob = [o for o in v[y]["blocks"] if o["dept"] == b["dept"]]
                        if not ob or len(ob[0]["labels"]) != n or ob[0]["colstat"][bb] != "verificado":
                            continue
                        linked = [r[bb] for r in ob[0]["cells"]]
                        r0 = b.get("reads", {}).get(str(j), [[c[j] for c in b["cells"]], [None] * n, [None] * n])
                        # linked value counts as two votes: it is an independently verified read
                        pick, how = solve_column(linked, linked, b["ref"][j], r0[0])
                        if pick is not None:
                            for i, val in enumerate(pick):
                                if b["cells"][i][j] != val:
                                    b["status"][i][j] = f"tomado de {y} (misma cantidad, verificado)"
                                b["cells"][i][j] = val
                            b["colstat"][j] = "verificado"
                            fixed += 1
                            break
    for code in codes:
        for b in v[code]["blocks"]:
            still += sum(s.startswith("falla") for s in b["colstat"])
    json.dump(v, open("muni_verified.json", "w"), ensure_ascii=False)
    print("fixed", fixed, "still failing", still)


if __name__ == "__main__":
    main()
