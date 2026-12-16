"""Extraction test sets (M1, judge-written). T-105: the hard set from Hugo's hand reads in extraction/records/.

Truth is Hugo's typed answer, not the published value. Excluded: decoys, the "no cuenta" cell, and round-2 reads of
D1 column 4 in Retalhuleu and Suchitepéquez, whose boxes showed the wrong column (round 3 re-read them re-boxed). A
cell read in more than one round stays only when every answer agrees (its latest read is kept); when Hugo's answers
disagree, the cell leaves the set as ambiguous and every answer is listed.
"""

import csv
import json
import re
import sys
from pathlib import Path
from typing import Any

ROUNDS = {"r1": 1, "r2": 2, "r3": 3}
NO_CUENTA = "no cuenta"
BOX_BUG = (("D1", "Retalhuleu", 4), ("D1", "Suchitepéquez", 4))  # (cuadro, departamento, column index), round 2
PAGE_89 = 89
DEFAULT_ARGS = [
    "extraction/records",
    "data/ine2002",
    "data/cells/index.jsonl",
    "data/eval/hard_set.jsonl",
    "data/eval/hard_set_excluded.jsonl",
]


def column_variables(ine_dir: Path) -> dict[str, list[str]]:
    """Return each report table's (A1 to D5) variable names in column order, from its department CSV header."""
    out = {}
    for p in sorted(ine_dir.glob("cuadro_*_departamentos.csv")):
        code = p.name.split("_")[1]
        if not re.fullmatch(r"[A-D]\d{1,2}", code):
            continue  # report annex tables only (cuadro_16_... is a national table)
        with p.open(encoding="utf-8", newline="") as f:
            out[code] = next(csv.reader(f))[1:]
    return out


def load_reads(records: Path) -> list[dict[str, Any]]:
    """Return every typed answer of the three rounds: round, read id, method key, answer text, decoy flag."""
    reads = []
    key1 = json.loads((records / "manual_read" / "manual_key.json").read_text(encoding="utf-8"))
    for line in (records / "manual_read" / "hugo_answers.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(M\d+):(.*)$", line)
        if m:
            reads.append(
                {
                    "round": "r1",
                    "id": m.group(1),
                    "key": key1[m.group(1)],
                    "answer": m.group(2).split("#")[0].strip(),
                    "decoy": False,
                }
            )
    for rnd, folder, key_file, answer_files in (
        ("r2", "manual_read2", "key.json", ("hugo_answers.json", "hugo_answers_late.json")),
        ("r3", "manual_read3", "d1_key.json", ("d1_hugo_answers.json",)),
    ):
        key = json.loads((records / folder / key_file).read_text(encoding="utf-8"))
        answers: dict[str, str] = {}
        for name in answer_files:
            answers |= json.loads((records / folder / name).read_text(encoding="utf-8"))
        for rid, k in key.items():
            reads.append(
                {"round": rnd, "id": rid, "key": k["key"], "answer": answers.get(rid, ""), "decoy": bool(k["decoy"])}
            )
    return reads


def parse_answer(text: str) -> tuple[int | None, bool]:
    """Return the typed number (separators and '?' dropped; None when no digit) and whether '?' marked it unsure."""
    digits = re.sub(r"[^\d]", "", text)
    return (int(digits) if digits else None), "?" in text


def exclusion(read: dict[str, Any], cell: dict[str, Any] | None) -> str | None:
    """Return why a read is not in the hard set, or None when it is in."""
    code, dept, _, j = read["key"].split("|")
    if read["decoy"]:
        return "decoy"
    if cell is None:
        return "no published cell"
    if NO_CUENTA in cell["estado"]:
        return "the 'no cuenta' cell"
    if read["round"] == "r2" and (code, dept, int(j)) in BOX_BUG:
        return "round 2, D1 column 4 box bug (re-read in round 3)"
    if parse_answer(read["answer"])[0] is None:
        return "no answer typed"
    return None


def hard_set(
    reads: list[dict[str, Any]], cols: dict[str, list[str]], cells: dict[str, dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return the hard-set rows (one per cell; repeated reads must agree) and the excluded or repeated reads."""
    by_cell: dict[str, list[dict[str, Any]]] = {}
    excluded = []
    for r in sorted(reads, key=lambda r: (ROUNDS[r["round"]], r["id"])):
        code, dept, i, j = r["key"].split("|")
        cell_id = f"{code}|{dept}|{int(i)}|{cols[code][int(j)]}"
        why = exclusion(r, cells.get(cell_id))
        if why is None:
            by_cell.setdefault(cell_id, []).append(r)
        else:
            excluded.append({"read": r["id"], "round": r["round"], "cell_id": cell_id, "reason": why})
    rows = []
    for cell_id, rs in sorted(by_cell.items()):
        answers = [parse_answer(r["answer"])[0] for r in rs]
        if len(set(answers)) > 1:
            excluded += [
                {
                    "read": r["id"],
                    "round": r["round"],
                    "cell_id": cell_id,
                    "reason": f"Hugo's answers disagree: {answers}",
                }
                for r in rs
            ]
            continue
        excluded += [
            {
                "read": r["id"],
                "round": r["round"],
                "cell_id": cell_id,
                "reason": f"read again as {rs[-1]['id']}, same answer",
            }
            for r in rs[:-1]
        ]
        last, cell = rs[-1], cells[cell_id]
        truth, unsure = parse_answer(last["answer"])
        rows.append(
            {
                "cell_id": cell_id,
                "read": last["id"],
                "round": last["round"],
                "truth": truth,
                "unsure": unsure,
                "published": cell["value"],
                "differs": cell["value"] != truth,
                "estado": cell["estado"],
                "page": cell["page"],
                "stratum": "page 89" if cell["page"] == PAGE_89 else "other",
                "has_box": cell["box"] is not None,
            }
        )
    return rows, excluded


def main(argv: list[str]) -> int:
    """CLI: [records_dir ine_dir index_jsonl out_jsonl excluded_jsonl]; writes the hard set and its exclusions."""
    records, ine_dir, index, out, out_excluded = [Path(a) for a in (argv or DEFAULT_ARGS)]
    cells = {}
    for line in index.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        cells[row["cell_id"]] = row
    rows, excluded = hard_set(load_reads(records), column_variables(ine_dir), cells)
    out.parent.mkdir(parents=True, exist_ok=True)
    for path, items in ((out, rows), (out_excluded, excluded)):
        path.write_text(
            "".join(json.dumps(x, ensure_ascii=False, allow_nan=False) + "\n" for x in items), encoding="utf-8"
        )
    summary = {"hard_set": len(rows), "excluded": len(excluded), "differs": sum(r["differs"] for r in rows)}
    print(json.dumps(summary))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
