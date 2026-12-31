"""The 2002 data README says only what its files show (code hunt of 2026-12-30)."""

import re
from pathlib import Path

import pandas as pd

DATA = Path("data/ine2002")
README = (DATA / "README.md").read_text(encoding="utf-8")


def test_cuadro_3_equals_a1_in_2002() -> None:
    """Every department and the printed national total agree; no other year has a printed total in the file."""
    c3 = pd.read_csv(DATA / "cuadro_03_poblacion_1981_1994_2002.csv").set_index("departamento")["censo_2002"]
    a1 = pd.read_csv(DATA / "cuadro_A1_departamentos.csv").set_index("departamento").iloc[:, 0]
    total = a1.pop("Total País")
    assert len(c3) == 22
    assert c3.to_dict() == a1.to_dict()
    assert c3.sum() == total
    assert "Each year's 22 departments sum exactly" not in README


def test_the_readme_counts_the_doubtful_cells() -> None:
    """The count beside the file of doubtful cells is its number of rows and the long file's own count."""
    rows = (DATA / "municipios_celdas_dudosas.jsonl").read_text(encoding="utf-8").splitlines()
    states = pd.read_csv(DATA / "censo2002_municipios_formato_largo.csv")["estado"]
    said = re.search(r"The ([\d,]+) cells still marked `dudoso`", README)
    assert said is not None
    assert int(said.group(1).replace(",", "")) == len(rows) == states.str.startswith("dudoso").sum()
