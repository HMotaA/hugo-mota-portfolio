"""M1 T-110: join the hashed Claude blind answers to their sheet keys (judge-written; run once, after the hash commit).

Usage: python scripts/m1_join_claude.py <agents.tsv> [keys_dir] [logs_dir]
agents.tsv: sheet, agent id, answer file name (one row per reader whose answer is scored, plus the first-round hard
readers). Each sheet's scored answer is <sheet>.r2.tsv when it exists (Amendment 1), else <sheet>.tsv; its .sha256
must match. Blind verdicts come from blind_check.tsv (the last row for <sheet>.r2, <sheet>.recheck or <sheet>).
No value is compared with any truth here: scoring and the decoy gate belong to src/eval_extraction.py (T-112).

Writes, in data/eval/reads/claude/:
- reads.jsonl: cell_read rows for the non-decoy cells of blind sheets (the scored Claude reads);
- reads_not_blind.jsonl: the same for sheets whose reader was not blind (listed, never scored);
- decoys.jsonl: cell_read rows for every decoy crop, for the gate only;
- reads_first_round.jsonl: first answers of the 5 hard sheets re-read under Amendment 1 (reported beside, not scored);
- sheets.jsonl: one row per sheet: set, blind, answer file and SHA-256, crops, decoys, unreadable lines, seconds.
"""

import csv
import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CLAUDE = ROOT / "data/eval/reads/claude"
RUN_ID = "r-0acf623ecc2a"
MODEL = "claude-opus-5-5"
PROMPT = (
    "Read every numbered cell in this image. Each shows one printed number from a statistics table. Write one line "
    "per cell: `<number>\\t<digits exactly as printed, commas kept>`, or `<number>\\t?` if you cannot read it. Do not "
    "guess from context. Do not open any other file."
)
PROMPT_SHA = hashlib.sha256(PROMPT.encode("utf-8")).hexdigest()
READER_VERSION = f"{MODEL}|blind-read prompt sha256:{PROMPT_SHA[:12]}"
LOGS_ARG = 2
SEPARATORS = re.compile(r"[,. ]")


def to_value(raw: str) -> int | None:
    """Return the integer a reader wrote: digits after removing ',' '.' and spaces, else None ('?', blank, letters)."""
    digits = SEPARATORS.sub("", raw.strip())
    return int(digits) if digits.isdigit() else None


def parse_answer(text: str) -> dict[int, str]:
    """Return crop number -> raw text from `<n><TAB><text>` lines; lines that do not start with a number are ignored."""
    out: dict[int, str] = {}
    for line in text.splitlines():
        num, _, raw = line.partition("\t")
        if num.strip().isdigit() and int(num) not in out:
            out[int(num)] = raw.strip()
    return out


def wall_seconds(log: Path) -> float | None:
    """Return the seconds between the first and last timestamped rows of a subagent transcript, or None."""
    stamps = []
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            ts = json.loads(line).get("timestamp")
        except (json.JSONDecodeError, AttributeError):
            continue
        if isinstance(ts, str):
            stamps.append(datetime.fromisoformat(ts.replace("Z", "+00:00")))
    return (max(stamps) - min(stamps)).total_seconds() if len(stamps) > 1 else None


def verdicts(blind_check: Path) -> dict[str, str]:
    """Return row name -> last 'yes'/'no' verdict in blind_check.tsv."""
    out: dict[str, str] = {}
    with blind_check.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            out[r["sheet"]] = r["blind"]
    return out


def cell_row(cell_id: str, raw: str | None, seconds: float) -> dict[str, Any]:
    """Return one cell_read v1 row; a missing line is raw '' and value None."""
    text = "" if raw is None else raw
    return {
        "schema_version": "1.0",
        "cell_id": cell_id,
        "reader": "claude_blind",
        "reader_version": READER_VERSION,
        "value": to_value(text),
        "raw": text[:64],
        "confidence": None,
        "seconds": round(seconds, 3),
        "run_id": RUN_ID,
    }


def checked_answer(path: Path) -> tuple[str, str]:
    """Return (text, sha256) of an answer file after checking its committed .sha256; raise ValueError on mismatch."""
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    side = path.with_suffix(".sha256").read_text(encoding="utf-8").split()[0]
    if side != digest:
        raise ValueError(f"{path.name}: sha256 {digest} does not match its .sha256 {side}")
    return data.decode("utf-8"), digest


def join_sheet(
    m: dict[str, Any], key: dict[str, dict[str, Any]], answer: Path, blind: bool, seconds: float | None
) -> tuple[list[tuple[str, dict[str, Any]]], dict[str, Any]]:
    """Return ([(bucket, cell_read row)], sheet status row) for one sheet."""
    text, digest = checked_answer(answer)
    lines = parse_answer(text)
    if sorted(int(k) for k in key) != list(range(1, m["n"] + 1)):
        raise ValueError(f"{m['sheet']}: key numbers are not 1..{m['n']}")
    per_cell = (seconds or 0.0) / m["n"]
    rows = []
    for k, entry in sorted(key.items(), key=lambda kv: int(kv[0])):
        row = cell_row(entry["cell_id"], lines.get(int(k)), per_cell)
        bucket = "decoys" if entry["decoy"] else ("reads" if blind else "reads_not_blind")
        rows.append((bucket, row))
    status = {
        "sheet": m["sheet"],
        "set": m["set"],
        "blind": blind,
        "answer": answer.name,
        "answer_sha256": digest,
        "n": m["n"],
        "decoys": m["decoys"],
        "missing_lines": m["n"] - sum(int(k) in lines for k in key),
        "unreadable": sum(lines.get(int(k)) == "?" for k in key),
        "seconds": seconds,
    }
    return rows, status


def main(argv: list[str]) -> int:
    """Join every sheet; write the five files; print a one-line summary as JSON."""
    keys_dir = Path(argv[1]).expanduser() if len(argv) > 1 else Path("~/gtm-private/sheet-keys").expanduser()
    logs_dir = Path(argv[2]) if len(argv) > LOGS_ARG else None
    agents: dict[str, str] = {}
    with Path(argv[0]).open(encoding="utf-8") as fh:
        for r in csv.reader(fh, delimiter="\t"):
            if r and r[0] != "sheet":
                agents[r[2].removesuffix(".tsv")] = r[1]
    verdict = verdicts(CLAUDE / "blind_check.tsv")
    manifest = [json.loads(x) for x in (ROOT / "data/eval/sheets.jsonl").read_text(encoding="utf-8").splitlines()]
    out: dict[str, list[dict[str, Any]]] = {"reads": [], "reads_not_blind": [], "decoys": [], "reads_first_round": []}
    statuses = []

    def secs(stem: str) -> float | None:
        agent = agents.get(stem)
        log = logs_dir / f"{agent}.output" if logs_dir and agent else None
        return wall_seconds(log) if log and log.exists() else None

    for m in manifest:
        s = m["sheet"]
        key = json.loads((keys_dir / f"{s}.key.json").read_text(encoding="utf-8"))
        r2 = CLAUDE / f"{s}.r2.tsv"
        stem = f"{s}.r2" if r2.exists() else s
        blind = verdict.get(f"{s}.recheck", verdict.get(stem)) == "yes"
        rows, status = join_sheet(m, key, CLAUDE / f"{stem}.tsv", blind, secs(stem))
        for bucket, row in rows:
            out[bucket].append(row)
        statuses.append(status)
        if r2.exists():
            first, _ = join_sheet(m, key, CLAUDE / f"{s}.tsv", False, secs(s))
            out["reads_first_round"] += [row for b, row in first if b != "decoys"]
    for name, rows in out.items():
        (CLAUDE / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    (CLAUDE / "sheets.jsonl").write_text("".join(json.dumps(r) + "\n" for r in statuses), "utf-8")
    summary = {k: len(v) for k, v in out.items()} | {
        "sheets": len(statuses),
        "blind_sheets": sum(st["blind"] for st in statuses),
        "seconds_missing": sum(st["seconds"] is None for st in statuses),
    }
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
