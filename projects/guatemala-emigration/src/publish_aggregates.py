"""Build the agent's read-only DuckDB of published aggregates from the allow-list in config/agent.yaml (M6 T-602)."""

import json
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd
import yaml

from src.cli import arguments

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
    config_yaml, out_db = arguments(argv, "config_yaml out_db")
    config = yaml.safe_load(Path(config_yaml).read_text(encoding="utf-8"))
    counts = build(config["allowed_tables"], out_db)
    print(json.dumps(counts, sort_keys=True))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
