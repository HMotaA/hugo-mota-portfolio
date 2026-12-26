"""Extraction test sets (M1, judge-written). T-105: the hard set from Hugo's hand reads in extraction/records/.

T-107 (`python -m src.eval_sets draw`): page split, representative set, column sets and decoy pools, as fixed in
docs/prereg-extraction.md (commit 6e399ed); run it through scripts/m1_draw_sets.py, which refuses when that file differs
from its last commit. Seeds:
page split default_rng(20261214); the rest SeedSequence(20261213).spawn(4): 0 representative, 1 test columns, 2
validation columns, 3 decoys.

Truth is Hugo's typed answer, not the published value. Excluded: decoys, the "no cuenta" cell, and round-2 reads of
D1 column 4 in Retalhuleu and Suchitepéquez, whose boxes showed the wrong column (round 3 re-read them re-boxed). A
cell read in more than one round stays only when every answer agrees (its latest read is kept); when Hugo's answers
disagree, the cell leaves the set as ambiguous and every answer is listed.
"""

import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from src.cli import arguments

ROUNDS = {"r1": 1, "r2": 2, "r3": 3}
NO_CUENTA = "no cuenta"
BOX_BUG = (("D1", "Retalhuleu", 4), ("D1", "Suchitepéquez", 4))  # (cuadro, departamento, column index), round 2
PAGE_89 = 89
SPLIT_SEED = 20261214
SET_SEED = 20261213
N_REPRESENTATIVE = 2500
MIN_PER_STRATUM = 30
N_COLUMNS = 120
VALIDATION_SHARE = 0.10
MIN_TRAIN_CELLS = 30000
DECOY_SHARE = 0.10
OK_HEADS = ("verificado: suma de municipios = departamento", "verificado A1: dos lectores + suma")
NOT_REPRESENTATIVE = ("derivado", "tomado de", "resuelto: lectura que cuadra", "A4", "página 89")
DIGITS = ("1-2", "3", "4", "5+")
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


Cell = dict[str, Any]
ColumnKey = tuple[str, str, str]
Stratum = tuple[str, int, bool]


def verified(cell: Cell) -> bool:
    """Return True for a cell whose status starts with 'verificado'."""
    return str(cell["estado"]).startswith("verificado")


def page_split(cells: list[Cell], hard_ids: set[str]) -> dict[int, str]:
    """Return page -> 'test' / 'validation' / 'train' for every page holding a verified cell with a box.

    P sorted ascending; test = P[::5] plus every page holding a hard-set cell; validation = round(0.10 * n) of the n
    remaining pages by default_rng(20261214).choice(sorted remaining, size, replace=False); train = the rest.
    """
    pages = sorted({c["page"] for c in cells if verified(c) and c["box"] is not None})
    test = set(pages[::5]) | {c["page"] for c in cells if c["cell_id"] in hard_ids}
    rest = [p for p in pages if p not in test]
    size = round(VALIDATION_SHARE * len(rest))
    validation = np.random.default_rng(SPLIT_SEED).choice(rest, size, replace=False).tolist()
    return dict.fromkeys(test, "test") | dict.fromkeys(rest, "train") | dict.fromkeys(validation, "validation")


def digits(value: int) -> str:
    """Return the digit-count stratum of a published value: '1-2', '3', '4' or '5+'."""
    n = len(str(abs(int(value))))
    return "1-2" if n <= 2 else ("5+" if n >= 5 else str(n))  # noqa: PLR2004 - stratum edges


def representative_strata(cells: list[Cell], split: dict[int, str], hard_ids: set[str]) -> dict[Stratum, list[str]]:
    """Return (family, digits index, tilted) -> sorted ids of the test-page cells the representative set may draw."""
    strata: dict[Stratum, list[str]] = defaultdict(list)
    for c in cells:
        head = str(c["estado"]).split(" (")[0]
        barred = any(word in c["estado"] for word in NOT_REPRESENTATIVE)
        if split.get(c["page"]) != "test" or c["box"] is None or c["cell_id"] in hard_ids or head not in OK_HEADS:
            continue
        if not barred:
            strata[(c["cuadro"][0], DIGITS.index(digits(c["value"])), bool(c["tilted_page"]))].append(c["cell_id"])
    return {k: sorted(v) for k, v in sorted(strata.items())}


def allocate(sizes: dict[Stratum, int], n: int, minimum: int) -> dict[Stratum, int]:
    """Return cells per stratum: min(minimum, size) first, the rest of n by largest remainder (ties in key order)."""
    keys = sorted(sizes)
    take = {k: min(minimum, sizes[k]) for k in keys}
    left = n - sum(take.values())
    room = {k: sizes[k] - take[k] for k in keys}
    quota = {k: left * room[k] / sum(room.values()) for k in keys}
    extra = {k: int(quota[k]) for k in keys}
    order = sorted(keys, key=lambda k: (-(quota[k] - extra[k]), keys.index(k)))
    for k in order[: left - sum(extra.values())]:
        extra[k] += 1
    return {k: take[k] + extra[k] for k in keys}


def representative(
    cells: list[Cell], split: dict[int, str], hard_ids: set[str], rng: np.random.Generator
) -> list[Cell]:
    """Draw the stratified representative set (prereg Definitions); return rows with cell_id and stratum.

    Strata in sort order (family, digits, flat before tilted), each drawn without replacement from its sorted ids,
    all from one generator.
    """
    strata = representative_strata(cells, split, hard_ids)
    counts = allocate({k: len(v) for k, v in strata.items()}, N_REPRESENTATIVE, MIN_PER_STRATUM)
    rows = []
    for k, ids in strata.items():
        name = f"{k[0]}|{DIGITS[k[1]]}|{'tilted' if k[2] else 'flat'}"
        rows += [{"cell_id": str(cid), "stratum": name} for cid in sorted(rng.choice(ids, counts[k], replace=False))]
    return rows


def eligible_columns(cells: list[Cell], split: dict[int, str], part: str, hard_ids: set[str]) -> list[ColumnKey]:
    """Return the sorted whole columns whose cells are all verified, boxed, on a `part` page and not in the hard set."""
    bad: set[ColumnKey] = set()
    seen: set[ColumnKey] = set()
    for c in cells:
        key = (c["cuadro"], c["departamento"], c["variable"])
        seen.add(key)
        ok = verified(c) and c["box"] is not None and split.get(c["page"]) == part and c["cell_id"] not in hard_ids
        if not ok:
            bad.add(key)
    return sorted(seen - bad)


def decoy_candidates(cells: list[Cell], family: str, page_89: bool, used: set[str], split: dict[int, str]) -> list[str]:
    """Return sorted ids of verified cells of a family in no set: page-89 cells, or boxed cells on other test pages."""

    def fits(c: Cell) -> bool:
        if page_89:
            return bool(c["page"] == PAGE_89)
        return c["box"] is not None and split.get(c["page"]) == "test"

    return sorted(
        c["cell_id"] for c in cells if c["cuadro"][0] == family and verified(c) and c["cell_id"] not in used and fits(c)
    )


def decoy_pool(
    cells: list[Cell], set_rows: list[Cell], used: set[str], split: dict[int, str], rng: np.random.Generator
) -> list[str]:
    """Draw round(10%) decoys per (table family, page 89 or not) of one set; add them to `used`."""
    need: dict[tuple[str, bool], int] = defaultdict(int)
    for r in set_rows:
        need[(r["cuadro"][0], r["page"] == PAGE_89)] += 1
    out = []
    for (family, page_89), n in sorted(need.items()):
        pool = decoy_candidates(cells, family, page_89, used, split)
        out += sorted(str(x) for x in rng.choice(pool, min(len(pool), round(DECOY_SHARE * n)), replace=False))
    used.update(out)
    return out


def printed_checks(ine_dir: Path) -> dict[ColumnKey, int]:
    """Return (cuadro, departamento, variable) -> the printed department value from each report table's CSV."""
    out = {}
    for p in sorted(ine_dir.glob("cuadro_*_departamentos.csv")):
        code = p.name.split("_")[1]
        if not re.fullmatch(r"[A-D]\d{1,2}", code):
            continue  # report tables only, as column_variables
        with p.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                out.update(
                    {(code, row["departamento"], k): int(float(v)) for k, v in row.items() if k != "departamento" and v}
                )
    return out


def column_set(
    cells: list[Cell], keys: list[ColumnKey], checks: dict[ColumnKey, int], rng: np.random.Generator
) -> list[dict[str, Any]]:
    """Draw 120 whole columns uniformly from the sorted eligible keys; return each with its printed check and cells."""
    members: dict[ColumnKey, list[str]] = defaultdict(list)
    for c in cells:
        members[(c["cuadro"], c["departamento"], c["variable"])].append(c["cell_id"])
    picks = sorted(int(i) for i in rng.choice(len(keys), N_COLUMNS, replace=False))
    return [
        {
            "cuadro": k[0],
            "departamento": k[1],
            "variable": k[2],
            "printed_check": checks[k],
            "cell_ids": sorted(members[k]),
        }
        for k in (keys[i] for i in picks)
    ]


def count_train_cells(cells: list[Cell], split: dict[int, str]) -> int:
    """Return how many verified cells with a box sit on train pages; raise if fewer than MIN_TRAIN_CELLS."""
    n = sum(1 for c in cells if split.get(c["page"]) == "train" and verified(c) and c["box"] is not None)
    if n < MIN_TRAIN_CELLS:
        raise RuntimeError(f"train holds {n} cells, fewer than {MIN_TRAIN_CELLS}")
    return n


def decoys_of(
    cells: list[Cell], sets: dict[str, list[Cell]], split: dict[int, str], rng: np.random.Generator
) -> list[dict[str, str]]:
    """Draw each set's decoys in turn, from verified cells that sit in no set and are no earlier set's decoy."""
    used = {c["cell_id"] for rows in sets.values() for c in rows}
    drawn = {name: decoy_pool(cells, rows, used, split, rng) for name, rows in sets.items()}
    return [{"set": name, "cell_id": i} for name, ids in drawn.items() for i in ids]


def draw_sets(cells: list[Cell], hard_ids: set[str], checks: dict[ColumnKey, int]) -> dict[str, Any]:
    """Return the page split, train cell count, representative rows, both column sets and the decoy pools."""
    by_id = {c["cell_id"]: c for c in cells}
    split = page_split(cells, hard_ids)
    train_cells = count_train_cells(cells, split)
    streams = [np.random.default_rng(s) for s in np.random.SeedSequence(SET_SEED).spawn(4)]
    rep = representative(cells, split, hard_ids, streams[0])
    cols = {
        part: column_set(cells, eligible_columns(cells, split, part, hard_ids), checks, rng)
        for part, rng in (("test", streams[1]), ("validation", streams[2]))
    }
    sets = {
        "representative": [by_id[r["cell_id"]] for r in rep],
        "hard": [by_id[h] for h in sorted(hard_ids)],
    }
    for part, chosen in cols.items():
        sets[f"columns_{part}"] = [by_id[i] for col in chosen for i in col["cell_ids"]]
    decoys = decoys_of(cells, sets, split, streams[3])
    return {"split": split, "train_cells": train_cells, "representative": rep, "columns": cols, "decoys": decoys}


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n" for r in rows), encoding="utf-8")


def draw_main(argv: list[str]) -> int:
    """CLI `draw COMMIT [index_jsonl hard_set_jsonl ine_dir out_dir]`: writes the split, the sets and the decoy pools.

    COMMIT is the prereg commit that scripts/m1_draw_sets.py checked (the sanctioned way to run the draw).
    """
    if not argv or not re.fullmatch(r"[0-9a-f]{7,40}", argv[0]):
        raise ValueError(f"draw needs the prereg commit first; got {argv[:1]}")
    defaults = ["data/cells/index.jsonl", "data/eval/hard_set.jsonl", "data/ine2002", "data/eval"]
    commit = argv[0]
    given = arguments(argv[1:] or defaults, "index hard ine_dir out")
    index, hard, ine_dir, out = (Path(a) for a in given)
    cells = [json.loads(line) for line in index.read_text(encoding="utf-8").splitlines()]
    hard_ids = {json.loads(line)["cell_id"] for line in hard.read_text(encoding="utf-8").splitlines()}
    d = draw_sets(cells, hard_ids, printed_checks(ine_dir))
    out.mkdir(parents=True, exist_ok=True)
    pages = {str(p): v for p, v in sorted(d["split"].items())}
    meta = {"prereg_commit": commit, "train_cells": d["train_cells"]}
    report_text = json.dumps({**meta, "pages": pages}, indent=1, allow_nan=False)
    (out / "page_split.json").write_text(report_text + "\n", encoding="utf-8")
    _write_jsonl(out / "representative.jsonl", d["representative"])
    _write_jsonl(out / "columns_test.jsonl", d["columns"]["test"])
    _write_jsonl(out / "columns_validation.jsonl", d["columns"]["validation"])
    _write_jsonl(out / "decoys.jsonl", d["decoys"])
    count = {s: sum(v == s for v in pages.values()) for s in ("test", "validation", "train")}
    summary = {**meta, "pages": count, "representative": len(d["representative"]), "decoys": len(d["decoys"])}
    print(json.dumps(summary))  # noqa: T201 - one result line
    return 0


def main(argv: list[str]) -> int:
    """CLI: [records_dir ine_dir index_jsonl out_jsonl excluded_jsonl] writes the hard set; `draw` the T-107 sets."""
    if argv[:1] == ["draw"]:
        return draw_main(argv[1:])
    given = arguments(argv or DEFAULT_ARGS, "records ine_dir index out out_excluded")
    records, ine_dir, index, out, out_excluded = (Path(a) for a in given)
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
