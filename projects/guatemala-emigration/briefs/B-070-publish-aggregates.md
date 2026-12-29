# Brief B-070: the agent's database of published tables (exact-code brief, new file)

## Goal
Create `src/publish_aggregates.py` with exactly the code below. The tests in `tests/test_publish_aggregates.py` must
pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_publish_aggregates.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`,
  `config/`** or any other file in `src/`. The tests read the real files themselves; you do not need to open them.
- **Never run the module from the command line and never run anything in the scripts folder**; the judge does.

## Context
M6 T-602. The "Ask the study" agent may query only published tables. This module copies each table on the
allow-list in the project's agent configuration into one DuckDB file. Two tables are built rather than copied: the
list of municipalities (one row per 2002 code, from the A1 rows) and the printed 2002 report keyed by municipality,
without doubtful, average or empty cells. Table names are checked against a strict pattern because they are put into
SQL text. The rule fixes every detail, so this brief gives the code itself.

## The file `src/publish_aggregates.py` (copy exactly)
```python
"""Build the agent's read-only DuckDB of published aggregates from the allow-list in config/agent.yaml (M6 T-602)."""

import json
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd
import yaml

NAME = re.compile(r"^[a-z][a-z0-9_]*$")
FILAS = "data/crosswalk/filas_2002_a_codigo.csv"
CENSO_COLUMNS = ["muni_2002", "cuadro", "variable", "valor", "pagina_pdf", "estado"]


def municipios(filas_path: str) -> pd.DataFrame:
    """Return one row per 2002 municipality: muni_2002, municipio, departamento, from the A1 rows, by code."""
    f = pd.read_csv(filas_path)
    a1 = f[f["cuadro"] == "A1"]
    out = a1[["muni_2002", "municipio_ocr", "departamento"]].rename(columns={"municipio_ocr": "municipio"})
    return out.drop_duplicates("muni_2002").sort_values("muni_2002").reset_index(drop=True)


def censo2002(long_path: str, filas_path: str) -> pd.DataFrame:
    """Return the 2002 long table keyed by muni_2002, without doubtful, average or empty cells."""
    long = pd.read_csv(long_path)
    filas = pd.read_csv(filas_path)[["cuadro", "departamento", "fila", "muni_2002"]]
    m = long.merge(filas, on=["cuadro", "departamento", "fila"], how="left", validate="many_to_one")
    if m["muni_2002"].isna().any():
        raise ValueError(f"rows without muni_2002: {int(m['muni_2002'].isna().sum())}")
    keep = m["valor"].notna() & ~m["estado"].str.startswith(("dudoso", "promedio"))
    out = m.loc[keep, CENSO_COLUMNS].reset_index(drop=True)
    out["muni_2002"] = out["muni_2002"].astype("int64")
    return out


def build(tables: list[dict[str, str]], out_db: str) -> dict[str, int]:
    """Write each allow-listed table into a new DuckDB file at out_db; return rows per table name."""
    for t in tables:
        if not NAME.match(t["name"]):
            raise ValueError(f"bad table name: {t['name']!r}")
        if not Path(t["path"]).exists():
            raise ValueError(f"missing table file: {t['path']}")
    Path(out_db).unlink(missing_ok=True)
    Path(out_db).parent.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    con = duckdb.connect(out_db)
    try:
        for t in tables:
            if t["name"] == "municipios":
                df = municipios(t["path"])
            elif t["name"] == "censo2002":
                df = censo2002(t["path"], FILAS)
            else:
                df = pd.read_csv(t["path"])
            con.register("df", df)
            con.execute(f"CREATE TABLE {t['name']} AS SELECT * FROM df")  # noqa: S608 - name checked by NAME
            con.unregister("df")
            counts[t["name"]] = len(df)
    finally:
        con.close()
    return counts


def main(argv: list[str]) -> int:
    """CLI: config_yaml out_db; prints the row counts as JSON."""
    config = yaml.safe_load(Path(argv[0]).read_text(encoding="utf-8"))
    counts = build(config["allowed_tables"], argv[1])
    print(json.dumps(counts, sort_keys=True))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## Known pitfalls
- Keep the two `# noqa` comments exactly as written.
- `validate="many_to_one"` in the merge is intended: it fails loudly if a row key repeats.

## How to work
- Create the file with the write tool, then run the checks. Run commands from the current folder; don't `cd`. Keep
  your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/publish_aggregates.py`. Never
  create a test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/publish_aggregates.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/publish_aggregates.py && .venv/bin/python -m ruff check src/publish_aggregates.py tests/test_publish_aggregates.py && .venv/bin/python -m mypy src/publish_aggregates.py && .venv/bin/python -m pytest -q tests/test_publish_aggregates.py tests/test_src_hygiene.py`
