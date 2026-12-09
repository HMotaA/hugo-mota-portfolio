"""Acceptance tests for src/target2018.py (brief B-001). Do not edit."""

import csv
import json
import os
from pathlib import Path

import pandas as pd
import pytest

from src import target2018 as t

HERE = Path(__file__).resolve().parent.parent
RAW = Path(os.environ.get("CENSO2018_DIR", "/Users/hm/Documents/Datos Guatemala/db_csv_"))
BOM = "﻿"

HOGAR_HEAD = (
    "DEPARTAMENTO,MUNICIPIO,COD_MUNICIPIO,LUGAR_POBLADO,NOMBRE_LUGAR_POBLADO,NUM_VIVIENDA,NUM_HOGAR,ZONA,AREA,"
    "PCH1,PEI1,PEI2,PEI2_E,TOTAL_PE"
)
# muni, viv, hogar, pei1, pei2, pei2_e  (blank PEI2/PEI2_E when PEI1 = 2, as in the real file)
HOGAR_ROWS = [
    (101, 1, 1, "1", "1", "1"),    # A: emigrant 2010
    (101, 2, 1, "1", "1", "1"),    # B: emigrant 2008 only
    (101, 3, 1, "1", "2", "1"),    # C: emigrant 2005, one more without details
    (101, 4, 1, "1", "1", "1"),    # D: emigrant with year 9999
    (101, 5, 1, "2", " ", " "),    # E: no emigrant
    (507, 1, 1, "1", "1", "1"),    # H: same viv/hogar as A, other municipality; emigrant 2007
    (514, 5, 1, "1", "1", "0"),    # I: Sipacate (new -> 507), emigrant without details
    (1218, 7, 2, "1", "1", "1"),   # F: Ocos (test department 12), emigrant 2015
    (1230, 7, 2, "1", "2", "2"),   # G: La Blanca (new -> 1218), same viv/hogar as F; emigrants 2012, 2016
]
MIGR_HEAD = "DEPARTAMENTO,MUNICIPIO,COD_MUNICIPIO,ZONA,AREA,NUM_VIVIENDA,NUM_HOGAR,ID_EMIGRACION,PEI3,PEI4,PEI5"
MIGR_ROWS = [(101, 1, 1, 2010), (101, 2, 1, 2008), (101, 3, 1, 2005), (101, 4, 1, 9999), (507, 1, 1, 2007),
             (1218, 7, 2, 2015), (1230, 7, 2, 2012), (1230, 7, 2, 2016)]

EXPECTED = pd.DataFrame(
    [
        # muni_2002, dep, hogares, pei1, h08, h09, upper, e08, e9999, sin_detalle
        (101, 1, 5, 4, 2, 1, 4, 2, 1, 1),
        (507, 5, 2, 2, 0, 0, 1, 0, 0, 1),
        (1218, 12, 2, 2, 2, 2, 2, 3, 0, 0),
    ],
    columns=t.COLUMNS,
).astype("int64")


@pytest.fixture()
def files(tmp_path: Path) -> dict[str, Path]:
    """Write fixture files shaped like the real census files (UTF-8 BOM, extra columns, blank answers)."""
    hogar = tmp_path / "HOGAR_BDP.csv"
    lines = [BOM + HOGAR_HEAD]
    for m, v, h, p1, p2, p2e in HOGAR_ROWS:
        lines.append(f"{m // 100},{m},{m % 100},{m}001,Lugar \"X\",{v},{h},1,1,1,{p1},{p2},{p2e},3")
    hogar.write_text("\n".join(lines) + "\n", encoding="utf-8")
    migr = tmp_path / "MIGRACION_BDP.csv"
    mlines = [BOM + MIGR_HEAD]
    for i, (m, v, h, y) in enumerate(MIGR_ROWS):
        mlines.append(f"{m // 100},{m},{m % 100},1,1,{v},{h},{i + 1},1,25,{y}")
    migr.write_text("\n".join(mlines) + "\n", encoding="utf-8")
    test_json = tmp_path / "test_departments.json"
    test_json.write_text(json.dumps({"test_departments": ["San Marcos"]}), encoding="utf-8")
    return {"hogar": hogar, "migr": migr, "cross": HERE / "data/crosswalk/crosswalk_2018_to_2002.csv",
            "test": test_json, "dev": tmp_path / "out/dev.csv", "sealed": tmp_path / "sealed/test.csv"}


def test_load_households_types_and_blanks(files: dict[str, Path]) -> None:
    """Blank PEI2/PEI2_E become 0; every column is int64; the BOM does not leak into names."""
    h = t.load_households(files["hogar"])
    assert list(h.columns) == ["muni", "viv", "hogar", "pei1", "pei2", "pei2_e"]
    assert all(str(d) == "int64" for d in h.dtypes)
    assert len(h) == len(HOGAR_ROWS)
    row_e = h[(h.muni == 101) & (h.viv == 5)].iloc[0]
    assert (row_e.pei1, row_e.pei2, row_e.pei2_e) == (2, 0, 0)


def test_load_emigrants(files: dict[str, Path]) -> None:
    """One row per listed emigrant, four int64 columns."""
    e = t.load_emigrants(files["migr"])
    assert list(e.columns) == ["muni", "viv", "hogar", "year"]
    assert all(str(d) == "int64" for d in e.dtypes)
    assert sorted(e["year"].tolist()) == sorted(y for *_, y in MIGR_ROWS)


def test_parent_codes_real_crosswalk() -> None:
    """The committed crosswalk maps the 9 new municipalities to parents in the same department."""
    p = t.parent_codes(HERE / "data/crosswalk/crosswalk_2018_to_2002.csv")
    assert p == {514: 507, 1021: 1002, 1230: 1218, 1332: 1302, 1333: 1322, 1617: 1613, 1713: 1705, 1714: 1708,
                 1911: 1901}


def test_aggregate_matches_hand_count(files: dict[str, Path]) -> None:
    """Flags and sums equal the hand-computed table exactly (windows, 9999, missing details, parents, key clash)."""
    flags = t.household_flags(t.load_households(files["hogar"]), t.load_emigrants(files["migr"]),
                              t.parent_codes(files["cross"]))
    assert len(flags) == len(HOGAR_ROWS)
    got = t.aggregate(flags)
    pd.testing.assert_frame_equal(got, EXPECTED)


def test_split_and_write_seals_test_rows(files: dict[str, Path]) -> None:
    """Test-department rows go only to the sealed file; the returned totals cover development rows only."""
    out = t.split_and_write(EXPECTED, {12}, files["dev"], files["sealed"])
    dev = pd.read_csv(files["dev"])
    sealed = pd.read_csv(files["sealed"])
    assert list(dev.columns) == t.COLUMNS and list(sealed.columns) == t.COLUMNS
    assert sorted(dev["muni_2002"]) == [101, 507] and sealed["muni_2002"].tolist() == [1218]
    assert out == {"municipios_dev": 2, "municipios_test": 1, "hogares_dev": 7, "hogares_emig_2008_2018_dev": 2}


def test_main_prints_development_totals_only(files: dict[str, Path], capsys: pytest.CaptureFixture[str]) -> None:
    """The CLI prints one JSON line with development totals and nothing from the sealed rows."""
    args = [str(files[k]) for k in ("hogar", "migr", "cross", "test", "dev", "sealed")]
    assert t.main(args) == 0
    printed = capsys.readouterr().out.strip()
    assert json.loads(printed) == {"municipios_dev": 2, "municipios_test": 1, "hogares_dev": 7,
                                   "hogares_emig_2008_2018_dev": 2}
    assert "1218" not in printed
    with files["dev"].open(encoding="utf-8") as f:
        assert [r["muni_2002"] for r in csv.DictReader(f)] == ["101", "507"]


@pytest.mark.skipif(not (RAW / "HOGAR_BDP.csv").exists(), reason="2018 census files not on this machine")
def test_real_data_invariants(tmp_path: Path) -> None:
    """On the real files: 331 municipalities, every household kept once, totals that match the raw answers."""
    flags = t.household_flags(t.load_households(RAW / "HOGAR_BDP.csv"), t.load_emigrants(RAW / "MIGRACION_BDP.csv"),
                              t.parent_codes(HERE / "data/crosswalk/crosswalk_2018_to_2002.csv"))
    table = t.aggregate(flags)
    assert len(table) == 331
    assert int(table["hogares"].sum()) == 3_275_931
    assert int(table["hogares_pei1"].sum()) == 194_979
    assert int(table["emigrantes_9999"].sum()) == 12_368
    assert int(table["emigrantes_sin_detalle"].sum()) == 301_069 - 242_203
    assert (table["hogares_emig_2009_2018"] <= table["hogares_emig_2008_2018"]).all()
    assert (table["hogares_emig_2008_2018"] <= table["hogares_emig_cota_sup"]).all()
    assert (table["hogares_emig_cota_sup"] <= table["hogares_pei1"]).all()
