"""Desk audit A1 and C1 (2026-12-25): run scripts/m3_score.py phase 1 and scripts/m3_attempt1.py again, in memory.

The answer key is swapped for the file given; nothing is written to the project. All warnings are shown on stderr.
Usage: python -W always rerun.py <project folder> <index.jsonl>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import csv, importlib.util, json, sys, tempfile
P, KEY = Path(sys.argv[1]), Path(sys.argv[2])


def load(name):
    spec = importlib.util.spec_from_file_location(name, P / "scripts" / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


a1 = load("m3_attempt1"); m3 = a1.m3
real = m3.m1.jl
m3.m1.jl = lambda rel: [json.loads(x) for x in KEY.read_text("utf-8").splitlines() if x.strip()] if rel == "data/cells/index.jsonl" else real(rel)
out, rows, dis = m3.phase1(m3.rule_commit())
expl = m3.explanation_rows(out["explain_sample"], dis)
out["D3"] = m3.score_explanations([{"agree": r[3], "invented": bool(r[4])} for r in expl], len(out["explain_sample"]))
out["D3_cause_match"] = sum(r[1] == r[2] for r in expl) / len(expl)
want = (P / "results/desk/run_result.json").read_text("utf-8")
print("run_result.json byte-identical:", json.dumps(out, indent=1) + "\n" == want)
old = json.loads(want)
for k in out:
    if json.loads(json.dumps(out[k])) != old[k]:
        print("  differs:", k, {s: out[k]["by_step"]["claude_blind"] for s in [0]} if isinstance(out[k], dict) and "by_step" in out[k] else out[k])
txt = "".join(json.dumps({"rule_commit": out["rule_commit"], "cell_id": c, "readings": v}) + "\n" for c, v in dis.items())
print("disagreements.jsonl byte-identical:", txt == (P / "data/eval/desk/disagreements.jsonl").read_text("utf-8"))
pub = list(csv.reader((P / "reports/desk/columns.csv").read_text("utf-8").splitlines()))[1:]
print("columns.csv rows equal:", [[str(x) for x in r] for r in rows] == pub, len(pub))
pub = list(csv.reader((P / "reports/desk/explanations.csv").read_text("utf-8").splitlines()))[1:]
print("explanations.csv rows equal:", [[out["rule_commit"], *map(str, r)] for r in expl] == pub, len(pub))
with tempfile.TemporaryDirectory() as d:
    a1.OUT = Path(d) / "x.json"; a1.main()
    print("d3_attempt1.json byte-identical:", a1.OUT.read_bytes() == (P / "results/desk/d3_attempt1.json").read_bytes())
