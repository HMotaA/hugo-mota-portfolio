"""Check that a reader's file for one batch is complete and well formed. It never says whether an answer is right.

Run: python3 check_batch.py batch_07.tsv. It opens that file and nothing else.
"""

import re
import sys
from pathlib import Path

SLOTS = 108


def faults(text: str) -> list[str]:
    """Return what is wrong with the form of the file, one line per fault."""
    lines = text.rstrip("\n").split("\n")
    out = []
    if not re.fullmatch(r"# reader [A-Za-z0-9_-]+", lines[0]):
        out.append("line 1 must be: # reader YOUR_ID")
    if len(lines) < 2 or lines[1] != "slot\tname\treading":
        out.append("line 2 must be: slot, name, reading, with one tab between them")
    rows = [line.split("\t") for line in lines[2:]]
    if len(rows) != SLOTS:
        out.append(f"{len(rows)} answers; a batch has {SLOTS}")
    for i, row in enumerate(rows, 1):
        if len(row) != 3:
            out.append(f"answer {i}: {len(row)} fields, not 3; use single tabs")
        elif row[0] != str(i):
            out.append(f"answer {i}: the slot says {row[0]!r}; slots go from 1 to {SLOTS} in order")
        elif not row[1].strip():
            out.append(f"slot {i}: the name is empty; write the printed name, or ?")
        elif not re.fullmatch(r"\?|0|[1-9][0-9]*", row[2]):
            out.append(f"slot {i}: the reading must be digits alone, with no comma, point or space, or ?")
    return out


def main(argv: list[str]) -> int:
    """CLI: one or more batch files."""
    bad = 0
    for name in argv:
        found = faults(Path(name).read_text(encoding="utf-8")) if Path(name).exists() else ["there is no such file"]
        print(f"{Path(name).name}: {'form is right' if not found else 'form is wrong'}")
        for line in found:
            print("  " + line)
        bad += bool(found)
    return 1 if bad or not argv else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
