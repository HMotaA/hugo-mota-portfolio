"""Every table the agent can reach is under a suppression check or exempt for a written reason (M6 T-601).

`config/agent.yaml` lists the tables `query_aggregates` can read. A table with 2018 counts must be in a family of
`config/suppression_families.json` (audited by `src/suppress.py`) or in the municipal mask list of
`tests/test_municipal_suppression.py` (D-35). Anything else needs an entry in EXEMPT saying why it holds no count
that the rules cover. A new allow-listed table fails here until it is placed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import pytest
import yaml

from tests.test_municipal_suppression import MASKED

AGENT = yaml.safe_load(Path("config/agent.yaml").read_text(encoding="utf-8"))
FAMILIES = json.loads(Path("config/suppression_families.json").read_text(encoding="utf-8"))
MIN_TYPE_HOUSEHOLDS = 1000
GIT = shutil.which("git") or "git"

EXEMPT = {
    "data/crosswalk/filas_2002_a_codigo.csv": "names and codes of municipalities; no counts",
    "data/ine2002/censo2002_municipios_formato_largo.csv": "the 2002 report as INE printed it; no 2018 microdata",
    "reports/prediccion/puntajes.csv": "model scores, rounded so no count comes back (test_suppression_attack)",
    "reports/prediccion/comparacion.csv": "gains between models, rounded to 2 decimals (test_suppression_attack)",
    "reports/prediccion/errores_departamento.csv": "errors over shown municipalities only (test_suppression_attack)",
    "reports/prueba/puntajes.csv": "test scores, attacked on every run (test_suppression_attack)",
    "reports/part2_models.csv": "model coefficients",
    "reports/tipos_municipios/cuotas.csv": "shares at 4 decimals (test_suppression_attack)",
    "reports/tipos_municipios/asignacion.csv": "a type per municipality, from 2002 inputs; no 2018 outcome",
    "reports/tipos_municipios/perfiles.csv": "standardised 2002 inputs per type",
    "reports/tipos_hogares/cuotas.csv": "household types: every count is a national total over 450,000",
    "reports/tipos_hogares/bienes.csv": "household types: every count is a national total over 30,000",
    "reports/tipos_hogares/perfiles.csv": "household types: every count is a national total over 450,000",
    "reports/parecidos/parecidos_municipio.csv": "expected counts (model sums), not people counted (rule-suppression)",
    "reports/probabilidades/coeficientes.csv": "odds ratios",
    "reports/budget/claims.csv": "error-budget claims; no counts",
}
TYPE_TABLES = {
    "reports/tipos_hogares/cuotas.csv": ["hogares"],
    "reports/tipos_hogares/bienes.csv": ["hogares", "si", "base"],
    "reports/tipos_hogares/perfiles.csv": ["hogares"],
}


def family_paths() -> set[str]:
    """Return every table path audited by a suppression family."""
    return {t["path"] for fam in FAMILIES.values() for t in fam["tables"]}


def unplaced(paths: list[str]) -> list[str]:
    """Return the allow-listed paths that are neither checked nor exempt."""
    covered = family_paths() | set(MASKED) | set(EXEMPT)
    return [p for p in paths if p not in covered]


def test_every_agent_table_is_placed() -> None:
    assert unplaced([t["path"] for t in AGENT["allowed_tables"]]) == []


def test_a_new_uncovered_table_is_caught() -> None:
    assert unplaced(["reports/nueva_tabla_municipal.csv"]) == ["reports/nueva_tabla_municipal.csv"]


def test_exempt_entries_are_allow_listed() -> None:
    allowed = {t["path"] for t in AGENT["allowed_tables"]}
    assert set(EXEMPT) <= allowed


def test_every_published_count_table_is_checked() -> None:
    """A tracked table with 2018 counts is in a family or a mask list, or hides nothing and meets the minimums."""
    minimums = {"si": 10, "eventos": 10, "emigrantes": 10, "2008-2012": 10, "2013-2018": 10, "persona_anios": 1000}
    listed = subprocess.run([GIT, "ls-files", "reports/*.csv"], capture_output=True, text=True, check=True)  # noqa: S603 - fixed arguments
    seen, bad = 0, []
    for path in listed.stdout.split():
        table = pd.read_csv(path)
        counts = [c for c in minimums if c in table]
        seen += bool(counts)
        if path in family_paths() or path in MASKED:
            continue
        bad += [(path, c) for c in counts if table[c].isna().any() or (table[c] < minimums[c]).any()]
    assert seen > 0
    assert bad == []


def test_table_names_are_unique_and_files_exist() -> None:
    names = [t["name"] for t in AGENT["allowed_tables"]]
    assert len(names) == len(set(names))
    assert all(Path(t["path"]).exists() for t in AGENT["allowed_tables"])


@pytest.mark.parametrize("path", sorted(TYPE_TABLES))
def test_household_type_counts_are_large(path: str) -> None:
    d = pd.read_csv(path)
    for col in TYPE_TABLES[path]:
        assert d[col].min() >= MIN_TYPE_HOUSEHOLDS, col


def test_remittance_rows_not_shown_hide_the_count() -> None:
    d = pd.read_csv("reports/remesas/remesas_municipio.csv")
    hidden = d[~d["mostrado"].astype(bool)]
    assert len(hidden) > 0
    assert hidden["si"].isna().all()
    assert hidden["cuota"].isna().all()
