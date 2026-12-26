"""Tests for src/site_findings.py (M8, B-101): synthetic tables for the rules, the committed reports for the file."""

import json
import math
from pathlib import Path

import pandas as pd
import pytest

from src import site_findings as sf

ROOT = Path(__file__).resolve().parents[1]


def models() -> pd.DataFrame:
    """Five theme-model rows and one "_directo" repeat; three rows stable."""
    return pd.DataFrame(
        {
            "modelo": ["Urban", "Earlier", "Age", "Geography", "Labour", "Geography_directo"],
            "termino": [
                "Urban__urbana",
                "emig_previa_1992_2002_pct",
                "Age",
                "dist_frontera_mx_km",
                "Labour",
                "dist_frontera_mx_km",
            ],
            "estimado": [-0.3, 0.7, 0.1, -0.5, 0.01, -0.5],
            "ee": [0.07, 0.2, 0.06, 0.2, 0.1, 0.01],
            "ic_inf": [-0.44, 0.31, -0.02, -0.9, -0.19, -0.52],
            "ic_sup": [-0.16, 1.09, 0.22, -0.1, 0.21, -0.48],
            "estable": [True, True, False, True, False, True],
        }
    )


def spatial() -> pd.DataFrame:
    """The spatial refit: the same term appears in other models, which must not be picked."""
    return pd.DataFrame(
        {
            "modelo": ["Urban", "Age", "Earlier", "Geography", "Urban"],
            "termino": ["Urban__urbana", "Urban__urbana", "emig_previa_1992_2002_pct", "dist_frontera_mx_km", "x"],
            "estimado": [-0.28, -0.9, 0.33, -0.19, 1.0],
            "ee": [0.065, 0.1, 0.22, 0.3, 1.0],
        }
    )


def knn5() -> pd.DataFrame:
    """The same refit on the other graph, with other estimates."""
    return spatial().assign(estimado=[-0.27, -0.8, 0.2, -0.18, 2.0])


def budget() -> pd.DataFrame:
    """The reading-error claims."""
    return pd.DataFrame({"claim": ["border", "urban", "earlier"], "holds": [200, 199, 200], "of": [200, 200, 200]})


def test_holm_by_hand() -> None:
    assert sf.holm([0.01, 0.04, 0.03, 0.5]) == pytest.approx([0.04, 0.09, 0.09, 0.5])
    assert sf.holm([0.3, 0.2]) == pytest.approx([0.4, 0.4])  # running maximum
    assert sf.holm([0.6, 0.9]) == pytest.approx([1.0, 1.0])  # capped at 1
    assert sf.holm([]) == []


def test_holding_rows_order_and_values() -> None:
    rows = sf.holding(models(), spatial(), knn5(), budget())
    assert [r["termino"] for r in rows] == ["Urban__urbana", "emig_previa_1992_2002_pct", "dist_frontera_mx_km"]
    p = [
        math.erfc(abs(e / s) / math.sqrt(2))
        for e, s in [(-0.3, 0.07), (0.7, 0.2), (0.1, 0.06), (-0.5, 0.2), (0.01, 0.1)]
    ]
    adj = sf.holm(p)
    urban = rows[0]
    assert urban == {
        "termino": "Urban__urbana",
        "estimado": -0.3,
        "ic": [-0.44, -0.16],
        "razon_odds": float(f"{math.exp(-0.3):.3g}"),
        "razon_odds_ic": [float(f"{math.exp(-0.44):.3g}"), float(f"{math.exp(-0.16):.3g}")],
        "holm": float(f"{adj[0]:.3g}"),
        "z_espacial": float(f"{-0.28 / 0.065:.3g}"),
        "z_espacial_knn5": float(f"{-0.27 / 0.065:.3g}"),
        "lecturas": [199, 200],
    }
    assert rows[2]["holm"] == float(f"{adj[3]:.3g}")
    assert rows[2]["z_espacial"] == float(f"{-0.19 / 0.3:.3g}")


def test_holding_leaves_out_the_direct_models_from_holm() -> None:
    m = models()
    m.loc[5, "ee"] = 0.0001  # a huge z in the direct model would change Holm's m and order if counted
    assert sf.holding(m, spatial(), knn5(), budget()) == sf.holding(models(), spatial(), knn5(), budget())


def test_types() -> None:
    shares = pd.DataFrame(
        {
            "tipo": [2, 1, 1, 2],
            "muestra": ["desarrollo", "prueba", "desarrollo", "prueba"],
            "municipios": [108, 53, 158, 12],
            "cuota_2018": [0.0603387, 0.0378, 0.0286536, 0.0828],
            "ic_inf": [0.0478864, 0.0312, 0.0236842, 0.0513],
            "ic_sup": [0.0755246, 0.0449, 0.0355055, 0.1175],
        }
    )
    profiles = pd.DataFrame(
        {"tipo": [1, 2], "A": [0.1, -0.1], "B": [-0.786, 1.15], "C": [0.5, -0.5], "D": [-1.0, 0.0], "E": [0.2, 0.3]}
    )
    ratio = {"razon": 2.11, "ic": [0.91, 3.61], "departamentos_con_ambos": 9, "tipo_2_mayor": 5, "remuestras": 7}
    out = sf.types(shares, profiles, {"k": 2, "estable": False}, ratio)
    assert out == {
        "k": 2,
        "estable": False,
        "municipios": 266,
        "grupos": [
            {"tipo": 1, "municipios": 158, "cuota": 0.0287, "ic": [0.0237, 0.0355]},
            {"tipo": 2, "municipios": 108, "cuota": 0.0603, "ic": [0.0479, 0.0755]},
        ],
        "diferencias": [
            {"entrada": "B", "tipo_1": -0.786, "tipo_2": 1.15},
            {"entrada": "C", "tipo_1": 0.5, "tipo_2": -0.5},
            {"entrada": "D", "tipo_1": -1.0, "tipo_2": 0.0},
        ],
        "razon": {"valor": 2.11, "ic": [0.91, 3.61], "departamentos": [5, 9]},
    }


def test_urban_holm_uses_only_the_municipal_inputs() -> None:
    names = [f"m{i}" for i in range(11)]
    terms = ["sex2", "Urban__urbana", *names[:5], "Urban__urbana", *names[5:]]
    z = [90.0, 80.0, 4.0, 3.5, 0.1, 0.2, 0.3, 2.5, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    out = sf.urban_holm(pd.DataFrame({"termino": terms, "estimado": z, "ee": [1.0] * 14}))
    # third smallest of the last 12: 10 times its own p; the two rows above the block never count
    assert out == float(f"{10 * math.erfc(2.5 / math.sqrt(2)):.3g}")


def test_findings_on_the_committed_reports() -> None:
    out = sf.findings(ROOT)
    assert list(out) == ["tipos", "se_sostiene", "prediccion", "parte4", "remesas", "lectores"]
    assert out["prediccion"] == {
        "modelos": 5,
        "mejor": "e_lineal",
        "mejora": 0.32,
        "ic": [-0.13, 0.72],
        "supera": False,
        "detecta": [0.7, 1.31],
    }
    assert out["parte4"] == {
        "eventos": 126202,
        "persona_anios": 78047224,
        "ganador": "logistica",
        "urbana_holm": 0.00543,
    }
    assert out["tipos"]["razon"] == {"valor": 2.11, "ic": [0.91, 3.61], "departamentos": [5, 9]}
    # education: past 1.96 on the Delaunay graph (2.36), short of it on the k = 5 graph
    assert [abs(r["z_espacial_knn5"]) >= 1.96 for r in out["se_sostiene"]] == [True, False, False, False]
    assert out["remesas"] == {
        "hogares_si": 278057,
        "hogares_no": 2997874,
        "municipios": 331,
        "municipios_mostrados": 325,
    }
    assert out["lectores"] == [
        {"lector": "qwen", "celdas": 2315, "errores": 64, "superior": 0.0405},
        {"lector": "claude_blind", "celdas": 2351, "errores": 51, "superior": 0.0301},
    ]
    assert [r["termino"] for r in out["se_sostiene"]] == [
        "Urban__urbana",
        "emig_previa_1992_2002_pct",
        "Education",
        "dist_frontera_mx_km",
    ]
    assert [r["holm"] for r in out["se_sostiene"]] == [0.000508, 0.0046, 0.114, 0.141]
    assert out["tipos"]["diferencias"][0]["entrada"] == "Identity__idioma_maya"
    # from the unrounded bounds: exp(1.11) would give 3.03, exp(1.1144) gives 3.05
    assert out["se_sostiene"][1]["razon_odds_ic"] == [1.38, 3.05]


def test_main_writes_the_committed_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert sf.main([str(ROOT), str(tmp_path)]) == 0
    assert (tmp_path / "hallazgos.json").read_bytes() == (ROOT / "site/public/data/hallazgos.json").read_bytes()
    assert json.loads(capsys.readouterr().out) == {"se_sostiene": 4}


def test_main_argument_count() -> None:
    with pytest.raises(ValueError, match="usage: site_findings"):
        sf.main(["only-one"])


def test_prediction_flag_is_any_model_not_the_best(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    table = tmp_path / "comparacion.csv"
    table.write_text(
        "modelo,mejora_vs_b,ic_inf,ic_sup,supera_b\na,0.9,-0.1,1.9,False\nc,0.6,0.55,0.65,True\n", encoding="utf-8"
    )
    monkeypatch.setattr(sf, "PREDICTION", str(table))  # an absolute path wins over root
    out = sf.findings(ROOT)["prediccion"]
    assert out == {
        "modelos": 2,
        "mejor": "a",
        "mejora": 0.9,
        "ic": [-0.1, 1.9],
        "supera": True,
        "detecta": [0.7, 1.31],
    }
