"""Tests for src/eval_sets.py (M1 T-105, the hard set): synthetic records shaped like extraction/records."""

import json
from pathlib import Path

import pytest

from src import eval_sets

ROOT = Path(__file__).resolve().parents[1]


def test_column_variables_from_the_real_headers():
    cols = eval_sets.column_variables(ROOT / "data" / "ine2002")
    assert cols["A1"][:3] == ["poblacion_total", "hombres", "mujeres"]
    assert cols["A3"][:2] == ["poblacion_locales_particulares", "jefe_hogar"]
    assert cols["A3"][4] == "yerno_nuera"
    assert cols["D1"][4] == "poblacion_colectivos"
    assert cols["C2"][5] == "la_entierran"
    assert cols["D4"][4] == "teja"
    assert len(cols) == 23


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1684", (1684, False)),
        ("  14,605 ", (14605, False)),
        ("1,230?", (1230, True)),
        ("", (None, False)),
        ("?", (None, True)),
        ("0", (0, False)),
    ],
)
def test_parse_answer(text, expected):
    assert eval_sets.parse_answer(text) == expected


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def records(tmp_path):
    r = tmp_path / "records"
    _write(
        r / "manual_read" / "hugo_answers.txt",
        "Read the number inside the red box. Digits only (1,230 -> 1230); add ? if unsure.\n\n"
        "M01:      1684    # p.89, A3 Zacapa, Huité, column 2\n"
        "M02:       855   # p.89, A3 Zacapa, San Diego, column 3\n"
        "M03:   24,051? # p.89\n",
    )
    _write(
        r / "manual_read" / "manual_key.json", {"M01": "A3|Zacapa|9|0", "M02": "A3|Zacapa|7|1", "M03": "A3|Jalapa|1|3"}
    )
    _write(
        r / "manual_read2" / "key.json",
        {
            "H001": {"key": "A3|Zacapa|9|0", "decoy": False, "value": None},
            "H002": {"key": "A3|Zacapa|7|1", "decoy": False, "value": None},
            "H003": {"key": "D1|Retalhuleu|3|4", "decoy": False, "value": None},
            "H004": {"key": "D1|Retalhuleu|3|3", "decoy": True, "value": 77},
            "H005": {"key": "C2|Sacatepéquez|4|8", "decoy": False, "value": None},
            "H006": {"key": "D4|Sololá|9|2", "decoy": False, "value": None},
        },
    )
    _write(
        r / "manual_read2" / "hugo_answers.json",
        {"H001": "1634", "H002": "855", "H003": "0", "H004": "77", "H005": "6"},
    )
    _write(r / "manual_read2" / "hugo_answers_late.json", {"H006": "66"})
    _write(
        r / "manual_read3" / "d1_key.json",
        {
            "D01": {"key": "D1|Retalhuleu|3|4", "decoy": False, "value": None},
            "D02": {"key": "D1|Quetzaltenango|1|3", "decoy": True, "value": 14828},
        },
    )
    _write(r / "manual_read3" / "d1_hugo_answers.json", {"D01": "6", "D02": "14828"})
    return r


COLS = {
    "A3": ["jefe_hogar", "esposo_companero", "hijo", "hijo_hijastro"],
    "C2": [f"c{k}" for k in range(9)],
    "D1": ["d0", "d1", "d2", "d3", "poblacion_colectivos"],
    "D4": ["d0", "d1", "teja"],
}


def _cell(value, estado="verificado: suma de municipios = departamento", page=89, box=None):
    return {"value": value, "estado": estado, "page": page, "box": box}


CELLS = {
    "A3|Zacapa|9|jefe_hogar": _cell(None, "dudoso: sin valor aceptado (página 89, captura)"),
    "A3|Zacapa|7|esposo_companero": _cell(
        855, "verificado A1: dos lectores + suma (página 89, captura; lectura de Hugo, A2)"
    ),
    "A3|Jalapa|1|hijo_hijastro": _cell(24091),
    "D1|Retalhuleu|3|poblacion_colectivos": _cell(
        6, "verificado A1: dos lectores + suma (recaja de columna D1, A3)", page=214, box=[0.4, 0.8, 0.48, 0.81]
    ),
    "D1|Retalhuleu|3|d3": _cell(77, page=214, box=[0.3, 0.8, 0.38, 0.81]),
    "C2|Sacatepéquez|4|c8": _cell(
        0,
        "verificado A1: dos lectores + suma (Hugo releyó 0 en la fila completa, pero ya "
        "sabía que los otros lectores leían 0: no cuenta (A2); relectura con inclinación por fila)",
        page=199,
        box=[0.7, 0.4, 0.75, 0.41],
    ),
    "D4|Sololá|9|teja": _cell(56, page=237, box=[0.5, 0.5, 0.55, 0.51]),
}


def test_load_reads_all_rounds(records):
    reads = eval_sets.load_reads(records)
    assert [(r["round"], r["id"]) for r in reads] == [
        ("r1", "M01"),
        ("r1", "M02"),
        ("r1", "M03"),
        ("r2", "H001"),
        ("r2", "H002"),
        ("r2", "H003"),
        ("r2", "H004"),
        ("r2", "H005"),
        ("r2", "H006"),
        ("r3", "D01"),
        ("r3", "D02"),
    ]
    assert reads[0] == {"round": "r1", "id": "M01", "key": "A3|Zacapa|9|0", "answer": "1684", "decoy": False}
    assert reads[2]["answer"] == "24,051?"
    assert reads[8]["answer"] == "66"  # from the late file
    assert reads[6]["decoy"] is True


def test_exclusion_reasons():
    def read(rnd, key, answer="5", decoy=False):
        return {"round": rnd, "id": "X", "key": key, "answer": answer, "decoy": decoy}

    assert eval_sets.exclusion(read("r2", "A3|Zacapa|9|0", decoy=True), CELLS["A3|Zacapa|9|jefe_hogar"]) == "decoy"
    assert eval_sets.exclusion(read("r2", "A3|Zacapa|9|0"), None) == "no published cell"
    assert (
        eval_sets.exclusion(read("r2", "C2|Sacatepéquez|4|8"), CELLS["C2|Sacatepéquez|4|c8"]) == "the 'no cuenta' cell"
    )
    assert (
        eval_sets.exclusion(read("r2", "D1|Retalhuleu|3|4"), CELLS["D1|Retalhuleu|3|poblacion_colectivos"])
        == "round 2, D1 column 4 box bug (re-read in round 3)"
    )
    assert eval_sets.exclusion(read("r3", "D1|Retalhuleu|3|4"), CELLS["D1|Retalhuleu|3|poblacion_colectivos"]) is None
    assert eval_sets.exclusion(read("r2", "D1|Retalhuleu|3|3"), CELLS["D1|Retalhuleu|3|d3"]) is None  # column 3 is fine
    assert (
        eval_sets.exclusion(read("r2", "A3|Zacapa|9|0", answer=""), CELLS["A3|Zacapa|9|jefe_hogar"])
        == "no answer typed"
    )


def test_hard_set_rules(records):
    rows, excluded = eval_sets.hard_set(eval_sets.load_reads(records), COLS, CELLS)
    by_id = {r["cell_id"]: r for r in rows}
    assert sorted(by_id) == [
        "A3|Jalapa|1|hijo_hijastro",
        "A3|Zacapa|7|esposo_companero",
        "D1|Retalhuleu|3|poblacion_colectivos",
        "D4|Sololá|9|teja",
    ]
    assert by_id["A3|Zacapa|7|esposo_companero"] == {
        "cell_id": "A3|Zacapa|7|esposo_companero",
        "read": "H002",
        "round": "r2",
        "truth": 855,
        "unsure": False,
        "published": 855,
        "differs": False,
        "estado": "verificado A1: dos lectores + suma (página 89, captura; lectura de Hugo, A2)",
        "page": 89,
        "stratum": "page 89",
        "has_box": False,
    }
    jalapa = by_id["A3|Jalapa|1|hijo_hijastro"]
    assert (jalapa["truth"], jalapa["unsure"], jalapa["published"], jalapa["differs"]) == (24051, True, 24091, True)
    d1 = by_id["D1|Retalhuleu|3|poblacion_colectivos"]
    assert (d1["read"], d1["truth"], d1["stratum"], d1["has_box"], d1["differs"]) == ("D01", 6, "other", True, False)
    assert by_id["D4|Sololá|9|teja"]["truth"] == 66
    assert by_id["D4|Sololá|9|teja"]["differs"] is True
    reasons = {(e["read"], e["reason"]) for e in excluded}
    assert reasons == {
        ("M01", "Hugo's answers disagree: [1684, 1634]"),
        ("H001", "Hugo's answers disagree: [1684, 1634]"),
        ("M02", "read again as H002, same answer"),
        ("H003", "round 2, D1 column 4 box bug (re-read in round 3)"),
        ("H004", "decoy"),
        ("H005", "the 'no cuenta' cell"),
        ("D02", "decoy"),
    }
    assert len(excluded) == 7
    assert len(rows) + len(excluded) == 11


def test_main_writes_both_files(records, tmp_path, capsys):
    index = tmp_path / "index.jsonl"
    index.write_text(
        "".join(json.dumps({"cell_id": k, **v}, ensure_ascii=False) + "\n" for k, v in CELLS.items()), encoding="utf-8"
    )
    ine = tmp_path / "ine"
    ine.mkdir()
    for code, cols in COLS.items():
        (ine / f"cuadro_{code}_departamentos.csv").write_text("departamento," + ",".join(cols) + "\n", encoding="utf-8")
    out, out_ex = tmp_path / "eval" / "hard.jsonl", tmp_path / "eval" / "excluded.jsonl"
    assert eval_sets.main([str(records), str(ine), str(index), str(out), str(out_ex)]) == 0
    assert json.loads(capsys.readouterr().out) == {"hard_set": 4, "excluded": 7, "differs": 2}
    assert len(out.read_text(encoding="utf-8").splitlines()) == 4
    assert "Sololá" in out.read_text(encoding="utf-8")
    assert len(out_ex.read_text(encoding="utf-8").splitlines()) == 7
