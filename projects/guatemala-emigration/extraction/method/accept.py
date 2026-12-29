"""Amendment A1 acceptance for failing municipal columns (docs/prereg-ine2002-readers.md).

Readers: V = Vision OCR (parse, crop, composite reads pooled as ONE reader), Q = Qwen4, E = Claude's eye.
A cell is accepted only if two readers agree on its value; a column is accepted only if every cell is
accepted and the column then sums exactly to the verified department value. Derived values (row identity,
total minus rest) are never counted as a reading.

usage: accept.py stage1 <qwen.jsonl>            -> eye_queue.json (cells for the eye pass + 10% audit)
       accept.py final  <qwen.jsonl> <eye.jsonl> -> muni_a1.json and a summary
"""
import ast
import itertools
import math
import json
import random
import sys

DERIVED = "derivado de identidad de fila"


def load_jsonl(path):
    out = {}
    for line in open(path):
        if line.strip():
            r = json.loads(line)
            out[r["key"]] = r["value"]
    return out


def columns():
    """Yield (code, block, j, cells) for every failing column; cells = list of (key, V set)."""
    v = json.load(open("muni_verified.json"))
    for code, t in v.items():
        for b in t["blocks"]:
            reads = ast.literal_eval(b["reads"]) if isinstance(b["reads"], str) else (b["reads"] or {})
            for j, s in enumerate(b["colstat"]):
                if not s.startswith("falla"):
                    continue
                vals, alts, alts2 = reads[str(j)]
                cells = []
                for i in range(len(b["cells"])):
                    vset = {alts[i], alts2[i]}
                    if b["status"][i][j] != DERIVED:
                        vset.add(vals[i])
                    vset.discard(None)
                    cells.append((f"{code}|{b['dept']}|{i}|{j}", vset))
                yield code, b, j, cells


def backed(vset, q, e):
    """Every value two readers agree on -> the reader pair: {value: 'V+Q' | 'V+E' | 'Q+E'}."""
    out = {}
    if q is not None and q in vset:
        out[q] = "V+Q"
    if e is not None and e in vset:
        out.setdefault(e, "V+E")
    if e is not None and e == q:
        out.setdefault(e, "Q+E")
    return out


def solve(options, target):
    """The unique choice (one backed value per cell) that sums to target, else None."""
    if any(not o for o in options):
        return None
    if math.prod(len(o) for o in options) > 1_000_000:
        return None  # too many combinations to search: column stays failing
    hits = []
    for combo in itertools.product(*[sorted(o) for o in options]):
        if sum(combo) == target:
            hits.append(combo)
            if len(hits) > 1:
                return None
    return hits[0] if hits else None


def stage1(qpath):
    q = load_jsonl(qpath)
    eye, accepted_vq = [], []
    n_cols = n_ok = 0
    for code, b, j, cells in columns():
        n_cols += 1
        opts = [backed(vs, q.get(k), None) for k, vs in cells]
        if solve(opts, b["ref"][j]) is not None:
            n_ok += 1
            accepted_vq += [k for k, _ in cells]
        elif all(opts):
            eye += [k for k, _ in cells]  # every cell agreed, sum still fails: eye reads the whole column
        else:
            eye += [k for (k, _), o in zip(cells, opts) if not o]
    rng = random.Random(2002)
    audit = sorted(rng.sample(accepted_vq, max(1, round(0.1 * len(accepted_vq))))) if accepted_vq else []
    json.dump({"eye": eye, "audit": audit}, open("eye_queue.json", "w"))
    print(f"failing columns {n_cols}; accepted by V+Q {n_ok} ({len(accepted_vq)} cells); "
          f"eye cells {len(eye)}; audit cells {len(audit)}")


def final(qpath, epath):
    q, e = load_jsonl(qpath), load_jsonl(epath)
    queue = json.load(open("eye_queue.json"))
    audit_bad = [k for k in queue["audit"] if k in e and e[k] != q.get(k)]
    if audit_bad:
        print("AUDIT FAILED:", audit_bad, "-> every V+Q acceptance must go to the eye pass")
    out, n_ok, n_fail, how = {}, 0, 0, {}
    for code, b, j, cells in columns():
        opts = [backed(vs, q.get(k), e.get(k)) for k, vs in cells]
        pick = None if audit_bad else solve(opts, b["ref"][j])
        ok = pick is not None
        n_ok += ok
        n_fail += not ok
        for i, ((k, vs), o) in enumerate(zip(cells, opts)):
            pair = o[pick[i]] if ok else ""
            out[k] = {"value": pick[i] if ok else None, "readers": pair,
                      "V": sorted(vs), "Q": q.get(k), "E": e.get(k),
                      "status": "verificado A1" if ok else "dudoso"}
            if ok:
                how[pair] = how.get(pair, 0) + 1
    json.dump(out, open("muni_a1.json", "w"), ensure_ascii=False)
    print(f"columns accepted {n_ok}, still failing {n_fail}; accepted cells by reader pair {how}")


if __name__ == "__main__":
    {"stage1": lambda: stage1(sys.argv[2]), "final": lambda: final(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
