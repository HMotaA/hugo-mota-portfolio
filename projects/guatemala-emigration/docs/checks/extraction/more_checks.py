"""ds-audit of M1 (extraction): redraw of the sets, corrected cells, compensating errors, seeds, repeats, token cap.

Usage, from the project folder: python more_checks.py <old index> <scratch folder>
The redraw and the seed spread call the project's own code; the compensating-error simulation is written here.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import collections
import csv
import hashlib
import json
import subprocess

import numpy as np

old, scratch = sys.argv[1], Path(sys.argv[2])
E = Path("data/eval")
plain_errors.need(old)


def jl(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# 1. the draw, rerun on the old key
out = scratch / "draw"
subprocess.run([sys.executable, "-B", "-m", "src.eval_sets", "draw", "6a72664", old, "data/eval/hard_set.jsonl", "data/ine2002", str(out)], check=True)
for f in ("page_split.json", "representative.jsonl", "columns_test.jsonl", "columns_validation.jsonl", "decoys.jsonl"):
    print("redraw", f, sha(out / f)[:12], "committed", sha(E / f)[:12], "equal" if sha(out / f) == sha(E / f) else "DIFFERENT")

# 2. the corrected cells and what each reader read
a, b = ({r["cell_id"]: r for r in jl(p)} for p in (old, "data/cells/index.jsonl"))
diff = [c for c in a if a[c]["value"] != b[c]["value"]]
where = {r["cell_id"]: "representative" for r in jl(E / "representative.jsonl")} | {r["cell_id"]: "hard" for r in jl(E / "hard_set.jsonl")}
where |= {c: s for s in ("columns_test", "columns_validation") for k in jl(E / f"{s}.jsonl") for c in k["cell_ids"]}
where |= {r["cell_id"]: "decoy" for r in jl(E / "decoys.jsonl")}
rd = {n: {r["cell_id"]: r["value"] for r in jl(E / f"reads/{n}/reads.jsonl")} for n in ("vision", "qwen", "claude", "row_qwen")}
print("cells that differ between the keys:", len(diff), "; in an M1 set or decoy pool:", sum(c in where for c in diff))
for c in [*[c for c in diff if c in where], "C2|Jutiapa|15|actividad_economica_urbana", "A8|Quiché|5|r11_servicios_comunales_sociales_personales"]:
    print("  ", c, where.get(c), "old", a[c]["value"], "new", b[c]["value"], {n: m.get(c) for n, m in rd.items()}, "| estado:", b[c]["estado"], "| lectores:", a[c]["lectores"])
rev = [r for r in csv.DictReader(x for x in open("reports/extraction/mismatch_review.csv", encoding="utf-8") if x[0] != "#")]
print("review 'truth wrong':", [(r["cell"], r["own_reading"]) for r in rev if r["verdict"] == "truth wrong"])

# 3. compensating errors: own simulation, other seeds, same error model
import re
counts = json.load(open("results/extraction/compensating.json"))["type_counts"]
kinds = [k for k in counts if k not in ("empty", "separator", "other")]
p = np.array([counts[k] for k in kinds], float) / sum(counts[k] for k in kinds)
cols = jl(E / "columns_test.jsonl")


def hit(v, k, g):
    t = str(v)
    if k[:2] == "s:":
        s = [m.start() for m in re.finditer(k[2], t)]
        if not s:
            return None
        i = g.integers(len(s))
        t = t[: s[i]] + k[4] + t[s[i] + 1 :]
    elif k == "dropped digit":
        if len(t) == 1:
            return None
        i = g.integers(len(t))
        t = t[:i] + t[i + 1 :]
    else:
        i = g.integers(len(t) + 1)
        t = t[:i] + str(g.integers(10)) + t[i:]
    return None if int(t) == v else int(t)


for name, key in (("old key", a), ("new key", b)):
    res = []
    for seed in (11, 12, 13):
        g, n, z = np.random.default_rng(seed), 0, 0
        while n < 10000:
            c = cols[g.integers(len(cols))]["cell_ids"]
            two = [key[c[i]]["value"] for i in g.choice(len(c), 2, replace=False)]
            new = []
            for v in two:
                got = None
                for _ in range(20):
                    got = hit(v, kinds[g.choice(len(kinds), p=p)], g)
                    if got is not None:
                        break
                new.append(got)
            if None in new:
                continue
            n += 1
            z += sum(new) == sum(two)
        res.append(100 * z / n)
    print("planted pairs that keep the sum, %,", name, "seeds 11 to 13:", [round(x, 2) for x in res], "published 0.53")

# 4. the project's own page bootstrap with other seeds (H1 upper bound)
sys.path.insert(0, ".")
from src import eval_extraction as ev
rep = [r["cell_id"] for r in jl(E / "representative.jsonl")]
sheets = {s["sheet"]: s for s in jl(E / "reads/claude/sheets.jsonl")}
dec = {r["cell_id"]: r["value"] for r in jl(E / "reads/claude/decoys.jsonl")}
good = {c for s in jl(E / "reads/claude/sheet_cells.jsonl") if sheets[s["sheet"]]["blind"] and all(dec.get(d) == a[d]["value"] for d in s["decoys"]) for c in s["cells"]}
for n, l in (("qwen", "Q"), ("claude", "E"), ("row_qwen", "Q")):
    c = [x for x in rep if l not in (a[x]["lectores"] or "V") and (n != "claude" or x in good)]
    bad = [int(rd[n].get(x) != a[x]["value"]) for x in c]
    ups = []
    for s in (20261213, 1, 2, 3):
        ev.SEED = s
        ups.append(round(100 * float(np.percentile(ev.page_bootstrap([a[x]["page"] for x in c], [bad]), 97.5)), 2))
    print("H1 upper bound %, 2,000 resamples, seeds 20261213, 1, 2, 3:", n, ups)

# 5. repeat sheets of Claude, row-reader token cap, Claude eligibility
same = tot = 0
nb = [ln.split("\t")[:3] for ln in open(E / "reads/claude/repeat/blind_check.tsv", encoding="utf-8") if "\tno" in ln]
print("repeat readers marked not blind:", nb)
for f in sorted((E / "reads/claude/repeat").glob("*.tsv")):
    if f.stem in ("columns_test-080", "blind_check"):
        continue
    first = E / "reads/claude" / sheets[f.stem]["answer"]
    x, y = (dict(ln.split("\t", 1) for ln in q.read_text(encoding="utf-8").splitlines() if ln.strip()) for q in (f, first))
    tot += len(y)
    same += sum(x.get(k) == v for k, v in y.items())
print("Claude repeat crops identical:", same, "of", tot)
u = jl(E / "reads/row_qwen/reads_usage.jsonl")
print("row reader usage row:", {k: v for k, v in u[0].items() if k != "image_sha256"})
rq = jl(E / "reads/row_qwen/reads.jsonl")
print("row reader valid cells:", sum(r["value"] is not None for r in rq), "of", len(rq))
h = jl(E / "hard_set.jsonl")
print("hard set: unsure", sum(r["unsure"] for r in h), "; differs", sum(r["differs"] for r in h), "; excluded reasons", collections.Counter(r["reason"].split(":")[0].split(" as ")[0] for r in jl(E / "hard_set_excluded.jsonl")))
