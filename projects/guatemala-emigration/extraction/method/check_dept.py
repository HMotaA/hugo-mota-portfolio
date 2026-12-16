"""Parse the department page of every annex table and test column sums (departments == Total País)."""
import re
import sys

sys.path.insert(0, ".")
import grid  # noqa: E402

grid.NUM = re.compile(r"^-?[\d.,]+[|•]?$")
DIR = sys.argv[1] if len(sys.argv) > 1 else "txt"
PAGES = {"A1": 67, "A2": 75, "A3": 83, "A4": 91, "A5": 99, "A6": 107, "A7": 115, "A8": 123,
         "A9": 131, "A10": 139, "A11": 147, "A12": 155, "B1": 163, "B2": 171, "B3": 179,
         "B4": 187, "C1": 195, "C2": 203, "D1": 211, "D2": 219, "D3": 227, "D4": 235, "D5": 243}


def dept_table(p):
    cols, rows, _ = grid.table(f"{DIR}/p{p:03d}.tsv")
    i = [n for n, r in enumerate(rows) if r["label"].lower().startswith("total")]
    if not i:
        return cols, None, []
    rows = rows[i[0]:]
    return cols, rows[0], rows[1:]


if __name__ == "__main__":
    for k, p in PAGES.items():
        try:
            cols, tot, deps = dept_table(p)
        except FileNotFoundError:
            continue
        if tot is None:
            print(k, p, "no total row")
            continue
        ok = bad = miss = 0
        badcols = []
        for j in range(len(cols)):
            vals = [d["cells"][j] for d in deps]
            m = sum(v is None for v in vals)
            miss += m
            if tot["cells"][j] is None or m:
                continue
            if sum(vals) == tot["cells"][j]:
                ok += 1
            else:
                bad += 1
                badcols.append(j)
        print(f"{k:4} p{p} deps={len(deps):2} cols={len(cols):2} sum_ok={ok:2} "
              f"sum_bad={bad} missing_cells={miss} bad={badcols}")
