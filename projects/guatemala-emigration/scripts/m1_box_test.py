"""M1 T-102 (judge-written): the box test of scan-to-verified-table section 2.3 on the rebuilt boxes.

A pool of 500 confirmed cells (estado starts with "verificado", a value, a box on a rendered page), drawn with a fixed
seed. For each, the OCR numbers whose centre lies inside the box (merged tiling, data/work/mh/tm) are compared with
the confirmed value: right (exactly that one number), one row off (the confirmed value of the row above or below in
the same column), no number, or wrong. Cells whose box is wrong or one row off are listed for exclusion from crops.

usage: python scripts/m1_box_test.py [data/work]
Writes reports/extraction/box_test.csv and prints one summary line (JSON). Exit 1 when over 2% of boxes are wrong
(wrong plus one row off), the stop rule of T-102.
"""

import csv
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "extraction" / "method"))
import grid  # noqa: E402

SEED = 20261216
POOL_SIZE = 500
MAX_WRONG_SHARE = 0.02
LONG = ROOT / "data" / "ine2002" / "censo2002_municipios_formato_largo.csv"
OUT = ROOT / "reports" / "extraction" / "box_test.csv"


def confirmed_values() -> dict[tuple[str, str, int, str], int]:
    """Return the confirmed value of every verified cell, keyed by table, department, row and variable."""
    out = {}
    with LONG.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["estado"].startswith("verificado") and r["valor"] != "":
                out[(r["cuadro"], r["departamento"], int(r["fila"]), r["variable"])] = int(r["valor"])
    return out


def numbers_in(words: list[dict], box: list[float]) -> list[int]:
    """Return the OCR numbers whose centre lies inside the box, top to bottom."""
    got = [
        w
        for w in words
        if grid.NUM.match(w["t"]) and box[0] <= (w["x"] + w["r"]) / 2 <= box[2] and box[1] <= w["yc"] <= box[3]
    ]
    return [int(re.sub(r"[,.]", "", w["t"])) for w in sorted(got, key=lambda w: w["yc"]) if re.search(r"\d", w["t"])]


def classify(got: list[int], value: int, neighbours: list[int]) -> str:
    """Return right, one row off, no number or wrong."""
    if not got:
        return "no number"
    if got == [value]:
        return "right"
    if len(got) == 1 and got[0] in neighbours:
        return "one row off"
    return "wrong"


def main(argv: list[str]) -> int:
    """CLI: [work_dir]; draw the pool, test each box, write the CSV and apply the 2% stop rule."""
    work = Path(argv[0]) if argv else ROOT / "data" / "work"
    values = confirmed_values()
    boxes = [json.loads(line) for line in (work / "boxes.jsonl").read_text(encoding="utf-8").splitlines()]
    pool = [
        b
        for b in boxes
        if b["image"] == "page"
        and b["box"] is not None
        and (b["cuadro"], b["departamento"], b["fila"], b["variable"]) in values
    ]
    sample = random.Random(SEED).sample(  # noqa: S311 - a seeded audit sample, not security
        pool, min(POOL_SIZE, len(pool))
    )
    words: dict[int, list[dict]] = {}
    rows, result = [], Counter()
    for b in sample:
        if b["page"] not in words:
            words[b["page"]] = grid.split_tokens(grid.load(work / "mh" / "tm" / f"p{b['page']:03d}.tsv"))
        key = (b["cuadro"], b["departamento"], b["fila"], b["variable"])
        near = [values[k] for k in ((key[0], key[1], key[2] + d, key[3]) for d in (-1, 1)) if k in values]
        got = numbers_in(words[b["page"]], b["box"])
        verdict = classify(got, values[key], near)
        result[verdict] += 1
        rows.append(
            {
                "cell": b["cell"],
                "source": b["source"],
                "page": b["page"],
                "value": values[key],
                "ocr_in_box": " ".join(map(str, got)),
                "verdict": verdict,
            }
        )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["cell"]))
    bad = result["wrong"] + result["one row off"]
    summary = {
        "pool": len(pool),
        "tested": len(sample),
        "seed": SEED,
        **result,
        "wrong_share": round(bad / len(sample), 4),
        "by_source": dict(Counter(r["source"] for r in rows)),
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 1 if bad / len(sample) > MAX_WRONG_SHARE else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
