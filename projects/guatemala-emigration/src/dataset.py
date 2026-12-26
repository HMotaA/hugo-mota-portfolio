"""Assemble the development dataset: long 2002 tables -> one row per municipality, plus rate and 2018 target."""

import json
import sys
from pathlib import Path

import pandas as pd

from src.cli import arguments

ROW_KEY = ["cuadro", "departamento", "fila"]
DEPT_CODES = {
    "Guatemala": 1, "El Progreso": 2, "Sacatepéquez": 3, "Chimaltenango": 4, "Escuintla": 5, "Santa Rosa": 6,
    "Sololá": 7, "Totonicapán": 8, "Quetzaltenango": 9, "Suchitepéquez": 10, "Retalhuleu": 11, "San Marcos": 12,
    "Huehuetenango": 13, "Quiché": 14, "Baja Verapaz": 15, "Alta Verapaz": 16, "Petén": 17, "Izabal": 18,
    "Zacapa": 19, "Chiquimula": 20, "Jalapa": 21, "Jutiapa": 22,
}


def locked_codes(test_json: str | Path) -> set[int]:
    """Return the codes of the locked test departments, named in config/test_departments.json."""
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    return {DEPT_CODES[name] for name in names}


def load_inputs(long_path: Path, keys_path: Path) -> pd.DataFrame:
    """Read the long census file and the key file, drop average rows, and attach each row's municipality code."""
    long = pd.read_csv(long_path, usecols=[*ROW_KEY, "variable", "valor", "estado"], encoding="utf-8")
    keys = pd.read_csv(keys_path, usecols=[*ROW_KEY, "muni_2002"], encoding="utf-8")
    long = long[~long["estado"].fillna("").str.startswith("promedio")]
    out = long.merge(keys, on=ROW_KEY, how="left", validate="many_to_one")
    if out["muni_2002"].isna().any():
        first = out.loc[out["muni_2002"].isna(), ROW_KEY].astype(str).iloc[0].tolist()
        raise ValueError(f"rows without a municipality code: the key file misses (cuadro, departamento, fila) {first}")
    out["muni_2002"] = out["muni_2002"].astype("int64")
    out["valor"] = out["valor"].astype("float64")
    return out[["muni_2002", "cuadro", "variable", "valor"]]


def to_wide(inputs: pd.DataFrame) -> pd.DataFrame:
    """Pivot the long inputs into one row per municipality, columns '<cuadro>__<variable>' in lower case, sorted."""
    wide = inputs.assign(col=inputs["cuadro"].str.lower() + "__" + inputs["variable"]).pivot(
        index="muni_2002", columns="col", values="valor"
    )
    wide = wide[sorted(wide.columns)]
    wide.columns.name = None
    return wide.reset_index().sort_values("muni_2002").reset_index(drop=True)


def earlier_rate(cuadro16_path: Path) -> pd.DataFrame:
    """Read the 1992-2002 department emigration-rate table and map department names to codes."""
    rate = pd.read_csv(cuadro16_path, usecols=["departamento", "tasa_hogares_con_emigrante_pct"], encoding="utf-8")
    rate["departamento"] = rate["departamento"].map(DEPT_CODES).astype("int64")
    return rate.rename(columns={"tasa_hogares_con_emigrante_pct": "emig_previa_1992_2002_pct"})


def build(wide: pd.DataFrame, rate: pd.DataFrame, target_dev: pd.DataFrame) -> pd.DataFrame:
    """Join the earlier rate and the 2002 columns onto the development target, refusing silent losses."""
    absent = sorted(set(target_dev["muni_2002"].tolist()) - set(wide["muni_2002"].tolist()))
    if absent:
        raise ValueError(f"no 2002 row for municipality: {absent}")
    out = target_dev.merge(rate, on="departamento", how="left", validate="many_to_one")
    out = out.merge(wide, on="muni_2002", how="left", validate="one_to_one")
    if out["emig_previa_1992_2002_pct"].isna().any():
        missing = sorted(out.loc[out["emig_previa_1992_2002_pct"].isna(), "departamento"].unique().tolist())
        raise ValueError(f"no earlier rate for department: {missing}")
    return out.sort_values("muni_2002").reset_index(drop=True)


def main(argv: list[str]) -> int:
    """Build the development dataset from the command-line paths and print its shape as JSON."""
    given = arguments(argv, "long_csv keys_csv cuadro16_csv target_dev_csv test_json out_csv")
    long_csv, keys_csv, cuadro16_csv, target_dev_csv, test_json, out_csv = (Path(a) for a in given)
    locked = locked_codes(test_json)
    target = pd.read_csv(target_dev_csv)
    if target["departamento"].isin(locked).any():
        raise ValueError("the development target holds a test department's rows")
    data = build(to_wide(load_inputs(long_csv, keys_csv)), earlier_rate(cuadro16_csv), target)
    out_path = Path(out_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(out_path, index=False)
    print(json.dumps({"rows": len(data), "columns": len(data.columns)}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
