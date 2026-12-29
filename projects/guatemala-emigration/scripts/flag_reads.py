"""Hand-check flags for the M1 readers, as each run plan fixed them before any reading met a truth (T-112).

Writes `data/eval/reads/<reader>/flags_to_check.csv` (cell or sheet, rule, raw text) for Hugo. His decisions go in
`flags.csv` beside it. A flag never changes a value or a score. Reads raw text only; no truth is opened.

- vision_ocr: (1) text present but value null; (2) value 0 from the ink rule while the text was empty and the ink
  count was 30 to 39; (3) more than one number in the text.
- qwen: (1) a reply that is not just a number; (2) a reply over 12 characters; (3) an empty reply.
- claude_blind: (1) a line whose text is not digits and commas (a `?` is an allowed answer, not a flag); (2) a number
  with misplaced commas; (3) a sheet with more than 3 `?` lines.
- row_qwen: every row whose reply has a different count of numbers than the row has cells, with the difference.
"""

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
READS = ROOT / "data/eval/reads"
NUMBER = re.compile(r"^(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)$")
DIGITS_COMMAS = re.compile(r"^[0-9,]+$")
NUMBERS = re.compile(r"[0-9][0-9,.]*")
INK_LOW, INK_HIGH, QWEN_LONG, CLAUDE_QMARKS = 30, 39, 12, 3


def jl(path: Path) -> list[dict[str, Any]]:
    """Read a JSON-lines file."""
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def vision_flags(rows: list[dict[str, Any]], ink: dict[str, dict[str, Any]]) -> list[tuple[str, str, str]]:
    """Return (cell, rule, raw) for the Vision OCR rules."""
    out = []
    for r in rows:
        raw, i = r["raw"] or "", ink.get(r["cell_id"], {})
        if raw.strip() and r["value"] is None:
            out.append((r["cell_id"], "text but no value", raw))
        if r["value"] == 0 and not raw.strip() and INK_LOW <= int(i.get("ink", -1)) <= INK_HIGH:
            out.append((r["cell_id"], "zero from ink near threshold", f"ink {i.get('ink')}"))
        if len(NUMBERS.findall(raw)) > 1:
            out.append((r["cell_id"], "more than one number", raw))
    return out


def qwen_flags(rows: list[dict[str, Any]]) -> list[tuple[str, str, str]]:
    """Return (cell, rule, raw) for the Qwen rules (raw is the reply cut to 64 characters)."""
    out = []
    for r in rows:
        raw = (r["raw"] or "").strip()
        if not raw:
            out.append((r["cell_id"], "empty reply", ""))
            continue
        if not NUMBER.match(raw):
            out.append((r["cell_id"], "not just a number", raw))
        if len(raw) > QWEN_LONG:
            out.append((r["cell_id"], "reply over 12 characters", raw))
    return out


def claude_flags(rows: list[dict[str, Any]], sheets: list[dict[str, Any]]) -> list[tuple[str, str, str]]:
    """Return (cell or sheet, rule, raw) for the Claude rules."""
    out = []
    for r in rows:
        raw = (r["raw"] or "").strip()
        if raw == "?":
            continue
        if not DIGITS_COMMAS.match(raw):
            out.append((r["cell_id"], "not digits and commas", raw))
        elif not NUMBER.match(raw):
            out.append((r["cell_id"], "misplaced commas", raw))
    out += [(s["sheet"], "more than 3 ?", str(s["unreadable"])) for s in sheets if s["unreadable"] > CLAUDE_QMARKS]
    return out


def row_flags(usage: list[dict[str, Any]]) -> list[tuple[str, str, str]]:
    """Return (row, rule, difference) for rows whose reply count differs from the row's cell count."""
    return [
        (u["row"], "count differs", f"{u['numbers_in_reply'] - u['cells_in_row']:+d}")
        for u in usage
        if u["numbers_in_reply"] != u["cells_in_row"]
    ]


def write(folder: Path, flags: list[tuple[str, str, str]]) -> dict[str, int]:
    """Write flags_to_check.csv in the reader's folder; return the count per rule."""
    with (folder / "flags_to_check.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "rule", "raw"])
        w.writerows(sorted(flags))
    return dict(Counter(f[1] for f in flags))


def main(argv: list[str]) -> int:
    """CLI: flag every reader whose reads exist; print the counts."""
    del argv
    out: dict[str, Any] = {}
    v = READS / "vision"
    if (v / "reads.jsonl").exists():
        ink = {r["cell_id"]: r for r in jl(v / "reads_ink.jsonl")}
        out["vision_ocr"] = write(v, vision_flags(jl(v / "reads.jsonl"), ink))
    q = READS / "qwen"
    if (q / "reads.jsonl").exists():
        out["qwen"] = write(q, qwen_flags(jl(q / "reads.jsonl")))
    c = READS / "claude"
    if (c / "reads.jsonl").exists():
        rows = jl(c / "reads.jsonl") + jl(c / "reads_not_blind.jsonl") + jl(c / "decoys.jsonl")
        out["claude_blind"] = write(c, claude_flags(rows, jl(c / "sheets.jsonl")))
    r = READS / "row_qwen"
    if (r / "reads_usage.jsonl").exists():
        out["row_qwen"] = write(r, row_flags(jl(r / "reads_usage.jsonl")))
    print(json.dumps(out))
    if not out:
        print(f"no reader's reads were found under {READS}", file=sys.stderr)
    return 0 if out else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
