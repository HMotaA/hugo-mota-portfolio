"""Build the 2018 emigration target per municipality: households with an emigrant in 2008-2018 plus bounds."""

import csv
import json
import sys
from pathlib import Path

import pandas as pd

from src.cli import arguments

KEY = ["muni", "viv", "hogar"]
UNKNOWN_YEAR = 9999
DEPT_CODES = {
    "Guatemala": 1, "El Progreso": 2, "Sacatepéquez": 3, "Chimaltenango": 4, "Escuintla": 5, "Santa Rosa": 6,
    "Sololá": 7, "Totonicapán": 8, "Quetzaltenango": 9, "Suchitepéquez": 10, "Retalhuleu": 11, "San Marcos": 12,
    "Huehuetenango": 13, "Quiché": 14, "Baja Verapaz": 15, "Alta Verapaz": 16, "Petén": 17, "Izabal": 18,
    "Zacapa": 19, "Chiquimula": 20, "Jalapa": 21, "Jutiapa": 22,
}
COLUMNS = [
    "muni_2002", "departamento", "hogares", "hogares_pei1", "hogares_emig_2008_2018", "hogares_emig_2009_2018",
    "hogares_emig_cota_sup", "emigrantes_2008_2018", "emigrantes_9999", "emigrantes_sin_detalle",
]


def load_households(path: Path) -> pd.DataFrame:
    """Read the household file, coerce the key and PEI columns to int64, treating blanks as 0."""
    h = pd.read_csv(path, usecols=["MUNICIPIO", "NUM_VIVIENDA", "NUM_HOGAR", "PEI1", "PEI2", "PEI2_E"], dtype=str,
                    encoding="utf-8-sig")
    h = h.rename(columns={"MUNICIPIO": "muni", "NUM_VIVIENDA": "viv", "NUM_HOGAR": "hogar",
                          "PEI1": "pei1", "PEI2": "pei2", "PEI2_E": "pei2_e"})
    for col in ["muni", "viv", "hogar", "pei1", "pei2", "pei2_e"]:
        h[col] = pd.to_numeric(h[col].str.strip().replace("", "0"), errors="raise").astype("int64")
    return h[["muni", "viv", "hogar", "pei1", "pei2", "pei2_e"]]


def load_emigrants(path: Path) -> pd.DataFrame:
    """Read the emigrant file as four int64 columns: muni, viv, hogar, year."""
    e = pd.read_csv(path, usecols=["MUNICIPIO", "NUM_VIVIENDA", "NUM_HOGAR", "PEI5"], dtype="int64",
                    encoding="utf-8-sig")
    return e.rename(columns={"MUNICIPIO": "muni", "NUM_VIVIENDA": "viv", "NUM_HOGAR": "hogar",
                             "PEI5": "year"})[["muni", "viv", "hogar", "year"]]


def parent_codes(crosswalk_path: Path) -> dict[int, int]:
    """Read the 2018-to-2002 crosswalk into {cod_2018: cod_padre_2018}."""
    with open(crosswalk_path, encoding="utf-8") as f:
        return {int(row["cod_2018"]): int(row["cod_padre_2018"]) for row in csv.DictReader(f)}


def household_flags(households: pd.DataFrame, emigrants: pd.DataFrame, parents: dict[int, int]) -> pd.DataFrame:
    """Flag each household with emigrant-window counts, the upper bound, and its 2002 municipality."""
    e = emigrants.copy()
    e["w08"] = e["year"].between(2008, 2018)
    e["w09"] = e["year"].between(2009, 2018)
    e["unk"] = e["year"] == UNKNOWN_YEAR
    counts = e.groupby(KEY, sort=False)[["w08", "w09", "unk"]].sum().rename(
        columns={"w08": "n08", "w09": "n09", "unk": "n_unk"})
    lost = len(counts.index.difference(pd.MultiIndex.from_frame(households[KEY])))
    if lost:
        raise ValueError(f"{lost} households of the emigrant file are not in the household file")
    merged = households.merge(counts, on=KEY, how="left", validate="one_to_one")
    for col in ["n08", "n09", "n_unk"]:
        merged[col] = merged[col].fillna(0).astype("int64")
    merged["any08"] = merged["n08"] > 0
    merged["any09"] = merged["n09"] > 0
    merged["sin_detalle"] = (merged["pei2"] - merged["pei2_e"]).clip(lower=0)
    merged["upper"] = merged["any08"] | (merged["pei1"] == 1) & (merged["n_unk"] > 0) | \
        ((merged["pei1"] == 1) & (merged["sin_detalle"] > 0))
    merged["muni_2002"] = merged["muni"].map(lambda m: parents.get(m, m)).astype("int64")
    merged["departamento"] = merged["muni_2002"] // 100
    return merged


def aggregate(flags: pd.DataFrame) -> pd.DataFrame:
    """Group flagged households by 2002 municipality into the target table with COLUMNS in order."""
    g = flags.groupby(["muni_2002", "departamento"], sort=True)
    table = g.agg(
        hogares=("muni", "size"),
        hogares_pei1=("pei1", lambda s: int((s == 1).sum())),
        hogares_emig_2008_2018=("any08", "sum"),
        hogares_emig_2009_2018=("any09", "sum"),
        hogares_emig_cota_sup=("upper", "sum"),
        emigrantes_2008_2018=("n08", "sum"),
        emigrantes_9999=("n_unk", "sum"),
        emigrantes_sin_detalle=("sin_detalle", "sum"),
    ).reset_index()
    table = table[COLUMNS].sort_values("muni_2002").reset_index(drop=True).astype("int64")
    return table


def split_and_write(table: pd.DataFrame, test_depts: set[int], dev_path: Path, sealed_path: Path) -> dict[str, int]:
    """Write test-department rows to the sealed file and the rest to dev, returning development totals."""
    test = table["departamento"].isin(test_depts)
    dev_path.parent.mkdir(parents=True, exist_ok=True)
    sealed_path.parent.mkdir(parents=True, exist_ok=True)
    table[~test].to_csv(dev_path, index=False)
    table[test].to_csv(sealed_path, index=False)
    return {
        "municipios_dev": int((~test).sum()),
        "municipios_test": int(test.sum()),
        "hogares_dev": int(table.loc[~test, "hogares"].sum()),
        "hogares_emig_2008_2018_dev": int(table.loc[~test, "hogares_emig_2008_2018"].sum()),
    }


def main(argv: list[str]) -> int:
    """CLI entry point: build the target table, split it, print development totals as one JSON line."""
    given = arguments(argv, "hogar_csv migracion_csv crosswalk_csv test_json dev_out sealed_out")
    hogar_csv, migracion_csv, crosswalk_csv, test_json, dev_out, sealed_out = (Path(p) for p in given)
    names = json.loads(test_json.read_text(encoding="utf-8"))["test_departments"]
    codes = {DEPT_CODES[n] for n in names}
    table = aggregate(household_flags(load_households(hogar_csv), load_emigrants(migracion_csv),
                                       parent_codes(crosswalk_csv)))
    print(json.dumps(split_and_write(table, codes, dev_out, sealed_out)))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
