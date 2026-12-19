"""Tests for src/agent_docs.py (M6 T-605, B-072): document sections and printed-report cells for the agent."""

from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest
import yaml

from src import agent_docs as ad
from src.agent_tools import connect
from src.publish_aggregates import build

DOC = """# Title

Intro line.

## 1. The verdicts

Urban share holds. Border distance does not.

### Part 2, stable

Five of 16 rows are stable.

## Limits

Municipal level only.
"""


@pytest.fixture
def root(tmp_path: Path) -> str:
    """A project root with two allowed documents, one not allowed, and a secret outside docs/."""
    d = tmp_path / "docs"
    d.mkdir()
    (d / "results-part2.md").write_text(DOC, encoding="utf-8")
    (d / "data-card.md").write_text("## Sources\n\nINE 2018 and the 2002 report.\n", encoding="utf-8")
    (d / "notes-private.md").write_text("## Secret\n\nnot for the agent\n", encoding="utf-8")
    (tmp_path / "CLAUDE.md").write_text("## Rules\n\nsecret\n", encoding="utf-8")
    return str(tmp_path)


def test_allowed_docs_lists_only_the_study_documents(root: str) -> None:
    assert list(ad.allowed_docs(root)) == ["data-card", "results-part2"]


def test_allowed_docs_on_the_real_project() -> None:
    names = ad.allowed_docs(".")
    assert {"data-card", "model-card", "results-part2", "prereg-part4", "data-decisions"} <= set(names)
    assert not any(n.startswith(("plan-", "ds-audit")) and n != "plan-emigration-drivers" for n in names)


def test_sections_split_at_level_2_and_3() -> None:
    s = ad.sections(DOC)
    assert [x["anchor"] for x in s] == ["top", "1-the-verdicts", "part-2-stable", "limits"]
    assert s[2]["title"] == "Part 2, stable"
    assert s[2]["body"] == "Five of 16 rows are stable."
    assert s[0]["body"] == "# Title\n\nIntro line.\n\n"


def test_lookup_lists_docs_then_sections_then_text(root: str) -> None:
    assert ad.lookup_study(root) == {"docs": ["data-card", "results-part2"]}
    listed = ad.lookup_study(root, "results-part2")
    assert listed["sections"][1] == {"section": "1-the-verdicts", "title": "1. The verdicts"}
    one = ad.lookup_study(root, "results-part2", "limits")
    assert one == {
        "doc": "results-part2",
        "section": "limits",
        "title": "Limits",
        "text": "Municipal level only.",
        "truncated": False,
    }


def test_lookup_truncates_long_sections(root: str) -> None:
    Path(root, "docs", "data-card.md").write_text("## Long\n\n" + "x" * 5000 + "\n", encoding="utf-8")
    out = ad.lookup_study(root, "data-card", "long")
    assert len(out["text"]) == ad.MAX_TEXT
    assert out["truncated"] is True


@pytest.mark.parametrize("doc", ["notes-private", "../CLAUDE", "CLAUDE", "results-part2.md", "/etc/hosts"])
def test_lookup_refuses_other_files(root: str, doc: str) -> None:
    assert ad.lookup_study(root, doc) == {"error": f"unknown document: {doc}"}


def test_lookup_unknown_section(root: str) -> None:
    assert ad.lookup_study(root, "results-part2", "nada") == {"error": "unknown section: nada"}


def test_query_needs_every_word_and_caps_hits(root: str) -> None:
    out = ad.lookup_study(root, query="rows stable")
    assert out == {
        "query": "rows stable",
        "more": False,
        "hits": [
            {
                "doc": "results-part2",
                "section": "part-2-stable",
                "title": "Part 2, stable",
                "snippet": "Five of 16 rows are stable.",
            }
        ],
    }
    assert ad.lookup_study(root, query="secret")["hits"] == []
    assert ad.lookup_study(root, query="rows nowhere")["hits"] == []
    assert ad.lookup_study(root, "data-card", query="stable")["hits"] == []
    many = "".join(f"## S{i}\n\nword here\n\n" for i in range(8))
    Path(root, "docs", "data-card.md").write_text(many, encoding="utf-8")
    capped = ad.lookup_study(root, query="word")
    assert len(capped["hits"]) == ad.MAX_HITS
    assert capped["more"] is True


@pytest.fixture(scope="module")
def con(tmp_path_factory: pytest.TempPathFactory) -> Iterator[duckdb.DuckDBPyConnection]:
    tables = yaml.safe_load(Path("config/agent.yaml").read_text(encoding="utf-8"))["allowed_tables"]
    db = str(tmp_path_factory.mktemp("agg") / "agg.duckdb")
    build(tables, db)
    c = connect(db)
    yield c
    c.close()


def test_scan_cell_one_variable(con: duckdb.DuckDBPyConnection) -> None:
    out = ad.scan_cell(con, "A1", 101, "poblacion_total")
    assert out == {
        "cells": [
            {
                "cuadro": "A1",
                "muni_2002": 101,
                "municipio": "Guatemala",
                "departamento": "Guatemala",
                "variable": "poblacion_total",
                "valor": 942348.0,
                "pagina_pdf": 68,
                "estado": "verificado: suma de municipios = departamento",
            }
        ]
    }


def test_scan_cell_all_variables_sorted(con: duckdb.DuckDBPyConnection) -> None:
    cells = ad.scan_cell(con, "A1", 101)["cells"]
    assert len(cells) > 1
    assert [c["variable"] for c in cells] == sorted(c["variable"] for c in cells)
    assert {c["muni_2002"] for c in cells} == {101}


def test_scan_cell_nothing_found(con: duckdb.DuckDBPyConnection) -> None:
    err = {"error": "no accepted cell for that table, municipality and variable"}
    assert ad.scan_cell(con, "A1", 101, "no_existe") == err
    assert ad.scan_cell(con, "Z9", 101) == err
    assert ad.scan_cell(con, "A1' OR '1'='1", 101) == err
