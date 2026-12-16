"""Second repair pass: for still-failing columns, add the values the other parse variants read for the
same row (same department block, same row count) as extra candidates, and solve again under the
unique-best-combination rule."""
import json
import sys

sys.path.insert(0, ".")
import grid  # noqa: E402
import muni  # noqa: E402
from repair import CACHE, box, solve_column  # noqa: E402

VARIANTS = [("t2", 0), ("t2", 3), ("tm", 0), ("tm", 3), ("tt", 0), ("tt", 3)]


def variant_blocks():
    out = {}
    for src, w in VARIANTS:
        muni.SRC = src
        grid.CLASH_W = w
        for code in muni.PAGES:
            if code == "A12":
                continue
            for b in muni.run(code)["blocks"]:
                out.setdefault((code, b["dept"]), []).append(b)
    return out


def main():
    v = json.load(open("muni_verified.json"))
    vb = variant_blocks()
    fixed = still = 0
    for code, t in v.items():
        for b in t["blocks"]:
            n = len(b["labels"])
            others = [o for o in vb.get((code, b["dept"]), []) if len(o["munis"]) == n]
            for j, st in enumerate(b["colstat"]):
                if not st.startswith("falla"):
                    continue
                cands = []
                for i in range(n):
                    c = {}
                    r0 = b["reads"].get(str(j), [[None] * n] * 3)
                    reads = [r0[0][i], r0[1][i], r0[2][i]] + [o["munis"][i]["cells"][j] for o in others]
                    for x in reads:
                        if x is not None:
                            c[x] = c.get(x, 0) + 1
                    cands.append(c)
                # solve with all reads: encode as first/second/third lists of top candidates
                vals = [max(c, key=c.get) if c else None for c in cands]
                alts = [sorted(c, key=c.get)[-2] if len(c) > 1 else None for c in cands]
                alts2 = [sorted(c, key=c.get)[-3] if len(c) > 2 else None for c in cands]
                pick, how = solve_column(vals, alts, b["ref"][j], alts2)
                if pick is None:
                    b["colstat"][j] = f"falla: {how}"
                    still += 1
                    continue
                for i, val in enumerate(pick):
                    b["cells"][i][j] = val
                for i, h in how.items():
                    b["status"][i][j] = h + " (variantes)"
                b["colstat"][j] = "verificado"
                fixed += 1
    json.dump(v, open("muni_verified.json", "w"), ensure_ascii=False)
    print("fixed", fixed, "still failing", still)


if __name__ == "__main__":
    main()
