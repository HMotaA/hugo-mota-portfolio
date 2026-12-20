"""Judge check for the site data (M8 T-804): schemas, and every number recomputed from the published tables.

Usage: check_site_data.py <project_root> <data_dir>. Exit 0 when all hold, 1 with one FAIL line per problem.
The board must carry nothing beyond published cells: each department total equals the sum of its published municipal
rows in reports/gap_map.csv, recomputed here by a different path (csv module, integer sums) than src/site_export.py.
"""

import csv
import json
import sys
from pathlib import Path

import jsonschema

NEAR = 1.0
BREAKS = (2.0, 3.0, 5.0, 7.0)
TOL = 1e-9
N_ARGS = 2


def published_sums(gap_csv: Path) -> dict[int, tuple[int, int]]:
    """Return department -> (emigrant households, households) over rows whose y is not blank."""
    sums: dict[int, tuple[int, int]] = {}
    with gap_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["y"].strip() == "":
                continue
            d = int(row["departamento"])
            y, n = sums.get(d, (0, 0))
            sums[d] = (y + int(float(row["y"])), n + int(row["n"]))
    return sums


def check_board(tab: dict, sums: dict[int, tuple[int, int]]) -> list[str]:
    """Problems in the board against the recomputed sums."""
    out = []
    ny, nn = sum(v[0] for v in sums.values()), sum(v[1] for v in sums.values())
    nat = tab["nacional"]
    if (nat["hogares_emigrante"], nat["hogares"]) != (ny, nn):
        out.append(f"national totals {nat} differ from published sums {ny}/{nn}")
    national = 100 * ny / nn
    if abs(nat["porcentaje"] - round(national, 2)) > TOL:
        out.append(f"national share {nat['porcentaje']} differs from {national:.4f}")
    if sorted(r["id"] for r in tab["departamentos"]) != sorted(sums):
        out.append("department ids differ from the published departments")
    shares = []
    for r in tab["departamentos"]:
        y, n = sums.get(r["id"], (-1, -1))
        if (r["hogares_emigrante"], r["hogares"]) != (y, n):
            out.append(f"department {r['id']}: {r['hogares_emigrante']}/{r['hogares']} differ from published {y}/{n}")
            continue
        share = 100 * y / n
        shares.append(share)
        state = "above" if share > national + NEAR else "below" if share < national - NEAR else "near"
        band = 1 + sum(share >= b for b in BREAKS)
        if r["estado"] != state or r["banda"] != band or abs(r["porcentaje"] - round(share, 2)) > TOL:
            out.append(f"department {r['id']}: status, band or share differ ({state}, {band}, {share:.4f})")
    if shares != sorted(shares, reverse=True):
        out.append("departments are not ordered by share, highest first")
    return out


def check_years(yrs: dict, year_csv: Path) -> list[str]:
    """Problems in the year rail against the published year table."""
    cells: dict[tuple[int, str], int | None] = {}
    with year_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            v = row["emigrantes"].strip()
            cells[(int(row["departamento"]), row["anio"])] = int(v) if v else None
    out = []
    for dep in yrs["departamentos"]:
        for anio, v in zip(yrs["anios"], dep["conteos"], strict=True):
            if cells.get((dep["id"], anio), -1) != v:
                out.append(f"department {dep['id']} year {anio}: {v} differs from the year table")
    for i, anio in enumerate(yrs["anios"]):
        col = [cells[(d["id"], anio)] for d in yrs["departamentos"]]
        want = None if any(v is None for v in col) else sum(v for v in col if v is not None)
        if yrs["nacional"][i] != want:
            out.append(f"national {anio}: {yrs['nacional'][i]} differs from {want}")
    return out


CLASS = {"mas": "more", "menos": "less", "ninguno": "none"}


def check_gap(gap: dict, gap_csv: Path) -> list[str]:
    """Problems in the gap map against reports/gap_map.csv: no class where y is suppressed, the rest as published."""
    want: dict[int, tuple[str | None, bool]] = {}
    with gap_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            hidden = row["y"].strip() == ""
            want[int(row["muni_2002"])] = (None if hidden else CLASS[row["marca"]], row["conjunto"] == "prueba")
    out = []
    got = {m["id"]: (m["clase"], m["prueba"]) for m in gap["municipios"]}
    if sorted(got) != sorted(want):
        out.append("gap map municipalities differ from reports/gap_map.csv")
    out += [f"municipality {k}: {got.get(k)} differs from {v}" for k, v in sorted(want.items()) if got.get(k) != v]
    counts = {c: sum(1 for v in want.values() if v[0] == c) for c in ("more", "less", "none")}
    counts["hidden"] = sum(1 for v in want.values() if v[0] is None)
    if gap["conteos"] != counts:
        out.append(f"gap counts {gap['conteos']} differ from {counts}")
    return out


def main(argv: list[str]) -> int:
    """CLI entry point."""
    if len(argv) != N_ARGS:
        sys.stderr.write("usage: check_site_data.py <project_root> <data_dir>\n")
        return 2
    root, data = Path(argv[0]), Path(argv[1])
    problems = []
    loaded = {}
    for name in ("tablero", "anios", "brecha"):
        obj = json.loads((data / f"{name}.json").read_text(encoding="utf-8"))
        schema = json.loads((root / "site" / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))
        problems += [f"{name}: {e.message}" for e in jsonschema.Draft202012Validator(schema).iter_errors(obj)]
        loaded[name] = obj
    if not problems:
        problems += check_board(loaded["tablero"], published_sums(root / "reports" / "gap_map.csv"))
        problems += check_years(loaded["anios"], root / "reports" / "emigrantes" / "emigrantes_departamento_anio.csv")
        problems += check_gap(loaded["brecha"], root / "reports" / "gap_map.csv")
    for p in problems:
        sys.stdout.write(f"FAIL  {p}\n")
    sys.stdout.write(f"{'PASS' if not problems else 'FAIL'}  site data, {len(problems)} problem(s)\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
