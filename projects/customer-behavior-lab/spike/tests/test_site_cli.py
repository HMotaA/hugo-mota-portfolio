"""B-020d: one command exports, validates and guards all site data (M3 plan, section 5)."""

import json
import subprocess
import sys

import pandas as pd
import pytest

from spike.src.site_export import cli as C
from spike.src.site_export import engine, evidence, galaxy, meta, persona, types

ROOT = C.REPO


@pytest.fixture
def scratch(tmp_path, monkeypatch):
    """Point every export at a temporary folder, so a test never rewrites the committed data."""
    out = tmp_path / "v1"
    out.mkdir()
    monkeypatch.setattr(galaxy, "OUT", out / "galaxy.json")
    monkeypatch.setattr(types, "OUT", out / "types.json")
    monkeypatch.setattr(engine, "OUT", out / "engine.json")
    monkeypatch.setattr(persona, "OUT", out / "persona.json")
    monkeypatch.setattr(evidence, "OUT", out / "evidence.json")
    monkeypatch.setattr(meta, "OUT", out / "meta.json")
    monkeypatch.setattr(meta, "DATA", out)
    return out


def test_schema_errors_is_empty_for_the_committed_data() -> None:
    data = galaxy.OUT.parent
    for name in C.DATASETS:
        assert C.schema_errors(name, json.loads((data / f"{name}.json").read_text())) == []


def test_schema_errors_names_the_dataset() -> None:
    errors = C.schema_errors("meta", {"contract": "site-data/v2"})
    assert errors and all(e.startswith("meta: ") for e in errors)


def test_leaked_2010_ids() -> None:
    doc = {"types": [{"customers": [{"customer_id": 5}, {"customer_id": 9}]}, {"customers": [{"customer_id": 2}]}]}
    assert C.leaked_2010_ids(doc, {9, 2, 100}) == [2, 9]
    assert C.leaked_2010_ids(doc, {100}) == []


def test_main_writes_valid_data_identical_to_the_committed_files(scratch) -> None:
    assert C.main([]) == 0
    committed = galaxy.REPO / "site" / "public" / "data" / "v1"
    for name in ("galaxy", "types", "engine", "persona", "evidence"):
        assert (scratch / f"{name}.json").read_bytes() == (committed / f"{name}.json").read_bytes()
    assert {p.name for p in scratch.iterdir()} == {"galaxy.json", "types.json", "engine.json", "persona.json",
                                                   "evidence.json", "meta.json"}
    assert C.DATASETS == ("galaxy", "types", "engine", "persona", "evidence", "meta")
    assert C.SHOWS_CUSTOMERS == ("types", "persona")


def test_main_fails_when_a_2010_customer_gets_in(scratch, tmp_path, monkeypatch, capsys) -> None:
    shown = json.loads((galaxy.REPO / "site/public/data/v1/types.json").read_text())["types"][0]["customers"][0]
    fake = tmp_path / "sealed.csv"
    pd.DataFrame({"customer_id": [shown["customer_id"], -1]}).to_csv(fake, index=False)
    monkeypatch.setattr(C, "SEALED_2010", fake)
    assert C.main([]) == 1
    assert f"customer {shown['customer_id']} is from 2010" in capsys.readouterr().err


def test_main_fails_when_a_2010_customer_reaches_chapter_3(scratch, tmp_path, monkeypatch, capsys) -> None:
    shown = json.loads((galaxy.REPO / "site/public/data/v1/persona.json").read_text())["types"][0]["customers"][0]
    fake = tmp_path / "sealed.csv"
    pd.DataFrame({"customer_id": [shown["customer_id"], -1]}).to_csv(fake, index=False)
    monkeypatch.setattr(C, "SEALED_2010", fake)
    assert C.main([]) == 1
    assert f"persona: customer {shown['customer_id']} is from 2010" in capsys.readouterr().err


def test_main_fails_when_persona_json_names_a_hidden_trait(scratch, monkeypatch, capsys) -> None:
    real_to_site = persona.to_site

    def leaky(*args: object) -> dict:
        doc = real_to_site(*args)  # type: ignore[arg-type]
        doc["types"][0]["customers"][0]["literacy"] = 0.4
        return doc

    monkeypatch.setattr(persona, "to_site", leaky)
    assert C.main([]) == 1
    assert "persona: forbidden key /types/0/customers/0/literacy" in capsys.readouterr().err


def test_main_fails_when_evidence_json_could_hold_customer_data(scratch, monkeypatch, capsys) -> None:
    real_to_site = evidence.to_site

    def leaky(*args: object) -> dict:
        doc = real_to_site(*args)  # type: ignore[arg-type]
        doc["ai_layer"]["examples"][0]["customer_id"] = 39130
        return doc

    monkeypatch.setattr(evidence, "to_site", leaky)
    assert C.main([]) == 1
    assert "evidence: /ai_layer/examples/0/customer_id" in capsys.readouterr().err


def test_main_fails_when_a_file_breaks_its_schema(scratch, monkeypatch, capsys) -> None:
    monkeypatch.setattr(meta, "LICENCE", "unknown")
    assert C.main([]) == 1
    assert "meta: " in capsys.readouterr().err


def test_site_export_never_imports_the_generator_or_reads_sealed() -> None:
    code = ("import sys, spike.src.site_export.cli; "
            "print([m for m in sys.modules if m.startswith('spike.src.generator')])")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]"
    for module in ("cli", "galaxy", "types", "meta", "tokens", "engine", "persona", "evidence"):
        assert '"sealed"' not in (ROOT / "spike" / "src" / "site_export" / f"{module}.py").read_text()
