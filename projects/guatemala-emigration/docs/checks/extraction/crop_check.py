"""ds-audit of M1: do the single-cell crops, not only the readers, account for misses? Descriptive, computed after.
With a second argument, draws the crops both readers missed, for a look by eye (saved as missed_by_both.png).

Usage, from the project folder: python crop_check.py <old index> [<sheet.png>]
Counts how many representative misses of Qwen and Claude the whole-row reader (wider strip) got right.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json


def jl(p):
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]


ix = {r["cell_id"]: r for r in jl(sys.argv[1])}
rd = {n: {r["cell_id"]: r["value"] for r in jl(f"data/eval/reads/{n}/reads.jsonl")} for n in ("qwen", "claude", "row_qwen")}
sheets = {s["sheet"]: s["blind"] for s in jl("data/eval/reads/claude/sheets.jsonl")}
dec = {r["cell_id"]: r["value"] for r in jl("data/eval/reads/claude/decoys.jsonl")}
good = {c for s in jl("data/eval/reads/claude/sheet_cells.jsonl") if sheets[s["sheet"]] and all(dec[d] == ix[d]["value"] for d in s["decoys"]) for c in s["cells"]}
rep = [r["cell_id"] for r in jl("data/eval/representative.jsonl")]
miss = {}
for n, l in (("qwen", "Q"), ("claude", "E")):
    e = [c for c in rep if l not in (ix[c]["lectores"] or "V") and (n == "qwen" or c in good)]
    miss[n] = [c for c in e if rd[n].get(c) != ix[c]["value"]]
    ok = [c for c in miss[n] if rd["row_qwen"].get(c) == ix[c]["value"]]
    fam = {f: (sum(c[0] == f for c in ok), sum(c[0] == f for c in miss[n])) for f in "ABCD"}
    print(f"{n}: {len(miss[n])} misses; the whole-row reader is right on {len(ok)}; by family (right, misses) {fam}")
both = sorted(set(miss["qwen"]) & set(miss["claude"]))
print("missed by both:", len(both), "; whole-row reader right on", sum(rd["row_qwen"].get(c) == ix[c]["value"] for c in both))
if len(sys.argv) > 2:
    from PIL import Image, ImageDraw
    crop = {r["cell_id"]: r["crop"] for r in jl("data/eval/read_list.jsonl")}
    im = Image.new("L", (1200, 34 * 24), 255)
    d = ImageDraw.Draw(im)
    for i, c in enumerate(both[:48]):
        p = Image.open("data/cells/crops/" + crop[c]).convert("L")
        x, y = 600 * (i % 2), 34 * (i // 2)
        im.paste(p.resize((round(p.width * 30 / p.height), 30)), (x, y))
        d.text((x + 230, y + 8), f"key {ix[c]['value']} Q {rd['qwen'][c]} C {rd['claude'][c]} row {rd['row_qwen'][c]} {c[:22]}".encode("ascii", "replace").decode(), fill=0)
    im.save(sys.argv[2])
