"""Plants for scripts/check_site_data.py on the real committed site data (T-804)."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "public" / "data"
SCRIPT = ROOT / "scripts" / "check_site_data.py"
sys.path.insert(0, str(ROOT / "scripts"))
import check_site_data as csd  # noqa: E402


def committed(name: str) -> dict:
    """A committed site data file."""
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def run(tmp: Path, tab: dict, yrs: dict, gap: dict | None = None, **over: dict) -> subprocess.CompletedProcess[str]:
    """Write the files to tmp (the committed ones unless given; `over` may name man, desk or hz) and run the check."""
    brecha = gap if gap is not None else committed("brecha")
    (tmp / "brecha.json").write_text(json.dumps(brecha), encoding="utf-8")
    (tmp / "manifiesto.json").write_text(json.dumps(over.get("man", committed("manifiesto"))), "utf-8")
    (tmp / "mesa.json").write_text(json.dumps(over.get("desk", committed("mesa"))), "utf-8")
    (tmp / "hallazgos.json").write_text(json.dumps(over.get("hz", committed("hallazgos"))), "utf-8")
    (tmp / "tablero.json").write_text(json.dumps(tab), encoding="utf-8")
    (tmp / "anios.json").write_text(json.dumps(yrs), encoding="utf-8")
    cmd = [sys.executable, str(SCRIPT), str(ROOT), str(tmp)]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)  # noqa: S603


@pytest.fixture
def real() -> tuple[dict, dict]:
    """The committed board and year rail."""
    tab, yrs = (json.loads((DATA / f"{n}.json").read_text(encoding="utf-8")) for n in ("tablero", "anios"))
    return tab, yrs


def test_committed_data_passes(tmp_path: Path, real: tuple[dict, dict]) -> None:
    r = run(tmp_path, *real)
    assert r.returncode == 0, r.stdout
    assert r.stdout.strip().endswith("PASS  site data, 0 problem(s)")


def test_committed_figures(real: tuple[dict, dict]) -> None:
    tab, yrs = real
    assert tab["nacional"] == {"hogares": 3213140, "hogares_emigrante": 129614, "porcentaje": 4.03}
    states = [r["estado"] for r in tab["departamentos"]]
    assert (states.count("above"), states.count("near"), states.count("below")) == (8, 6, 8)
    assert tab["departamentos"][0]["nombre"] == "Huehuetenango"
    assert tab["departamentos"][-1]["nombre"] == "Sacatepéquez"
    assert len(yrs["departamentos"]) == 22
    assert sum(v for v in yrs["nacional"] if v is not None) == 192724


def test_hidden_households_added_back_fail(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = copy.deepcopy(real[0]), real[1]
    tab["departamentos"][0]["hogares"] += 1500  # a suppressed municipality's base counted in
    r = run(tmp_path, tab, yrs)
    assert r.returncode == 1
    assert "differ from published" in r.stdout


def test_wrong_status_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = copy.deepcopy(real[0]), real[1]
    near = next(r for r in tab["departamentos"] if r["estado"] == "near")
    near["estado"] = "above"
    assert run(tmp_path, tab, yrs).returncode == 1


def test_order_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = copy.deepcopy(real[0]), real[1]
    tab["departamentos"][0], tab["departamentos"][1] = tab["departamentos"][1], tab["departamentos"][0]
    r = run(tmp_path, tab, yrs)
    assert "not ordered" in r.stdout


def test_small_year_cell_fails_the_schema(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = real[0], copy.deepcopy(real[1])
    yrs["departamentos"][0]["conteos"][1] = 9
    r = run(tmp_path, tab, yrs)
    assert r.returncode == 1
    assert "anios:" in r.stdout


def test_national_year_changed_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = real[0], copy.deepcopy(real[1])
    yrs["nacional"][0] += 1
    assert run(tmp_path, tab, yrs).returncode == 1


@pytest.mark.parametrize("what", ["department", "year"])
def test_a_missing_department_or_year_fails(tmp_path: Path, real: tuple[dict, dict], what: str) -> None:
    """The national row was summed over the departments shown, so one left out went unseen."""
    tab, yrs = real[0], copy.deepcopy(real[1])
    if what == "department":
        gone = yrs["departamentos"].pop()["conteos"]
        yrs["nacional"] = [
            None if n is None or g is None else n - g for n, g in zip(yrs["nacional"], gone, strict=True)
        ]
    else:
        for row in (yrs["anios"], yrs["nacional"], *(d["conteos"] for d in yrs["departamentos"])):
            row.pop()
    assert csd.check_years(yrs, ROOT / "reports" / "emigrantes" / "emigrantes_departamento_anio.csv")


def test_extra_field_fails_the_schema(tmp_path: Path, real: tuple[dict, dict]) -> None:
    tab, yrs = copy.deepcopy(real[0]), real[1]
    tab["departamentos"][0]["municipios"] = [1301]
    assert "tablero:" in run(tmp_path, tab, yrs).stdout


def test_wrong_argument_count() -> None:
    r = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, check=False)  # noqa: S603
    assert r.returncode == 2
    assert "usage" in r.stderr


def test_gap_counts_and_hidden_classes(real: tuple[dict, dict]) -> None:
    gap = json.loads((DATA / "brecha.json").read_text(encoding="utf-8"))
    assert gap["conteos"] == {"more": 15, "less": 10, "none": 289, "hidden": 17}
    assert sum(m["prueba"] for m in gap["municipios"]) == 65


def test_suppressed_class_shown_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    gap = json.loads((DATA / "brecha.json").read_text(encoding="utf-8"))
    hidden = next(m for m in gap["municipios"] if m["clase"] is None)
    hidden["clase"], hidden["nombre"] = "less", "Named"  # named too, so the schema alone does not catch it
    r = run(tmp_path, *real, gap)
    assert r.returncode == 1
    assert f"municipality {hidden['id']}" in r.stdout


def test_gap_names_are_the_25_shown_as_more_or_less() -> None:
    gap = committed("brecha")
    named = [m for m in gap["municipios"] if m["nombre"] is not None]
    assert len(named) == 25
    assert {m["clase"] for m in named} == {"more", "less"}
    assert next(m["nombre"] for m in named if m["id"] == 1609) == "San Pedro Carchá"


def test_hidden_municipality_named_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    gap = committed("brecha")
    next(m for m in gap["municipios"] if m["clase"] is None)["nombre"] = "Named"
    r = run(tmp_path, *real, gap)
    assert r.returncode == 1
    assert "FAIL  brecha:" in r.stdout


def test_wrong_municipality_name_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    gap = committed("brecha")
    first, second = [m for m in gap["municipios"] if m["nombre"] is not None][:2]
    first["nombre"], second["nombre"] = second["nombre"], first["nombre"]
    r = run(tmp_path, *real, gap)
    assert r.returncode == 1
    assert f"municipality {first['id']}: name" in r.stdout


def test_test_flag_dropped_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    gap = json.loads((DATA / "brecha.json").read_text(encoding="utf-8"))
    for m in gap["municipios"]:
        m["prueba"] = False
    assert run(tmp_path, *real, gap).returncode == 1


# Manifest and desk (B-096).
def test_committed_manifest_and_desk_figures() -> None:
    man, desk = committed("manifiesto"), committed("mesa")
    assert len(man["grupos"]) == 10
    assert sum(g["conteos"][0] + g["conteos"][1] for g in man["grupos"]) == 40074 + 110204
    assert [t["banda"] for t in man["tamano"]] == ["3-4", "5-6", "7+"]
    assert man["tamano"][1] == {"banda": "5-6", "con": [7.34, 7.11, 7.59], "sin": [0.429, 0.421, 0.437]}
    assert len(desk["respuestas"]) == 12
    assert sum(a["refused"] for a in desk["respuestas"]) == 4


def test_manifest_count_changed_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    man = committed("manifiesto")
    man["grupos"][2]["conteos"][1] += 1
    r = run(tmp_path, *real, man=man)
    assert r.returncode == 1
    assert "manifest groups differ from emigrantes_sexo_edad.csv" in r.stdout


def test_manifest_small_count_fails_the_schema(tmp_path: Path, real: tuple[dict, dict]) -> None:
    man = committed("manifiesto")
    man["grupos"][0]["conteos"][0] = 9
    r = run(tmp_path, *real, man=man)
    assert r.returncode == 1
    assert "manifiesto: 9 is not valid under any of the given schemas" in r.stdout


def test_manifest_odds_ratio_off_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    man = committed("manifiesto")
    man["tamano"][1]["sin"][0] = 0.44
    r = run(tmp_path, *real, man=man)
    assert r.returncode == 1
    assert "size band 5-6 sin [0.44, 0.421, 0.437] is not" in r.stdout


def test_manifest_odds_ratios_swapped_fail(tmp_path: Path, real: tuple[dict, dict]) -> None:
    man = committed("manifiesto")
    t = man["tamano"][0]
    t["con"], t["sin"] = t["sin"], t["con"]
    r = run(tmp_path, *real, man=man)
    assert r.returncode == 1
    assert "size band 3-4 con" in r.stdout


def test_desk_answer_edited_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    desk = committed("mesa")
    desk["respuestas"][0]["answer_short"] += " Also more."
    r = run(tmp_path, *real, desk=desk)
    assert r.returncode == 1
    assert f"desk answer {desk['respuestas'][0]['qid']}: answer_short differ from the recorded run" in r.stdout


def test_desk_source_dropped_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    desk = committed("mesa")
    desk["respuestas"][0]["citations"] = []
    r = run(tmp_path, *real, desk=desk)
    assert r.returncode == 1
    assert "citations differ from the recorded run" in r.stdout
    assert "has no source" in r.stdout


def test_desk_order_changed_fails(tmp_path: Path, real: tuple[dict, dict]) -> None:
    desk = committed("mesa")
    desk["respuestas"].reverse()
    r = run(tmp_path, *real, desk=desk)
    assert r.returncode == 1
    assert "desk questions differ from agent/recorded/index.json" in r.stdout


def test_committed_findings_figures() -> None:
    hz = committed("hallazgos")
    assert [r["termino"] for r in hz["se_sostiene"]] == [
        "Urban__urbana",
        "emig_previa_1992_2002_pct",
        "Education",
        "dist_frontera_mx_km",
    ]
    urban = hz["se_sostiene"][0]
    assert (urban["razon_odds"], urban["ic"], urban["holm"], urban["z_espacial"]) == (
        0.746,
        [-0.433, -0.153],
        0.000508,
        -4.29,
    )
    assert [g["municipios"] for g in hz["tipos"]["grupos"]] == [158, 108]
    assert hz["prediccion"] == {
        "modelos": 5,
        "mejor": "e_lineal",
        "mejora": 0.32,
        "ic": [-0.13, 0.72],
        "supera": False,
        "detecta": [0.7, 1.31],
    }
    assert [(r["lector"], r["errores"], r["celdas"]) for r in hz["lectores"]] == [
        ("qwen", 64, 2315),
        ("claude_blind", 51, 2351),
    ]


@pytest.mark.parametrize("what", ["bars", "note"])
def test_desk_missed_bars_and_editors_note_are_checked(tmp_path: Path, real: tuple[dict, dict], what: str) -> None:
    desk = copy.deepcopy(committed("mesa"))
    if what == "bars":
        desk["barras_fallidas"] = desk["barras_fallidas"][:-1]
    else:
        next(a for a in desk["respuestas"] if a["qid"] == "q038")["nota_editor"] = None
    r = run(tmp_path, *real, desk=desk)
    assert r.returncode == 1
    assert "FAIL  desk" in r.stdout


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("se_sostiene", 2, "holm"), 0.0114),  # education passing Holm
        (("se_sostiene", 0, "z_espacial"), 4.29),  # the spatial sign flipped
        (("se_sostiene", 1, "razon_odds_ic"), [1.38, 3.03]),  # exp of the rounded bound
        (("se_sostiene", 3, "lecturas"), [199, 200]),
        (("tipos", "grupos", 1, "cuota"), 0.063),
        (("prediccion", "supera"), True),
        (("parte4", "eventos"), 126201),
        (("remesas", "hogares_si"), 278058),
        (("lectores", 0, "errores"), 63),
        (("se_sostiene", 2, "z_espacial_knn5"), 2.36),  # education holding on both graphs
        (("tipos", "razon", "ic"), [1.1, 3.61]),  # an interval that leaves out no difference
        (("prediccion", "detecta"), [0.5, 1.31]),
        (("parte4", "urbana_holm"), 0.0172),
        (("prediccion", "ic"), [0.13, 0.72]),  # an interval that leaves out zero
        (("prediccion", "modelos"), 6),
        (("tipos", "estable"), True),
        (("tipos", "diferencias", 0, "tipo_2"), 1.51),
        (("tipos", "diferencias", 2, "entrada"), "Education"),
        (("lectores", 1), {"lector": "qwen", "celdas": 2315, "errores": 64, "superior": 0.0405}),  # one reader twice
    ],
)
def test_findings_value_changed_fails(tmp_path: Path, real: tuple[dict, dict], path: tuple, value: object) -> None:
    hz = copy.deepcopy(committed("hallazgos"))
    node = hz
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    r = run(tmp_path, *real, hz=hz)
    assert r.returncode == 1
    assert "FAIL  findings:" in r.stdout


def test_findings_rows_reordered_fail(tmp_path: Path, real: tuple[dict, dict]) -> None:
    hz = copy.deepcopy(committed("hallazgos"))
    hz["se_sostiene"].reverse()
    r = run(tmp_path, *real, hz=hz)
    assert r.returncode == 1
    assert "FAIL  findings: stable rows" in r.stdout


def test_findings_small_remittance_count_fails_the_schema(tmp_path: Path, real: tuple[dict, dict]) -> None:
    hz = copy.deepcopy(committed("hallazgos"))
    hz["remesas"]["hogares_si"] = 9
    r = run(tmp_path, *real, hz=hz)
    assert r.returncode == 1
    assert "FAIL  hallazgos:" in r.stdout
