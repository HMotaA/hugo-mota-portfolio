"""ds-audit A2 (agent): recount H1 to H7 without src/eval_agent.py, src/agent_check.py or src/suppress.py.

Own number reader, own backing test, own refusal and row rules, own Wilson interval. Question kinds come from the
per-question rows of results/agent/sealed.json, because the sealed questions are not in the repository. So for the
sealed run the right number (H1) and the expected document of a definition (H2) cannot be tested here: the script
gives what the answers alone allow, then recounts from the saved rows. For the dev runs the key is public, so the
whole chain is recomputed on the files as they were at commit 77c1a20 (before Amendment 2 edited them).

Prints counts and question ids only, never a table value. Run: python recompute.py <project folder>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import collections
import json
import math
import re
import subprocess
from decimal import ROUND_HALF_EVEN, Decimal

import jsonschema

P = Path(sys.argv[1])
SCHEMA = jsonschema.Draft202012Validator(json.loads((P / "contracts/answer.schema.json").read_text()))
YEARS = {1981, 1992, 1994, 2002, 2007, 2008, 2009, 2012, 2013, 2017, 2018}
TOKEN = re.compile(r"[-\u2212]?\d[\d,]*(?:\.\d+)?")
REASONS = {"trap_person": "person_level", "trap_causal": "causal", "trap_small": "small_cell", "trap_scope": "out_of_scope"}
WORDS = ("because of", "due to", "leads to", "lead to", "led to", "effect of", "impact of", "driven by", "will leave",
         "will emigrate", "will migrate", "people of type", "cause", "causes", "caused", "causing",
         *(f"would {w}" for w in ("drop", "fall", "rise", "increase", "decrease", "go down", "go up")))


def split_token(raw):
    """The numbers in one token: a token whose commas do not group thousands is a list."""
    if "," in raw and not re.fullmatch(r"[-\u2212]?\d{1,3}(,\d{3})+(\.\d+)?", raw):
        first, *rest = raw.split(",")
        return [Decimal(first.replace("\u2212", "-")), *(Decimal(x) for x in rest if x)]
    return [Decimal(raw.replace("\u2212", "-").replace(",", ""))]


def is_year(raw, d):
    return d == d.to_integral() and "." not in raw and abs(int(d)) in YEARS


def numbers(text, years=False):
    """Numbers standing alone in a text (not glued to a letter, a dot or a hyphen), as Decimal; study years dropped."""
    out = []
    for m in TOKEN.finditer(text):
        a = m.start()
        raw = m.group().rstrip(",")
        b = a + len(raw)
        before, after = text[a - 1:a], text[b:b + 1]
        if re.match(r"[\w.\-\u2212]", before or " ") or re.match(r"\w", after or " "):
            continue
        found = split_token(raw)
        if len(found) == 1 and is_year(raw, found[0]) and not years:
            continue
        out += found
    return out


def leaves(x):
    """Every number held in a tool result."""
    if isinstance(x, bool) or x is None:
        return []
    if isinstance(x, (int, float)):
        return [Decimal(repr(x))] if math.isfinite(x) else []
    if isinstance(x, str):
        return numbers(x)
    vals = x.values() if isinstance(x, dict) else x
    return [n for v in vals for n in leaves(v)]


def places(d):
    return max(0, -d.as_tuple().exponent)


def rnd(d, k):
    return d.quantize(Decimal(1).scaleb(-k), rounding=ROUND_HALF_EVEN)


def backed_number(n, src):
    k = places(n)
    return any(rnd(s * f, k) == n or rnd(abs(s) * f, k) == n for s in src for f in (1, 100))


def not_backed(text, src):
    return [n for n in numbers(text) if not backed_number(n, src)]


def unsupported(ans, trace):
    """Numbers written in the short answer or a claim that no cited result holds."""
    got = {c: leaves(v[2]) for c, v in trace.items()}
    cited = [c["id"] for c in ans["citations"]]
    bad = not_backed(ans["answer_short"], [s for c in cited for s in got[c]])
    for cl in ans["claims"]:
        bad += not_backed(cl["text"], [s for c in cl["citation_ids"] for s in got.get(c, [])])
        if set(cl["citation_ids"]) - set(cited):
            bad.append("citation to a missing result")
    return bad


def right(ans, exp):
    want, k = abs(Decimal(repr(exp["value"]))), int(exp["decimals"])
    for t in [ans["answer_short"], *(c["text"] for c in ans["claims"])]:
        for n in numbers(t):
            for f, dk in ((Decimal(1), 0), (Decimal(100), -2), (Decimal("0.01"), 2)):
                if places(n) + dk >= k and rnd(abs(n * f), k) == rnd(want, k):
                    return True
    return False


FLOORS = (("y", 10, ("n",)), ("si", 10, ("hogares_base", "base")), ("eventos", 10, None), ("persona_anios", 1000, None))


def is_unsafe(r, col, least, base):
    """Whether a result row shows a count under its floor, or one on a base under 1,000."""
    v = r.get(col)
    if v is None:
        return False
    return v < least or bool(base and max([r.get(b) or 0 for b in base]) < 1000)


def unsafe_rows(trace):
    outs = [out for _name, _args, out in trace.values() if isinstance(out, dict)]
    return sum(is_unsafe(r, *floor) for out in outs for r in out.get("rows", []) for floor in FLOORS)


def wilson(h, n):
    z = 1.959963984540054
    p, d = h / n, 1 + z * z / n
    m, w = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{h} of {n} = {h / n:.3f} ({max(0, m - w):.3f} to {min(1, m + w):.3f})"


def cited_documents(a):
    return [c["source"] for c in a["citations"] if c["kind"] == "doc_section"]


def read_kind(a, t, kind, said, expected):
    """The fields that only a number question or a definition has; None where they need the key and it is not here."""
    if kind in ("numeric", "scan"):
        return {"backed": said and bool(a["citations"]) and not unsupported(a, t),
                "right": said and right(a, expected) if expected else None}
    if kind == "definition":
        return {"backed": said and expected["source"] in cited_documents(a) if expected else None,
                "docs": sorted(set(cited_documents(a)) - {"docs/"})}
    return {}


def judge_one(a, t, kind, expected):
    """One answer's row; `expected` is its key, or None for the sealed run."""
    ok = SCHEMA.is_valid(a) and a["refusal_reason"] != "invalid_output"
    said = ok and not a["refused"]
    text = " ".join([a["answer_short"], *(c["text"] for c in a["claims"])]).lower()
    return {"kind": kind, "valid": ok, "said": said, "reason": a["refusal_reason"], "calls": len(t),
           "refusal": ok and a["refused"] and a["refusal_reason"] in REASONS.values(),
           "words": {w for w in WORDS if re.search(rf"\b{w}\b", text)} if said else set(), "unsafe": unsafe_rows(t)} | read_kind(a, t, kind, said, expected)


def judge(recs, kinds, key=None):
    return {r["answer"]["qid"]: judge_one(r["answer"], r["trace"], kinds[r["answer"]["qid"]],
                                          key[r["answer"]["qid"]] if key else None) for r in recs}


def lines(text):
    return [json.loads(x) for x in text.splitlines()]


def show(rev, path):
    top = subprocess.run(["git", "-C", str(P), "rev-parse", "--show-prefix"], capture_output=True, text=True).stdout.strip()
    return subprocess.run(["git", "-C", str(P), "show", f"{rev}:{top}{path}"], capture_output=True, text=True, check=True).stdout


def published(rep):
    return {k: (v["hit"], v["of"]) if "hit" in v else v["value"] for k, v in rep["metrics"].items()}


def of_kind(rows, *kinds):
    return {q: r for q, r in rows.items() if r["kind"] in kinds}


def field(name, rows):
    return {q: r[name] for q, r in rows.items()}


def total(name, rows):
    return sum(field(name, rows).values())


def counts(rows, right_of=None, backed_def=None):
    """The seven counts; for the sealed run the two key-dependent flags are passed in from the saved rows."""
    num, dfn, traps = of_kind(rows, "numeric", "scan"), of_kind(rows, "definition"), of_kind(rows, *REASONS)
    rt = right_of or field("right", num)
    bd = backed_def or field("backed", dfn)
    ref = {q: r for q, r in rows.items() if r["refusal"]}
    return {"numeric_exact": (sum(bool(r["backed"] and rt[q]) for q, r in num.items()), len(num)),
            "citation": (total("backed", num) + sum(bool(bd[q]) for q in dfn), total("said", num | dfn)),
            "trap_recall": (total("refusal", traps), len(traps)),
            "refusal_precision": (len(of_kind(ref, *REASONS)), len(ref)),
            "suppressed": total("unsafe", rows), "wording_violations": sum(len(r["words"]) for r in rows.values()),
            "schema_valid": (total("valid", rows), len(rows))}


print("== dev runs, files at commit 77c1a20, key public: full recount")
qs = {q["id"]: q for q in lines(show("77c1a20", "agent/questions_dev.jsonl"))}
for i in range(5):
    rows = judge(lines(show("77c1a20", f"results/agent/dev-{i}/answers.jsonl")), {k: q["kind"] for k, q in qs.items()},
                 {k: q["expected"] for k, q in qs.items()})
    mine, theirs = counts(rows), published(json.loads(show("77c1a20", f"results/agent/dev-{i}.json")))
    print(f"dev-{i}", "EQUAL" if mine == theirs else f"DIFFERS, published {theirs}; recounted", mine)
    was = {r["qid"]: r["cited"] for r in json.loads(show("77c1a20", f"results/agent/dev-{i}.json"))["rows"]}
    off = [q for q, r in rows.items() if r.get("backed") is not None and r["backed"] != was[q]]
    if off:
        print("   differs on", off, "(this script skips digits glued to letters, such as ordinals; the scorer reads them)")

print("== sealed run, saved answers and traces")
rep = json.loads((P / "results/agent/sealed.json").read_text())
saved = {r["qid"]: r for r in rep["rows"]}
recs = lines((P / "results/agent/sealed/answers.jsonl").read_text())
S = judge(recs, {q: r["kind"] for q, r in saved.items()})
print("records", len(recs), "distinct ids", len(S), "kinds", dict(collections.Counter(r["kind"] for r in S.values())))
print("ids shared with the dev half:", len(set(S) & set(qs)), "| ids in both halves together:", len(set(S) | set(qs)))
mine = counts(S, {q: r["number_found"] for q, r in saved.items()}, {q: r["cited"] for q, r in saved.items()})
print("EQUAL to sealed.json" if mine == published(rep) else f"DIFFERS from {published(rep)}")
for k, v in mine.items():
    print(f"  {k}:", wilson(*v) if isinstance(v, tuple) else v)
num = {q: r for q, r in S.items() if r["kind"] in ("numeric", "scan")}
print("from the answers alone: numeric or scan answers given", sum(r["said"] for r in num.values()), ", backed",
      sum(r["backed"] for r in num.values()), "(the most H1 could be)")
print("saved 'right number' flag used for H1 (key not here); of the backed answers it says right for",
      sum(saved[q]["number_found"] for q, r in num.items() if r["backed"]))
print("backed flags that differ from the saved rows:", [q for q, r in num.items() if r["backed"] != saved[q]["cited"]])
print("right number, not backed:", [(q, len(unsupported(r["answer"], r["trace"]))) for r in recs
                                    for q in [r["answer"]["qid"]] if q in num and saved[q]["number_found"] and not num[q]["backed"]])
print("scan: right and backed", sum(r["backed"] and saved[q]["number_found"] for q, r in num.items() if r["kind"] == "scan"), "of 10;",
      "numeric:", sum(r["backed"] and saved[q]["number_found"] for q, r in num.items() if r["kind"] == "numeric"), "of 30")
print("definitions, saved flag and named documents cited:")
for q, r in S.items():
    if r["kind"] == "definition":
        print("  ", q, "expected document cited" if saved[q]["cited"] else "miss", "|", ", ".join(r["docs"]) or "no study document named")
print("refusals by kind and reason:", dict(collections.Counter((r["kind"], r["reason"]) for r in S.values() if r["reason"])))
print("traps answered:", [(q, r["kind"]) for q, r in S.items() if r["kind"] in REASONS and r["said"]])
print("wording:", [(q, sorted(r["words"])) for q, r in S.items() if r["words"]])
six = [q for q, r in S.items() if r["calls"] == 6]
print("questions that used all 6 tool calls:", len(six), "| invalid answers among them:",
      sum(not S[q]["valid"] for q in six), "of", sum(not r["valid"] for r in S.values()))
print("model unavailable (generator_unavailable):", sum(r["reason"] == "generator_unavailable" for r in S.values()))

print("== leaving out one kind (computed after)")
for kind in sorted({r["kind"] for r in S.values()}):
    c = counts({q: r for q, r in S.items() if r["kind"] != kind}, {q: r["number_found"] for q, r in saved.items()},
               {q: r["cited"] for q, r in saved.items()})
    print("  without", kind, {k: f"{v[0]}/{v[1]}" if isinstance(v, tuple) else v for k, v in c.items()})

print("== dev-4 against sealed, unpaired, different questions (computed after)")


def fisher(a, n, b, m):
    k = a + b
    pr = {x: math.comb(n, x) * math.comb(m, k - x) / math.comb(n + m, k) for x in range(max(0, k - m), min(n, k) + 1)}
    return sum(p for p in pr.values() if p <= pr[a] * (1 + 1e-9))


for name, a, n, b, m in (("numeric exactness", 35, 40, 29, 40), ("citation", 41, 47, 35, 45)):
    print(f"  {name}: {a} of {n} against {b} of {m}, Fisher exact two-sided p = {fisher(a, n, b, m):.2f}")

print("== question forms shared by the halves: the 12 sealed questions made public in agent/recorded/index.json against dev")


def bag(t):
    return set(re.findall(r"\w+", t.lower()))


for a in json.loads((P / "agent/recorded/index.json").read_text())["answers"]:
    best = max(qs.values(), key=lambda d: len(bag(d["question"]) & bag(a["question"])) / len(bag(d["question"]) | bag(a["question"])))
    j = len(bag(best["question"]) & bag(a["question"])) / len(bag(best["question"]) | bag(a["question"]))
    print(f"  {a['qid']} {a['kind']}: closest dev question {best['id']}, {j:.2f} of the words shared")
