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
    return int(digits) if digits.isascii() and digits.isdigit() else None


def parse_answer(text: str) -> dict[int, str]:
    """Return crop number -> raw text from `<n><TAB><text>` lines; lines that do not start with a number are ignored."""
    out: dict[int, str] = {}
    for line in text.splitlines():
        num, _, raw = line.partition("\t")
        if num.strip().isascii() and num.strip().isdigit() and int(num) not in out:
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


def read_agents(path: Path) -> dict[str, str]:
    """Return answer name (without .tsv) -> agent id from agents.tsv."""
    with path.open(encoding="utf-8") as fh:
        rows = [r for r in csv.reader(fh, delimiter="\t") if r and r[0] != "sheet"]
    return {r[2].removesuffix(".tsv"): r[1] for r in rows}


def scored_answer(sheet: str, verdict: dict[str, str]) -> tuple[str, bool]:
    """Return the name of a sheet's scored answer (the second reading when there is one) and whether it was blind."""
    stem = f"{sheet}.r2" if (CLAUDE / f"{sheet}.r2.tsv").exists() else sheet
    return stem, verdict.get(f"{sheet}.recheck", verdict.get(stem)) == "yes"


def write_joined(out: dict[str, list[dict[str, Any]]], statuses: list[dict[str, Any]]) -> None:
    """Write one JSON-lines file per bucket and sheets.jsonl."""
    for name, rows in out.items():
        (CLAUDE / f"{name}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    (CLAUDE / "sheets.jsonl").write_text("".join(json.dumps(r) + "\n" for r in statuses), "utf-8")


def reader_seconds(agent: str | None, logs_dir: Path | None) -> float | None:
    """Return a reader's wall seconds from its transcript, or None when there is no log for it."""
    log = logs_dir / f"{agent}.output" if logs_dir and agent else None
    return wall_seconds(log) if log and log.exists() else None


def join_all(
    keys_dir: Path, logs_dir: Path | None, agents: dict[str, str]
) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]]]:
    """Return every sheet's cell_read rows by bucket and one status row per sheet."""
    verdict = verdicts(CLAUDE / "blind_check.tsv")
    manifest = [json.loads(x) for x in (ROOT / "data/eval/sheets.jsonl").read_text(encoding="utf-8").splitlines()]
    out: dict[str, list[dict[str, Any]]] = {"reads": [], "reads_not_blind": [], "decoys": [], "reads_first_round": []}
    statuses = []
    for m in manifest:
        s = m["sheet"]
        key = json.loads((keys_dir / f"{s}.key.json").read_text(encoding="utf-8"))
        stem, blind = scored_answer(s, verdict)
        rows, status = join_sheet(m, key, CLAUDE / f"{stem}.tsv", blind, reader_seconds(agents.get(stem), logs_dir))
        for bucket, row in rows:
            out[bucket].append(row)
        statuses.append(status)
        if stem != s:
            first, _ = join_sheet(m, key, CLAUDE / f"{s}.tsv", False, reader_seconds(agents.get(s), logs_dir))
            out["reads_first_round"] += [row for b, row in first if b != "decoys"]
    return out, statuses


def main(argv: list[str]) -> int:
    """Join every sheet; write the five files; print a one-line summary as JSON."""
    if not 1 <= len(argv) <= 3:  # noqa: PLR2004 - the usage line
        print("usage: python scripts/m1_join_claude.py <agents.tsv> [keys_dir] [logs_dir]", file=sys.stderr)
        return 2
    keys_dir = Path(argv[1] if len(argv) > 1 else "~/gtm-private/sheet-keys").expanduser()
    logs_dir = Path(argv[2]) if len(argv) > LOGS_ARG else None
    out, statuses = join_all(keys_dir, logs_dir, read_agents(Path(argv[0])))
    write_joined(out, statuses)
    summary = {k: len(v) for k, v in out.items()} | {
        "sheets": len(statuses),
        "blind_sheets": sum(st["blind"] for st in statuses),
        "seconds_missing": sum(st["seconds"] is None for st in statuses),
    }
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
