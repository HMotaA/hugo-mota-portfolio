"""Tests for src/site_export.py (M8 T-804, B-079). Synthetic tables only."""

import json
from pathlib import Path

import pandas as pd
import pytest

from src import site_export as se

NAMES = {1: "Uno", 2: "Dos", 3: "Tres", 4: "Cuatro"}


def gap(rows: list[tuple[int, int, float | None, int]]) -> pd.DataFrame:
    """A gap_map-shaped table: muni_2002, departamento, y (None = suppressed), n."""
    return pd.DataFrame(rows, columns=["muni_2002", "departamento", "y", "n"]).astype({"y": "float64"})


# National over published rows: (40 + 50 + 300 + 20) / (1000 + 1000 + 4000 + 4000) = 410 / 10000 = 4.10%.
GAP = gap(
    [
        (101, 1, 40.0, 1000),
        (102, 1, 50.0, 1000),  # department 1: 90 / 2000 = 4.50% (near)
        (103, 1, None, 5000),  # suppressed: out of every sum
        (201, 2, 300.0, 4000),  # department 2: 7.50% (above)
        (301, 3, 20.0, 4000),  # department 3: 0.50% (below)
    ]
)


def test_constants() -> None:
    assert se.BREAKS == [2.0, 3.0, 5.0, 7.0]
    assert se.NEAR_POINTS == 1.0
    assert se.DECIMALS == 2


def test_status_bounds_are_inclusive_for_near() -> None:
    assert se.status(5.0, 4.0) == "near"
    assert se.status(3.0, 4.0) == "near"
    assert se.status(5.0001, 4.0) == "above"
    assert se.status(2.9999, 4.0) == "below"


def test_board_uses_published_municipalities_only() -> None:
    b = se.board(GAP, NAMES)
    assert b["nacional"] == {"hogares": 10000, "hogares_emigrante": 410, "porcentaje": 4.1}
    first = b["departamentos"][0]
    assert first == {
        "id": 2,
        "nombre": "Dos",
        "hogares": 4000,
        "hogares_emigrante": 300,
        "porcentaje": 7.5,
        "estado": "above",
        "banda": 5,
    }
    one = next(r for r in b["departamentos"] if r["id"] == 1)
    assert one["hogares"] == 2000
    assert one["hogares_emigrante"] == 90
    assert one["estado"] == "near"
    assert one["banda"] == 3


def test_board_order_status_and_bands() -> None:
    b = se.board(GAP, NAMES)
    assert [r["id"] for r in b["departamentos"]] == [2, 1, 3]
    assert [r["estado"] for r in b["departamentos"]] == ["above", "near", "below"]
    assert [r["banda"] for r in b["departamentos"]] == [5, 3, 1]
    assert b["cortes"] == [2.0, 3.0, 5.0, 7.0]
    assert b["cerca_puntos"] == 1.0


def test_board_band_edges_and_ties() -> None:
    g = gap([(101, 1, 20.0, 1000), (201, 2, 70.0, 1000), (301, 3, 30.0, 1000), (401, 4, 30.0, 1000)])
    b = se.board(g, NAMES)
    band = {r["id"]: r["banda"] for r in b["departamentos"]}
    assert band == {1: 2, 2: 5, 3: 3, 4: 3}
    assert [r["id"] for r in b["departamentos"]] == [2, 3, 4, 1]


def test_board_status_uses_unrounded_shares() -> None:
    # Department 2 at 5.0049% and the nation at 3.9951% are 1.0098 points apart: above. Rounded to 2 decimals they
    # would read 5.0 and 4.0, exactly 1 point apart, which is near.
    b = se.board(gap([(101, 1, 29853.0, 1_000_000), (201, 2, 50049.0, 1_000_000)]), NAMES)
    assert b["nacional"]["porcentaje"] == 4.0
    two = next(r for r in b["departamentos"] if r["id"] == 2)
    assert two["porcentaje"] == 5.0
    assert two["estado"] == "above"


def year_table(rows: dict[tuple[int, str], int | None]) -> pd.DataFrame:
    """A long year table with the two given departments and three year labels."""
    data = [(d, a, v) for (d, a), v in rows.items()]
    t = pd.DataFrame(data, columns=["departamento", "anio", "emigrantes"])
    t["emigrantes"] = t["emigrantes"].astype("Int64")
    return t


def test_years_order_hidden_and_national() -> None:
    t = year_table(
        {
            (1, "2008"): 12,
            (1, "2009"): None,
            (1, "no_declarado"): 30,
            (2, "2008"): 40,
            (2, "2009"): 11,
            (2, "no_declarado"): 15,
        }
    )
    y = se.years(t)
    assert y["anios"] == ["2008", "2009", "no_declarado"]
    assert y["departamentos"] == [{"id": 1, "conteos": [12, None, 30]}, {"id": 2, "conteos": [40, 11, 15]}]
    assert y["nacional"] == [52, None, 45]


def test_write_json_refuses_nan_and_keeps_accents(tmp_path: Path) -> None:
    path = tmp_path / "a" / "b.json"
    se.write_json({"nombre": "Sacatepéquez"}, path)
    text = path.read_text(encoding="utf-8")
    assert text == '{\n "nombre": "Sacatepéquez"\n}\n'
    with pytest.raises(ValueError, match="Out of range float"):
        se.write_json({"x": float("nan")}, tmp_path / "c.json")


def test_main_writes_both_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "reports" / "emigrantes").mkdir(parents=True)
    g = GAP.assign(conjunto="desarrollo", observado=1.0, marca="ninguno")
    g.to_csv(tmp_path / se.GAP_MAP, index=False)
    year_table({(1, "2008"): 12, (2, "2008"): 40, (3, "2008"): 20}).to_csv(tmp_path / se.YEAR_TABLE, index=False)
    out = tmp_path / "out"
    assert se.main([str(tmp_path), str(out)]) == 0
    tab = json.loads((out / "tablero.json").read_text(encoding="utf-8"))
    yrs = json.loads((out / "anios.json").read_text(encoding="utf-8"))
    assert [r["id"] for r in tab["departamentos"]] == [2, 1, 3]
    assert yrs["nacional"] == [72]
    assert json.loads(capsys.readouterr().out) == {"departamentos": 3, "above": 1, "near": 1, "below": 1}
    brecha = json.loads((out / "brecha.json").read_text(encoding="utf-8"))
    assert brecha["conteos"] == {"more": 0, "less": 0, "none": 4, "hidden": 1}


def test_main_names_come_from_the_official_codes(tmp_path: Path) -> None:
    (tmp_path / "reports" / "emigrantes").mkdir(parents=True)
    GAP.assign(conjunto="prueba", marca="mas").to_csv(tmp_path / se.GAP_MAP, index=False)
    year_table({(1, "2008"): 12}).to_csv(tmp_path / se.YEAR_TABLE, index=False)
    se.main([str(tmp_path), str(tmp_path / "o")])
    tab = json.loads((tmp_path / "o" / "tablero.json").read_text(encoding="utf-8"))
    assert {r["id"]: r["nombre"] for r in tab["departamentos"]} == {2: "El Progreso", 1: "Guatemala", 3: "Sacatepéquez"}


def test_main_rejects_wrong_argument_count() -> None:
    with pytest.raises(ValueError, match="usage: site_export"):
        se.main(["one"])


def test_board_orders_by_unrounded_share() -> None:
    # 4.001% and 4.004% both round to 4.0; the higher unrounded share comes first even with the higher code.
    b = se.board(gap([(101, 1, 4001.0, 100_000), (201, 2, 4004.0, 100_000)]), NAMES)
    assert [r["porcentaje"] for r in b["departamentos"]] == [4.0, 4.0]
    assert [r["id"] for r in b["departamentos"]] == [2, 1]


def gap_rows() -> pd.DataFrame:
    """Five municipalities out of order: one of each class, one suppressed with a class, one in a test department."""
    return pd.DataFrame(
        {
            "muni_2002": [1301, 101, 2201, 1702, 1501],
            "conjunto": ["desarrollo", "desarrollo", "prueba", "desarrollo", "desarrollo"],
            "y": [500.0, 40.0, 30.0, None, 12.0],
            "marca": ["mas", "menos", "ninguno", "menos", "ninguno"],
        }
    )


def test_gap_constants() -> None:
    assert se.GAP_LEVEL == 90
    assert se.CLASSES == {"mas": "more", "menos": "less", "ninguno": "none"}


def test_gap_hides_the_class_of_suppressed_municipalities() -> None:
    g = se.gap(gap_rows())
    assert g["nivel"] == 90
    assert g["municipios"] == [
        {"id": 101, "clase": "less", "prueba": False},
        {"id": 1301, "clase": "more", "prueba": False},
        {"id": 1501, "clase": "none", "prueba": False},
        {"id": 1702, "clase": None, "prueba": False},
        {"id": 2201, "clase": "none", "prueba": True},
    ]
    assert g["conteos"] == {"more": 1, "less": 1, "none": 2, "hidden": 1}


def test_gap_fails_loudly_on_an_unknown_class() -> None:
    rows = gap_rows()
    rows.loc[0, "marca"] = "otra"
    with pytest.raises(KeyError):
        se.gap(rows)
