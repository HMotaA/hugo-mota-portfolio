"""Recompute the household numbers by another path: SQL over the counts, a join on the published types (RULE.md).

Run from the project root, after homes.py: .venv/bin/python docs/checks/part3-lean/verify.py SCRATCH
Types kept as published. Compares eight numbers, full and in all 18 deletions, in both versions, with the saved ones.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import math

import duckdb

SQL = """
WITH t AS (SELECT area, ident, size_b, kids_b, old_b, tipo FROM read_csv('reports/tipos_hogares/patrones.csv',
        types={{'size_b': 'VARCHAR', 'kids_b': 'VARCHAR', 'old_b': 'VARCHAR'}})),
j AS (SELECT h.*, tipo FROM '{homes}' h JOIN t USING (area, ident, size_b, kids_b, old_b)
      WHERE version = '{version}' AND dep <> {out}),
s AS (SELECT tipo, sum(n) n, sum(n * any08) e, sum(n * upper) u, sum(emigrants) m, sum(people) p,
      sum(remesas) / sum(remesas_base) rem, sum(piso_tierra) / sum(piso_tierra_base) floor,
      sum(CASE WHEN school = 3 THEN n ELSE 0 END) / sum(n) sec, sum(CASE WHEN area = 2 THEN n ELSE 0 END) rural
      FROM j GROUP BY tipo),
b AS (SELECT * FROM s WHERE tipo = 3), o AS (SELECT * FROM s WHERE tipo <> 3),
os AS (SELECT sum(n) n, sum(e) e, sum(m) m, sum(p) p, sum(rural) rural FROM o)
SELECT ln((b.e / b.n) / ((b.e + os.e) / (b.n + os.n))) log_big_all, ln((b.e / b.n) / (os.e / os.n)) log_big_others,
    ln((b.m / b.p) / (os.m / os.p)) log_person, b.rem - (SELECT max(rem) FROM o) remesas_gap,
    b.floor - (SELECT max(floor) FROM o) piso_tierra_gap, b.sec - (SELECT min(sec) FROM o) secondary_gap,
    b.rural / b.n - (b.rural + os.rural) / (b.n + os.n) rural_gap, 1 - b.u / b.n without_emigrant FROM b, os
"""


def main() -> None:
    """Compare every number; stop at the first that differs."""
    scratch = Path(sys.argv[1]).expanduser()
    codes = [r[0] for r in duckdb.sql(f"SELECT DISTINCT dep FROM '{scratch}/homes.parquet' ORDER BY 1").fetchall()]  # noqa: S608
    checked = 0
    for version in ("reb", "stay"):
        for i, out in enumerate([-1, *codes]):
            got = duckdb.sql(SQL.format(homes=scratch / "homes.parquet", version=version, out=out))
            saved = json.loads((scratch / "homes" / f"refit-{version}-{i:03d}.json").read_text())["kept"]
            for name, value in zip(got.columns, got.fetchall()[0], strict=True):
                if not math.isclose(float(value), saved[name], rel_tol=1e-9, abs_tol=1e-12):
                    raise SystemExit(f"{version}, {name}: the two programs differ")
                checked += 1
    sys.stdout.write(f"{checked} numbers agree\n")


if __name__ == "__main__":
    main()
