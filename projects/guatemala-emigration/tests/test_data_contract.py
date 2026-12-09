"""Data contract for data/derived/dataset_dev.csv (data-audit). Fails the build if the dataset stops matching it.

The hashes below are written by hand from the audit, never by a script, so a rebuilt file cannot silently pass.
"""

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent.parent
DATA = HERE / "data/derived/dataset_dev.csv"
SEALED = HERE / "sealed/target_2018_test.csv"
DATASET_SHA256 = "e9d1a57a1dc36adf67bab6411bc4d755a6be94878999e4c78fe8593830e7fa77"
SEALED_SHA256 = "e0ca362b939ff3c9ac300672188cc7d0baf3661e288a34ea338e4750ff97405f"
TARGET_COLS = [
    "muni_2002", "departamento", "hogares", "hogares_pei1", "hogares_emig_2008_2018", "hogares_emig_2009_2018",
    "hogares_emig_cota_sup", "emigrantes_2008_2018", "emigrantes_9999", "emigrantes_sin_detalle",
    "emig_previa_1992_2002_pct",
]
TEST_DEPTS = {2, 10, 12, 15}
NAN_COLS = {"a3__esposo_companero": 11, "a3__hijo_hijastro": 16, "a3__jefe_hogar": 21, "a3__nieto": 15,
            "a3__padre_madre": 11}

# Category blocks: (table, parts, total). Every block must sum to its total, except the known failures below.
BLOCKS = {
    "a1 sexo": ("a1", ["hombres", "mujeres"], "poblacion_total"),
    "a1 area": ("a1", ["urbana", "rural"], "poblacion_total"),
    "a1 edad": ("a1", ["edad_0_6", "edad_7_14", "edad_15_17", "edad_18_59", "edad_60_64", "edad_65_mas"],
                "poblacion_total"),
    "a2 pueblo": ("a2", ["pert_maya", "pert_xinka", "pert_garifuna", "pert_ladina", "pert_otra"], "poblacion_total"),
    "a2 idioma": ("a2", ["idioma_maya", "idioma_xinka", "idioma_garifuna", "idioma_espanol", "idioma_otro"],
                  "idioma_total_3mas"),
    "a3 parentesco": ("a3", ["jefe_hogar", "esposo_companero", "hijo_hijastro", "yerno_nuera", "nieto", "hermano",
                             "padre_madre", "suegro_suegra", "otro_pariente", "no_parientes"],
                      "poblacion_locales_particulares"),
    "a4 sexo": ("a4", ["hombres", "mujeres"], "pob_7mas_total"),
    "a4 alfabeta": ("a4", ["alfabeta_hombres", "alfabeta_mujeres"], "alfabeta_total"),
    "a4 escolaridad": ("a4", ["esc_ninguno", "esc_preprimaria", "esc_primaria_1_3", "esc_primaria_4_6",
                              "esc_media_1_3", "esc_media_4_7", "esc_superior"], "pob_7mas_total"),
    "a6 conyugal": ("a6", ["soltero", "casado", "unido", "divorciado_separado", "viudo"], "conyugal_total_12mas"),
    "a6 pea": ("a6", ["pea_ocupada", "desocupada_primera_vez", "desocupada_trabajo_antes"], "pea_total"),
    "a7 activa": ("a7", ["activa_hombres", "activa_mujeres"], "activa_total"),
    "a7 inactiva": ("a7", ["inactiva_hombres", "inactiva_mujeres"], "inactiva_total"),
    "a7 categoria": ("a7", ["patrono", "cuenta_propia", "empleado_publico", "empleado_privado",
                            "familiar_no_remunerado"], "categoria_total"),
    "a10 inactiva": ("a10", ["no_trabajo", "solo_estudio", "solo_quehaceres_hogar", "solo_renta_jubilacion"],
                     "inactiva_total"),
    "b1 tenencia": ("b1", ["en_propiedad", "en_alquiler", "cedido_prestado", "otra_condicion"], "total_hogares"),
    "b2 agua": ("b2", ["chorro_uso_exclusivo", "chorro_varios_hogares", "chorro_publico", "pozo", "camion_tonel",
                       "rio_lago_manantial", "otro_tipo"], "total_hogares"),
    "b3 dispone": ("b3", ["disponen_servicio", "no_disponen"], "total_hogares"),
    "b3 uso": ("b3", ["exclusivo_total", "compartido_total"], "disponen_servicio"),
    "b4 alumbrado": ("b4", ["alumbrado_electrico", "alumbrado_panel_solar", "alumbrado_gas_corriente",
                            "alumbrado_candela", "alumbrado_otro"], "total_hogares"),
    "b4 cocinan": ("b4", ["cocinan_total", "no_cocinan"], "total_hogares"),
    "b4 combustible": ("b4", ["cocina_lena", "cocina_gas_propano", "cocina_electricidad", "cocina_gas_corriente",
                              "cocina_carbon"], "cocinan_total"),
    "c2 basura": ("c2", ["servicio_municipal", "servicio_privado", "la_queman", "la_tiran_cualquier_lugar",
                         "la_entierran", "otra"], "total_hogares"),
    "d1 desocupados": ("d1", ["desocupados_abandonado", "desocupados_alquilar_vender", "desocupados_en_construccion"],
                       "desocupados_total"),
    "d1 ocupados": ("d1", ["ocupados_personas_presentes", "ocupados_personas_ausentes", "ocupados_uso_temporal"],
                    "ocupados_total"),
    "d1 locales": ("d1", ["locales_particulares", "locales_colectivos"], "locales_total"),
    "d2 tipo": ("d2", ["casa_formal", "apartamento", "cuarto_casa_vecindad", "rancho", "casa_improvisada",
                       "otro_tipo"], "total_viviendas"),
}
PREFIX_BLOCKS = {"a8 rama": ("a8__r", "a8__total"), "a9 ocupacion": ("a9__o", "a9__total"),
                 "d3 paredes": ("d3__", "d3__total_viviendas"), "d4 techo": ("d4__", "d4__total_viviendas"),
                 "d5 piso": ("d5__", "d5__total_viviendas")}
# Known failures in development municipalities (docs/data-decisions.md D-17): each block holds one derived cell.
KNOWN_SUM_FAILURES = {"d1 desocupados": {1301: -6, 1302: 64, 1304: 2, 1307: -60}, "d5 piso": {2009: -3, 2010: 3}}


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    """Load the development dataset."""
    return pd.read_csv(DATA)


def test_hash_is_the_audited_file() -> None:
    """The file is byte-identical to the audited one, and the report records the same hashes."""
    assert hashlib.sha256(DATA.read_bytes()).hexdigest() == DATASET_SHA256
    report = json.loads((HERE / "reports/data_quality.json").read_text(encoding="utf-8"))
    entry = next(f for f in report["source"]["files"] if f["name"] == "data/derived/dataset_dev.csv")
    assert entry["sha256"] == DATASET_SHA256
    assert report["split"]["test_sha256"] == SEALED_SHA256


@pytest.mark.skipif(not SEALED.exists(), reason="sealed file is local only (gitignored)")
def test_sealed_file_unchanged() -> None:
    """The locked test file still matches the hash recorded when it was sealed (hash only, never read)."""
    assert hashlib.sha256(SEALED.read_bytes()).hexdigest() == SEALED_SHA256


def test_schema(df: pd.DataFrame) -> None:
    """266 rows, 239 columns, target block first, 2002 columns named '<table>__<variable>' and sorted."""
    assert df.shape == (266, 239)
    assert df.columns[:11].tolist() == TARGET_COLS
    inputs = df.columns[11:].tolist()
    assert inputs == sorted(inputs) and all("__" in c for c in inputs)
    assert df["muni_2002"].is_unique


def test_split_is_disjoint_and_complete(df: pd.DataFrame) -> None:
    """Development municipalities and the test departments' municipalities do not overlap and make all 331."""
    parents = set(pd.read_csv(HERE / "data/crosswalk/filas_2002_a_codigo.csv")["muni_2002"])
    assert len(parents) == 331
    dev = set(df["muni_2002"])
    test = {p for p in parents if p // 100 in TEST_DEPTS}
    assert len(test) == 65 and not dev & test and dev | test == parents
    assert not df["departamento"].isin(TEST_DEPTS).any()


def test_missing_cells_exactly_as_audited(df: pd.DataFrame) -> None:
    """Only the 74 doubtful A3 cells are empty, in 26 municipalities of Izabal (18), Zacapa (19) and Chiquimula (20)."""
    na = df.isna().sum()
    assert {k: int(v) for k, v in na.items() if v} == NAN_COLS
    rows = df.loc[df[list(NAN_COLS)].isna().any(axis=1), "departamento"]
    assert rows.value_counts().to_dict() == {19: 10, 20: 11, 18: 5}


def test_ranges(df: pd.DataFrame) -> None:
    """Counts are non-negative whole numbers; the earlier rate is a percentage."""
    counts = df.drop(columns=["emig_previa_1992_2002_pct"])
    assert (counts.fillna(0) >= 0).all().all()
    assert (counts.fillna(0) % 1 == 0).all().all()
    assert df["emig_previa_1992_2002_pct"].between(0, 100).all()
    assert (df["hogares"] > 0).all() and (df["a1__poblacion_total"] > 0).all()


def test_target_chain(df: pd.DataFrame) -> None:
    """2009-2018 <= 2008-2018 <= upper bound <= households that said yes <= households."""
    assert (df["hogares_emig_2009_2018"] <= df["hogares_emig_2008_2018"]).all()
    assert (df["hogares_emig_2008_2018"] <= df["hogares_emig_cota_sup"]).all()
    assert (df["hogares_emig_cota_sup"] <= df["hogares_pei1"]).all()
    assert (df["hogares_pei1"] <= df["hogares"]).all()
    assert (df["emigrantes_2008_2018"] >= df["hogares_emig_2008_2018"]).all()


def test_household_growth_plausible(df: pd.DataFrame) -> None:
    """2018 households over 2002 households stay within 0.9-3.0 (assumption: no municipality shrank or tripled)."""
    growth = df["hogares"] / df["c2__total_hogares"]
    assert growth.between(0.9, 3.0).all()


def test_2002_identities(df: pd.DataFrame) -> None:
    """All 19 exact identities between 2002 tables hold for every development municipality (A3: where read)."""
    pop7 = df["a1__poblacion_total"] - df["a1__edad_0_6"]
    hh = df["c2__total_hogares"]
    pairs = [
        (df["a2__indigena"] + df["a2__no_indigena"], df["a1__poblacion_total"]),
        (df["a4__pob_7mas_total"], pop7),
        (df["a5__asist_total_7mas"], pop7),
        (df["a7__activa_total"] + df["a7__inactiva_total"], pop7),
        (df["a6__pea_total"], df["a7__activa_total"]),
        (df["a8__total"], df["a7__categoria_total"]),
        (df["a9__total"], df["a7__categoria_total"]),
        (df["a10__inactiva_total"], df["a7__inactiva_total"]),
        (df["a11__pob_7_14"], df["a1__edad_7_14"]),
        (df["b1__total_hogares"], hh), (df["b2__total_hogares"], hh), (df["b3__total_hogares"], hh),
        (df["b4__total_hogares"], hh),
        (df["d1__poblacion_particulares"], df["a3__poblacion_locales_particulares"]),
        *[(df[f"{t}__total_viviendas"], df["d1__locales_particulares"]) for t in ("d2", "d3", "d4", "d5")],
    ]
    a3 = df["a3__jefe_hogar"].notna()
    pairs.append((df.loc[a3, "a3__jefe_hogar"], hh[a3]))
    assert len(pairs) == 19
    for i, (left, right) in enumerate(pairs):
        assert (left == right).all(), f"identity {i} fails"


def _block_gaps(df: pd.DataFrame) -> dict[str, dict[int, int]]:
    """Return, per category block, the municipalities whose parts do not sum to the total, with the gap."""
    gaps = {}
    sums = {k: (sum(df[f"{t}__{p}"] for p in parts), df[f"{t}__{tot}"]) for k, (t, parts, tot) in BLOCKS.items()}
    for k, (pre, tot) in PREFIX_BLOCKS.items():
        sums[k] = (sum(df[c] for c in df.columns if c.startswith(pre) and c != tot), df[tot])
    for k, (parts, total) in sums.items():
        diff = (parts - total).where(parts.notna() & total.notna(), 0)
        bad = diff != 0
        if bad.any():
            gaps[k] = {int(m): int(g) for m, g in zip(df.loc[bad, "muni_2002"], diff[bad], strict=True)}
    return gaps


def test_category_blocks_sum_to_totals(df: pd.DataFrame) -> None:
    """32 category blocks sum to their totals in every municipality, except the 2 known failures (6 municipalities)."""
    assert len(BLOCKS) + len(PREFIX_BLOCKS) == 32
    assert _block_gaps(df) == KNOWN_SUM_FAILURES
