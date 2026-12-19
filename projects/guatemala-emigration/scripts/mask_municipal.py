"""Hide the 2018 emigrant measure of municipalities under the suppression limits in published report tables (D-35).

Rerun after any pipeline step rewrites one of these files: `python scripts/mask_municipal.py`. Only the listed
cells of rows under the limits are emptied; every other byte, line endings included, is kept. Idempotent.
"""

import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests.test_municipal_suppression import MASKED, MIN_EMIGRANT_HOUSEHOLDS, MIN_HOUSEHOLDS


def under_limits(row: dict[str, str]) -> bool:
    """Return True when a row's emigrant measure must be hidden."""
    if row["y"] == "":
        return True
    return int(float(row["n"])) < MIN_HOUSEHOLDS or int(float(row["y"])) < MIN_EMIGRANT_HOUSEHOLDS


def mask_file(path: str, columns: list[str]) -> int:
    """Empty `columns` in rows under the limits; return how many rows were hidden."""
    raw = Path(path).read_bytes().decode("utf-8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(eol)
    trailing = lines[-1] == ""
    body = lines[:-1] if trailing else lines
    header = next(csv.reader([body[0]]))
    idx = [header.index(c) for c in columns]
    hidden = 0
    out = [body[0]]
    for line in body[1:]:
        cells = next(csv.reader([line]))
        new_line = line
        if under_limits(dict(zip(header, cells, strict=True))):
            hidden += 1
            for i in idx:
                cells[i] = ""
            buf = io.StringIO()
            csv.writer(buf, lineterminator="").writerow(cells)
            new_line = buf.getvalue()
        out.append(new_line)
    Path(path).write_bytes((eol.join(out) + (eol if trailing else "")).encode("utf-8"))
    return hidden


def main() -> None:
    """Mask every listed table and print one line per file."""
    for path, cols in MASKED.items():
        print(f"{path}: {mask_file(path, cols)} rows hidden")


if __name__ == "__main__":
    main()
