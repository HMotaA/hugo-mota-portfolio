"""Contract test for data/geo/poligonos_a_muni2002.csv (T-802), the committed polygon-to-municipality table."""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_match_table_covers_every_municipality_once() -> None:
    t = pd.read_csv(ROOT / "data/geo/poligonos_a_muni2002.csv")
    growth = pd.read_csv(ROOT / "data/crosswalk/growth_check.csv")
    cw = pd.read_csv(ROOT / "data/crosswalk/crosswalk_2018_to_2002.csv")
    assert list(t.columns) == ["shape_id", "shape_name", "tipo", "muni_2002", "departamento", "dist_km"]
    assert len(t) == 342
    assert t["shape_id"].is_unique
    assert t["tipo"].value_counts().to_dict() == {"2002": 331, "nuevo_2018": 9, "lago": 2}
    old = t[t["tipo"] == "2002"]
    assert sorted(old["muni_2002"].astype(int)) == sorted(growth["code"])
    assert (old["muni_2002"].astype(int) // 100 == old["departamento"].astype(int)).all()
    new = t[t["tipo"] == "nuevo_2018"].set_index("shape_name")
    parents = dict(zip(growth["name"] + "|" + growth["dep"], growth["code"], strict=True))
    for row in cw.itertuples(index=False):
        assert int(new.loc[row.municipio_2018, "muni_2002"]) == parents[f"{row.padre_2002}|{row.departamento}"]
    lakes = t[t["tipo"] == "lago"]
    assert lakes["muni_2002"].isna().all()
    assert sorted(lakes["shape_name"]) == ["Lago De Amatitlan", "Lago De Atitlan"]
