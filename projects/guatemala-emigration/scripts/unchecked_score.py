"""Score the blind re-read of the nine 2002 columns that no row total checks (docs/rule-unchecked-columns.md).

Usage: python -m scripts.unchecked_score READ_DIR second-ids | amended-ids | report OUT_DIR
`second-ids` and `amended-ids` write the cells of the next pass. `report` writes OUT_DIR/cells.csv (every cell
read twice) and OUT_DIR/summary.json. No published value changes. A printed dash is 0.
"""

import argparse
import csv
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from scripts.unchecked_sheets import INDEX, SEED, STILL_CUT, cells

CORRECTIONS = Path("data/ine2002/correcciones_columnas_2002.csv")
CONTROLS = 150
MAX_CONTROL_MISSES = 3
Z95 = 1.959964
Reading = dict[str, int | None]  # cell id -> the number read, None when it is not a number
KNOWN = {
    "C2|Chimaltenango|7|actividad_economica_rural",
    "C2|Chimaltenango|12|actividad_economica_rural",
    "C2|Santa Rosa|5|actividad_economica_rural",
    "C2|Santa Rosa|6|actividad_economica_rural",
    "C2|Jutiapa|12|actividad_economica_urbana",
    "C2|Jutiapa|15|actividad_economica_urbana",
}


def number(text: str) -> int | None:
    """Return the number read, 0 for a printed dash, None for anything else."""
    digits = text.strip().replace(",", "").replace(" ", "")
    if digits in {"-", "\u2013", "\u2014"}:
        return 0
    return int(digits) if digits.isascii() and digits.isdigit() else None


def answers(read_dir: Path, name: str) -> dict[str, int | None]:
    """Return one pass's reading per cell id; fail when a label is missing, repeated or unknown."""
    key = json.loads((read_dir / "keys" / f"{name}.json").read_text(encoding="utf-8"))
    out: dict[str, int | None] = {}
    folders = sorted((read_dir / name).glob("r*/answers.tsv"))
    for path in folders or sorted((read_dir / name).glob("r*.tsv")):  # as read, or as committed
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            label, _, text = line.partition("\t")
            cell = key[int(label) - 1] if 0 < int(label) <= len(key) else None
            if cell is None or cell in out:
                raise ValueError(f"{path}: label {label} is repeated or not in the key")
            out[cell] = number(text)
    if len(out) != len(key):
        raise ValueError(f"{name}: {len(key) - len(out)} labels have no answer")
    return out


def published() -> dict[str, int]:
    """Return every cell's value as published when the cells were read: the later corrections (D-44) are undone."""
    rows = [json.loads(line) for line in INDEX.read_text(encoding="utf-8").splitlines()]
    ours = {r["cell_id"]: r["value"] for r in rows}
    with CORRECTIONS.open(encoding="utf-8", newline="") as fh:
        for fix in csv.DictReader(fh):
            cell = "|".join(fix[k] for k in ("cuadro", "departamento", "fila", "variable"))
            if ours[cell] != int(fix["valor"]):
                raise ValueError(f"{cell}: the index does not hold the corrected value")
            ours[cell] = int(fix["valor_anterior"])
    return ours


def second_ids(first: dict[str, int | None], ours: dict[str, int]) -> list[str]:
    """Return the cells of the second pass: every difference, the six known cells and the seeded controls."""
    differ = {c for c, v in first.items() if v != ours[c]}
    agree = sorted(set(first) - differ - KNOWN)
    controls = random.Random(SEED).sample(agree, CONTROLS)  # noqa: S311 - a seeded draw, not a secret
    return sorted(differ | KNOWN | set(controls))


def group(cell: str, first: int | None, second: int | None, ours: int) -> str:
    """Return the rule's group for one cell of the second pass."""
    if first == ours:
        return "agrees" if second == ours else "control_miss"
    return "likely_misread" if second is not None and second == first else "unsettled"


def amended_ids(first: dict[str, int | None], second: dict[str, int | None], ours: dict[str, int]) -> list[str]:
    """Return the cells Amendment 1 reads again: the control misses and the unsettled ones."""
    return sorted(c for c in second if group(c, first[c], second[c], ours[c]) in {"control_miss", "unsettled"})


def wilson(hits: int, n: int) -> tuple[float, float]:
    """Return the 95% Wilson interval of a share."""
    p, z2 = hits / n, Z95**2
    mid, half = p + z2 / (2 * n), Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n))
    return (mid - half) / (1 + z2 / n), (mid + half) / (1 + z2 / n)


def group_counts(first: Reading, second: Reading, ours: dict[str, int]) -> dict[str, int]:
    """Return how many cells of the second pass fall in each group, the six known cells left out."""
    return dict(sorted(Counter(group(c, first[c], second[c], ours[c]) for c in second if c not in KNOWN).items()))


def cell_rows(first: Reading, second: Reading, ours: dict[str, int]) -> list[list[Any]]:
    """Return one row per cell read twice: both readings, its group, and what its column's sum says of a misread."""
    groups = {c: group(c, first[c], second[c], ours[c]) for c in second}
    change: dict[tuple[str, ...], int] = defaultdict(int)
    for c, g in groups.items():
        if g == "likely_misread":
            cuadro, dept, _, variable = c.split("|")
            change[cuadro, dept, variable] += (first[c] or 0) - ours[c]
    rows = []
    for c in sorted(second):
        cuadro, dept, fila, variable = c.split("|")
        support = ""
        if groups[c] == "likely_misread":
            support = "supported" if change[cuadro, dept, variable] == 0 else "against"
        rows.append([cuadro, dept, fila, variable, ours[c], first[c], second[c], groups[c], support, c in KNOWN])
    return rows


def read_passes(read_dir: Path, ours: dict[str, int]) -> tuple[list[tuple[Reading, Reading]], set[str]]:
    """Return the two readings as they stood before the amendments, after 1 and after 3, and Amendment 3's cells."""
    first, second = answers(read_dir, "first"), answers(read_dir, "second")
    if sorted(second) != second_ids(first, ours):
        raise ValueError("the second pass does not hold the cells the rule names")
    stages = [(first, second)]
    again = amended_ids(first, second, ours)
    third, fourth = answers(read_dir, "third"), answers(read_dir, "fourth")
    if not sorted(third) == sorted(fourth) == again:
        raise ValueError("the amended passes do not hold the cells Amendment 1 names")
    stages.append((first | third, second | fourth))
    fifth, sixth = answers(read_dir, "fifth"), answers(read_dir, "sixth")
    late = {c["cell_id"] for c in cells() if not c["box"]} | {STILL_CUT}
    if not set(fifth) == set(sixth) == late:
        raise ValueError("the last passes do not hold the cells Amendment 3 names")
    stages.append((first | third | fifth, second | fourth | sixth))
    return stages, late


def report(read_dir: Path, out: Path) -> dict[str, Any]:
    """Group every cell of the second pass, check the columns, write both files and return the summary."""
    ours = published()
    stages, late = read_passes(read_dir, ours)
    first, second = stages[-1]
    groups = {c: group(c, first[c], second[c], ours[c]) for c in second}
    rows = cell_rows(first, second, ours)
    out.mkdir(parents=True, exist_ok=True)
    head = ["cuadro", "departamento", "fila", "variable", "published", "first", "second", "group", "column", "known"]
    with (out / "cells.csv").open("w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, lineterminator="\n").writerows([head, *rows])
    fresh = [r for r in rows if r[7] == "likely_misread" and not r[9]]
    n = len(set(first) - KNOWN)
    low, high = wilson(len(fresh), n)
    misses = sum(g == "control_miss" for c, g in groups.items() if c not in KNOWN | late)
    summary = {
        "cells_read": len(first),
        "first_pass_differs": sum(v != ours[c] for c, v in stages[0][0].items()),
        "groups_before_amendment": group_counts(*stages[0], ours),
        "groups_after_amendment_1": group_counts(*stages[1], ours),
        "groups": group_counts(first, second, ours),
        "known": {c: groups[c] for c in sorted(KNOWN)},
        "control_misses": misses,
        "control_ok": misses <= MAX_CONTROL_MISSES,
        "likely_misreads_new": len(fresh),
        "supported_new": sum(r[8] == "supported" for r in fresh),
        "cells_base": n,
        "share": len(fresh) / n,
        "share_low": low,
        "share_high": high,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return summary


def parse(argv: list[str]) -> argparse.Namespace:
    """Return the checked arguments; a wrong or missing one ends the run with exit 2 and a message."""
    ap = argparse.ArgumentParser(prog="unchecked_score", description="Score the re-read of the nine columns.")
    ap.add_argument("read_dir", metavar="READ_DIR", type=Path, help="the folder with keys/ and one folder per pass")
    ap.add_argument("command", choices=("second-ids", "amended-ids", "report"))
    ap.add_argument("out_dir", metavar="OUT_DIR", nargs="?", type=Path, help="for report only")
    args = ap.parse_args(argv)
    if (args.command == "report") != (args.out_dir is not None):
        ap.error("report needs OUT_DIR" if args.command == "report" else f"{args.command} takes no OUT_DIR")
    if not (args.read_dir / "keys").is_dir():
        ap.error(f"READ_DIR has no keys folder: {args.read_dir}")
    return args


def main(argv: list[str]) -> int:
    """CLI: READ_DIR second-ids, READ_DIR amended-ids, or READ_DIR report OUT_DIR."""
    args = parse(argv)
    read_dir = args.read_dir
    if args.command == "second-ids":
        ids = second_ids(answers(read_dir, "first"), published())
        (read_dir / "second_ids.json").write_text(json.dumps(ids), encoding="utf-8")
        print(json.dumps({"second_pass": len(ids)}))
    elif args.command == "amended-ids":
        ids = amended_ids(answers(read_dir, "first"), answers(read_dir, "second"), published())
        (read_dir / "amended_ids.json").write_text(json.dumps(ids), encoding="utf-8")
        print(json.dumps({"amended": len(ids)}))
    else:
        print(json.dumps(report(read_dir, args.out_dir), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
