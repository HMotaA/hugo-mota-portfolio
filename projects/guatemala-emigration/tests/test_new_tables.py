"""A new or renamed table cannot slip past the privacy rules (D-35, D-40): every CSV outside data/ is read.

Two rules. A table by municipality must be masked (tests/test_municipal_suppression.py) or listed here with the reason
why it needs no mask, and its columns are pinned. A score column (config/score_tables.json) shows no more decimals than
its rule, and a listed table keeps its columns by name. The planted tables hold invented figures.
"""

import json
from fnmatch import fnmatch
from pathlib import Path

import pytest
from test_municipal_suppression import MASKED
from tracked_tables import decimals, is_municipal, outside_data, places, read, score_columns, too_exact

READING = ["slot", "name", "reading"]
OF_2002 = "blind readings of the printed 2002 report: no 2018 count"
NO_MASK = {  # file or pattern -> its columns, and why it is not in MASKED
    "docs/checks/reread/cells.csv": (
        ["slot", "cell_id", "stratum", "page", "name", "reading", "published", "name_agrees", "agrees"],
        OF_2002,
    ),
    "docs/checks/reread/cells3.csv": (
        [
            "batch",
            "slot",
            "cell_id",
            "stratum",
            "role",
            "name",
            "reading",
            "reader",
            "asked",
            "published",
            "held_against",
            "name_agrees",
            "agrees",
        ],
        OF_2002,
    ),
    "docs/checks/reread/readings.tsv": (READING, OF_2002),
    "docs/checks/reread/readings[2345]/batch_*.tsv": (READING, OF_2002),
    "docs/checks/reread/readings5/third_*.tsv": (READING, OF_2002),
    "docs/checks/reread/readings[67]/*_[AB].tsv": (READING, OF_2002),
    "docs/checks/reread/readings[23]/again.tsv": (["batch", *READING], OF_2002),
    "docs/checks/reread/readings3/settled.tsv": (["batch", *READING], OF_2002),
    "docs/checks/reread/readings4/again_*.tsv": (["batch", *READING], OF_2002),
    "docs/checks/reread/readings4/settled_*.tsv": (["batch", *READING], OF_2002),
    "reports/parecidos/parecidos_municipio.csv": (
        ["muni_2002", "tipo", "parecidos", "ic_inf", "ic_sup"],
        "expected counts from a model, not people counted (docs/rule-suppression.md)",
    ),
    "reports/remesas/remesas_municipio.csv": (
        [
            "muni_2002",
            "departamento",
            "conjunto",
            "hogares_base",
            "si",
            "no_declarado",
            "cuota",
            "ic_inf",
            "ic_sup",
            "mostrado",
        ],
        "remittances: hidden and audited by its own family in config/suppression_families.json",
    ),
    "reports/residuos/efectos.csv": (
        ["modelo", "muni_2002", "re"],
        "municipal effects: a hidden row shows none (tests/test_suppression_attack.py)",
    ),
    "reports/tipos_municipios/asignacion.csv": (
        ["muni_2002", "departamento", "muestra", "tipo"],
        "the type of each municipality, from 2002 inputs",
    ),
}
SCORES = json.loads(Path("config/score_tables.json").read_text(encoding="utf-8"))
ALLOWED = {f: set(c) for group in SCORES["not_a_municipal_score"] for f, c in group["tables"].items()}
WAITING = {f: set(c) for f, c in SCORES["waiting"].items()}


def unlisted_municipal(paths: list[str]) -> list[str]:
    """Return the tables by municipality that are neither masked nor listed with their columns."""
    bad = []
    for path in paths:
        header, rows = read(path)
        if not is_municipal(header, rows) or path in MASKED:
            continue
        known = [columns for pattern, (columns, _) in NO_MASK.items() if fnmatch(path, pattern)]
        if header not in known:
            bad.append(path)
    return bad


def unexpected_decimals(path: str) -> set[str]:
    """Return the score columns that show too many decimals and are not listed for it."""
    return too_exact(path) - ALLOWED.get(path, set()) - WAITING.get(path, set())


def plant(tmp_path: Path, text: str) -> str:
    """Write an invented table and return its path."""
    path = tmp_path / "planted.csv"
    path.write_text(text, encoding="utf-8")
    return str(path)


def by_place(header: str, row: str, key: int = 0) -> str:
    """Return an invented table with one row for each of 20 municipalities, by code (0) or name (1)."""
    return "\n".join([header, *(row.format(place) for place in sorted(places()[key])[:20])])


def test_every_municipal_table_is_masked_or_listed() -> None:
    paths = outside_data()
    assert set(paths) >= set(MASKED), "a masked table is not tracked: the list of files was not read"
    assert unlisted_municipal(paths) == []


def test_every_listed_table_exists() -> None:
    paths = outside_data()
    assert [p for p in NO_MASK if not any(fnmatch(f, p) for f in paths)] == []


@pytest.mark.parametrize(
    "text",
    [
        by_place("muni_2002,hogares,hogares_emig", "{},1500,3"),
        by_place("muni_2002,n,y", "{},1500,3"),
        by_place("lugar;n;y", "{};1500;3"),
        by_place("place,left", "{}.0,3"),
        by_place("place,left", "0{},3"),
        by_place("where,left", "{},3", key=1),
        "# a note\nMunicipio,left\nany place,3",
    ],
)
def test_a_planted_municipal_table_fails(tmp_path: Path, text: str) -> None:
    path = plant(tmp_path, text)
    assert unlisted_municipal([path]) == [path]


@pytest.mark.parametrize(
    "text",
    [
        "departamento,municipios,left\n1,17,300\n2,8,400",
        "year,left\n" + "\n".join(f"{y},{y - 1990}" for y in range(1990, 2019)),
        "people\n" + "\n".join(str(1000 + 7 * i) for i in range(50)),
    ],
)
def test_a_table_of_other_things_passes(tmp_path: Path, text: str) -> None:
    assert unlisted_municipal([plant(tmp_path, text)]) == []


def test_a_new_column_in_a_listed_table_fails(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    path = plant(tmp_path, by_place("muni_2002,tipo", "{},1"))
    monkeypatch.setitem(NO_MASK, path, (["muni_2002", "tipo"], "planted"))
    assert unlisted_municipal([path]) == []
    plant(tmp_path, by_place("muni_2002,tipo,left", "{},1,3"))
    assert unlisted_municipal([path]) == [path]


def test_every_score_keeps_its_decimals() -> None:
    """The message names files and columns only, never a figure."""
    found = {path: sorted(unexpected_decimals(path)) for path in outside_data()}
    assert {path: columns for path, columns in found.items() if columns} == {}


def missing_columns(lists: dict[str, set[str]]) -> dict[str, list[str]]:
    """Return, for each listed table, the listed columns it no longer has."""
    gone = {path: sorted(columns - set(read(path)[0])) for path, columns in lists.items()}
    return {path: columns for path, columns in gone.items() if columns}


def test_a_listed_score_column_is_still_there() -> None:
    """A renamed column would no longer be looked at, so it fails."""
    rounded = {path: set(columns) for path, columns in SCORES["rounded"].items()}
    assert all(rounded.values())
    assert missing_columns(rounded | ALLOWED | WAITING) == {}


def test_nothing_waits_that_is_already_rounded() -> None:
    assert {path: too_exact(path) for path in WAITING} == WAITING


def test_a_renamed_column_fails(tmp_path: Path) -> None:
    path = plant(tmp_path, "modelo,mae_municipio\nb,3.21")
    assert missing_columns({path: {"mae_municipio"}}) == {}
    plant(tmp_path, "modelo,typical_miss\nb,3.214159")
    assert missing_columns({path: {"mae_municipio"}}) == {path: ["mae_municipio"]}


@pytest.mark.parametrize(
    ("header", "cell", "caught"),
    [
        ("mae_municipio", "3.214", True),
        ("mae_municipio", "3.21", False),
        ("mae_v2", "3.214159", True),
        ("Gain over b", "0.7 (0.123 to 1.2)", True),
        ("Gain over b", "0.7 (0.12 to 1.2)", False),
        ("cobertura_90", "0.8831", True),
        ("cobertura_90", "0.883", False),
        ("slope", "1.2e-3", True),
        ("cuota_2018", "0.12345", True),
        ("cuota_2018", "0.1234", False),
        ("against", "3.214159", False),
    ],
)
def test_planted_decimals(tmp_path: Path, header: str, cell: str, caught: bool) -> None:
    path = plant(tmp_path, f"modelo,{header}\nb,{cell}\nc,1")
    assert bool(unexpected_decimals(path)) is caught


def test_decimals_and_columns_are_read_as_written() -> None:
    assert [decimals(x) for x in ("3", "3.10", "1,234.5", "1e-16", "1.5e3", "[withheld]", "")] == [0, 2, 1, 16, 0, 0, 0]
    assert score_columns(["mae", "mean_coverage", "gain_or_coverage", "margin"]) == {
        "mae": 2,
        "mean_coverage": 3,
        "gain_or_coverage": 2,
    }
