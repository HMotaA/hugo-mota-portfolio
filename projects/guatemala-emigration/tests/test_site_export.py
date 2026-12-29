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


def seed_manifest_and_desk(root: Path) -> None:
    """Writes the synthetic municipality names, manifest, size and desk inputs under root."""
    (root / "data" / "crosswalk").mkdir(parents=True, exist_ok=True)
    codes = [101, 102, 103, 201, 301]
    pd.DataFrame({"code": codes, "name": [f"Muni {c}" for c in codes], "p18": 1}).to_csv(
        root / se.NAME_TABLE, index=False
    )
    (root / "reports" / "emigrantes").mkdir(parents=True, exist_ok=True)
    (root / "reports" / "robustez").mkdir(parents=True, exist_ok=True)
    MANIFEST.to_csv(root / se.MANIFEST_TABLE, index=False)
    SIZE.to_csv(root / se.SIZE_TABLE, index=False)
    write_desk(root, [("q1", "numeric"), ("q2", "trap_small")])


def test_main_writes_both_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    seed_manifest_and_desk(tmp_path)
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
    assert {m["nombre"] for m in brecha["municipios"]} == {None}
    manifiesto = json.loads((out / "manifiesto.json").read_text(encoding="utf-8"))
    assert manifiesto == se.manifest(MANIFEST, SIZE)
    mesa = json.loads((out / "mesa.json").read_text(encoding="utf-8"))
    assert [r["qid"] for r in mesa["respuestas"]] == ["q1", "q2"]
    assert sorted(p.name for p in out.iterdir()) == [
        "anios.json",
        "brecha.json",
        "manifiesto.json",
        "mesa.json",
        "tablero.json",
    ]


def test_main_names_come_from_the_official_codes(tmp_path: Path) -> None:
    seed_manifest_and_desk(tmp_path)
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


MUNI_NAMES = {101: "Guatemala", 1301: "Huehuetenango", 1501: "Salamá", 1702: "San José", 2201: "Jutiapa"}


def test_gap_constants() -> None:
    assert se.NAME_TABLE == "data/crosswalk/growth_check.csv"
    assert se.GAP_LEVEL == 90
    assert se.CLASSES == {"mas": "more", "menos": "less", "ninguno": "none"}


def test_gap_names_only_the_municipalities_shown_as_more_or_less() -> None:
    # 1702 is suppressed and carries a class in the source table: it gets neither a class nor a name.
    g = se.gap(gap_rows(), MUNI_NAMES)
    assert g["nivel"] == 90
    assert g["municipios"] == [
        {"id": 101, "nombre": "Guatemala", "clase": "less", "prueba": False},
        {"id": 1301, "nombre": "Huehuetenango", "clase": "more", "prueba": False},
        {"id": 1501, "nombre": None, "clase": "none", "prueba": False},
        {"id": 1702, "nombre": None, "clase": None, "prueba": False},
        {"id": 2201, "nombre": None, "clase": "none", "prueba": True},
    ]
    assert g["conteos"] == {"more": 1, "less": 1, "none": 2, "hidden": 1}


def test_gap_fails_loudly_on_an_unknown_class() -> None:
    rows = gap_rows()
    rows.loc[0, "marca"] = "otra"
    with pytest.raises(KeyError):
        se.gap(rows, MUNI_NAMES)


def test_gap_fails_loudly_on_a_shown_municipality_without_a_name() -> None:
    with pytest.raises(KeyError):
        se.gap(gap_rows(), {101: "Guatemala"})


# Manifest and desk (B-096): synthetic tables shaped like reports/emigrantes/emigrantes_sexo_edad.csv and
# reports/robustez/sin_reagregar_comparacion.csv (which repeats some terms), and a two-answer recorded run.
MANIFEST = pd.DataFrame(
    {
        "sexo": ["hombre", "mujer", "mujer"],
        "edad": ["<15", "18-29", "45+"],
        "2008-2012": [891.0, 4293.0, None],
        "2013-2018": [5597.0, 11924.0, 1221.0],
        "no_declarado": [687.0, 1232.0, 422.0],
    }
)
SIZE = pd.DataFrame(
    {
        "termino": ["edad_15-17", "size_b3-4", "size_b5-6", "size_b3-4", "size_b7+"],
        "or_con": [2.0, 4.57144887607927, 7.34295330991105, 4.57144887607927, 7.23513293754854],
        "or_con_inf": [1.9, 4.42416951681522, 7.10701266034889, 4.42416951681522, 6.99458202388786],
        "or_con_sup": [2.1, 4.72363112380245, 7.58672678499023, 4.72363112380245, 7.48395664604748],
        "or_sin": [1.0, 0.638888587299094, 0.428893586461295, 0.638888587299094, 0.150707012162379],
        "or_sin_inf": [0.9, 0.628407586654949, 0.421020201967269, 0.628407586654949, 0.14708068229543],
        "or_sin_sup": [1.1, 0.649544397058908, 0.436914208981195, 0.649544397058908, 0.154422750564145],
    }
)


def write_desk(root: Path, answers: list[tuple[str, str]], file_qids: dict[str, str] | None = None) -> None:
    """Writes agent/recorded/index.json and one answer file per (qid, kind); file_qids overrides a file's qid."""
    folder = root / "agent" / "recorded"
    folder.mkdir(parents=True, exist_ok=True)
    entries = []
    for qid, kind in answers:
        entries.append(
            {
                "qid": qid,
                "kind": kind,
                "question": f"Question {qid}?",
                "run": "sealed, 2026-12-19",
                "file": f"agent/recorded/{qid}.json",
            }
        )
        record = {
            "schema_version": "1.0",
            "answer_id": f"a-{qid}",
            "qid": (file_qids or {}).get(qid, qid),
            "as_of": "2026-12-19",
            "pipeline": {"model": "m", "tool_calls": 1, "recorded": True},
            "language": "en",
            "refused": kind.startswith("trap"),
            "refusal_reason": "small_cell" if kind.startswith("trap") else None,
            "closest_honest_answer": None,
            "answer_short": f"Answer {qid}.",
            "claims": [{"text": f"Claim {qid}.", "citation_ids": ["C1"], "numbers_checked": True}],
            "citations": [
                {
                    "id": "C1",
                    "kind": "table_row",
                    "source": "published tables",
                    "locator": "SELECT 1",
                    "page": None,
                    "crop": None,
                    "status": None,
                }
            ],
        }
        (folder / f"{qid}.json").write_text(json.dumps(record), encoding="utf-8")
    index = {"note": "2 answers recorded (4 of 7 bars missed).", "answers": entries}
    (folder / "index.json").write_text(json.dumps(index), encoding="utf-8")
    metrics = {"citation": {"pass": False}, "suppressed": {"pass": True}, "a_bar": {"pass": False}}
    (root / "results" / "agent").mkdir(parents=True, exist_ok=True)
    (root / se.DESK_SCORES).write_text(json.dumps({"metrics": metrics}), encoding="utf-8")


def test_manifest_constants() -> None:
    assert se.MANIFEST_TABLE == "reports/emigrantes/emigrantes_sexo_edad.csv"
    assert se.SIZE_TABLE == "reports/robustez/sin_reagregar_comparacion.csv"
    assert se.DESK_INDEX == "agent/recorded/index.json"
    assert se.PERIODS == ["2008-2012", "2013-2018", "no_declarado"]
    assert se.DEV_DEPARTMENTS == 18
    assert se.SIGNIFICANT == 3


def test_significant_rounds_to_three_digits() -> None:
    assert se.significant(7.34295330991105) == 7.34
    assert se.significant(0.150707012162379) == 0.151
    assert se.significant(0.649544397058908) == 0.65
    assert se.significant(12.345) == 12.3
    assert se.significant(7.0) == 7.0
    assert isinstance(se.significant(7.0), float)


def test_manifest_groups_keep_order_and_hide_missing_counts() -> None:
    m = se.manifest(MANIFEST, SIZE)
    assert m["departamentos"] == 18
    assert m["periodos"] == ["2008-2012", "2013-2018", "no_declarado"]
    assert m["grupos"] == [
        {"sexo": "hombre", "edad": "<15", "conteos": [891, 5597, 687]},
        {"sexo": "mujer", "edad": "18-29", "conteos": [4293, 11924, 1232]},
        {"sexo": "mujer", "edad": "45+", "conteos": [None, 1221, 422]},
    ]
    assert all(type(c) is int for g in m["grupos"] for c in g["conteos"] if c is not None)


def test_manifest_size_rows_are_the_distinct_size_terms_in_file_order() -> None:
    assert se.manifest(MANIFEST, SIZE)["tamano"] == [
        {"banda": "3-4", "con": [4.57, 4.42, 4.72], "sin": [0.639, 0.628, 0.65]},
        {"banda": "5-6", "con": [7.34, 7.11, 7.59], "sin": [0.429, 0.421, 0.437]},
        {"banda": "7+", "con": [7.24, 6.99, 7.48], "sin": [0.151, 0.147, 0.154]},
    ]


def test_desk_names_the_missed_bars_and_carries_the_editors_note(tmp_path: Path) -> None:
    write_desk(tmp_path, [("q1", "numeric"), ("q2", "scan")])
    path = tmp_path / se.DESK_INDEX
    index = json.loads(path.read_text(encoding="utf-8"))
    index["answers"][1]["editor_note"] = "Only 18 departments."
    path.write_text(json.dumps(index), encoding="utf-8")
    d = se.desk(tmp_path)
    assert d["barras_fallidas"] == ["citation", "a_bar"]
    assert [r["nota_editor"] for r in d["respuestas"]] == [None, "Only 18 departments."]


def test_desk_joins_index_and_answer_files_in_index_order(tmp_path: Path) -> None:
    write_desk(tmp_path, [("q9", "trap_causal"), ("q1", "numeric")])
    d = se.desk(tmp_path)
    assert d["nota"] == "2 answers recorded (4 of 7 bars missed)."
    assert [r["qid"] for r in d["respuestas"]] == ["q9", "q1"]
    first = d["respuestas"][0]
    assert list(first) == [
        "qid",
        "kind",
        "question",
        "run",
        "nota_editor",
        "refused",
        "refusal_reason",
        "closest_honest_answer",
        "answer_short",
        "claims",
        "citations",
    ]
    assert first["kind"] == "trap_causal"
    assert first["question"] == "Question q9?"
    assert first["refused"] is True
    assert first["refusal_reason"] == "small_cell"
    assert d["respuestas"][1]["answer_short"] == "Answer q1."
    assert d["respuestas"][1]["citations"][0]["locator"] == "SELECT 1"


def test_desk_refuses_an_answer_file_for_another_question(tmp_path: Path) -> None:
    write_desk(tmp_path, [("q1", "numeric")], file_qids={"q1": "q2"})
    with pytest.raises(ValueError, match=r"answer file agent/recorded/q1\.json has qid q2, index says q1"):
        se.desk(tmp_path)


def test_source_tables_are_the_published_ones() -> None:
    """Catches the map or the year chart being read from another table."""
    assert se.GAP_MAP == "reports/gap_map.csv"
    assert se.YEAR_TABLE == "reports/emigrantes/emigrantes_departamento_anio.csv"


def test_board_band_uses_the_unrounded_share() -> None:
    """Catches a band taken from the rounded share: 4.996% shows as 5.0 but is still under the break at 5."""
    row = se.board(gap([(101, 1, 49960.0, 1_000_000)]), NAMES)["departamentos"][0]
    assert row["porcentaje"] == 5.0
    assert row["banda"] == 3


def test_years_keep_each_count_under_its_label_in_an_unsorted_table() -> None:
    """Catches counts in sorted order under labels in file order, which puts them in the wrong year."""
    y = se.years(year_table({(1, "no_declarado"): 30, (1, "2008"): 12}))
    assert y["anios"] == ["no_declarado", "2008"]
    assert y["departamentos"] == [{"id": 1, "conteos": [30, 12]}]
