"""Apply the two correction lists of data/ine2002/ to the long and wide 2002 files (docs/rule-row-totals.md).

`correcciones_filas_2002.csv` holds the cells a printed row total proves; `correcciones_columnas_2002.csv` holds those
of columns without one (Amendment 1).
Usage: python scripts/apply_row_corrections.py. A cell that holds neither its old nor its new value stops the run
before anything is written; running it twice changes nothing.
"""

import csv
import io
import json
import sys
from pathlib import Path

INE = Path("data/ine2002")
LONG = INE / "censo2002_municipios_formato_largo.csv"
SUM = "verificado: suma de municipios = departamento"
LABELS = {
    "correcciones_filas_2002.csv": f"{SUM} (corregido 2026-12-25: dos relecturas ciegas + suma de fila)",
    "correcciones_columnas_2002.csv": f"{SUM} (corregido 2026-12-26: dos relecturas ciegas + red lectora)",
}


def read(path: Path) -> list[list[str]]:
    """Return a CSV's rows, header first."""
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def render(rows: list[list[str]]) -> str:
    """Return rows as CSV text with the files' own Windows line ends."""
    out = io.StringIO()
    csv.writer(out, lineterminator="\r\n").writerows(rows)
    return out.getvalue()


def put(row: list[str], col: int, fix: dict[str, str]) -> None:
    """Replace the old value in one cell, or raise when it holds something else."""
    if row[col] not in (fix["valor_anterior"], fix["valor"]):
        raise ValueError(f"unexpected value in {fix['cuadro']} {fix['departamento']} row {fix['fila']}")
    row[col] = fix["valor"]


def main() -> int:
    """Correct every listed cell in both files."""
    fixes = []
    for name, label in LABELS.items():
        header, *body = read(INE / name)
        fixes += [dict(zip(header, r, strict=True)) | {"estado": label} for r in body]
    files = {LONG: read(LONG)}
    at = {name: i for i, name in enumerate(files[LONG][0])}
    cells = {tuple(r[at[k]] for k in ("cuadro", "departamento", "fila", "variable")): r for r in files[LONG][1:]}
    for fix in fixes:
        row = cells[fix["cuadro"], fix["departamento"], fix["fila"], fix["variable"]]
        put(row, at["valor"], fix)
        row[at["estado"]] = fix["estado"]
        path = INE / f"cuadro_{fix['cuadro']}_municipios.csv"
        wide = files.setdefault(path, read(path))
        target = next(r for r in wide[1:] if (r[0], r[2]) == (fix["departamento"], fix["fila"]))
        put(target, wide[0].index(fix["variable"]), fix)
    for path, rows in files.items():
        path.write_text(render(rows), encoding="utf-8", newline="")
    print(json.dumps({"corrected": len(fixes), "files": len(files)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
