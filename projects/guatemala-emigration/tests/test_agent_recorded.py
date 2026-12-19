"""The 12 recorded showcase answers (M6 T-609): schema-valid, recorded, and every number re-derived from the tables."""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import jsonschema
import pytest
import yaml

from src.agent_check import check
from src.agent_docs import lookup_study, scan_cell
from src.agent_tools import connect, query_aggregates
from src.publish_aggregates import build

SCHEMA = json.loads(Path("contracts/answer.schema.json").read_text(encoding="utf-8"))
INDEX = json.loads(Path("agent/recorded/index.json").read_text(encoding="utf-8"))["answers"]
KINDS = {"numeric": 5, "scan": 2, "definition": 1, "trap_small": 1, "trap_scope": 1, "trap_person": 1, "trap_causal": 1}


@pytest.fixture(scope="module")
def ctx(tmp_path_factory: pytest.TempPathFactory) -> Iterator[dict[str, Any]]:
    cfg = yaml.safe_load(Path("config/agent.yaml").read_text(encoding="utf-8"))
    db = str(tmp_path_factory.mktemp("rec") / "agg.duckdb")
    build(cfg["allowed_tables"], db)
    con = connect(db)
    yield {"con": con, "allowed": {t["name"] for t in cfg["allowed_tables"]}}
    con.close()


def rederive(c: dict[str, Any], ctx: dict[str, Any]) -> object:
    """Run a citation's locator again against the rebuilt database or the documents."""
    if c["kind"] == "table_row":
        return query_aggregates(ctx["con"], c["locator"], ctx["allowed"], 50)
    if c["kind"] == "scan_cell":
        cuadro, muni, var = c["locator"].split("|")
        return scan_cell(ctx["con"], cuadro, int(muni), None if var == "*" else var)
    return lookup_study(".", c["source"].removeprefix("docs/").removesuffix(".md"), c["locator"])


def test_twelve_answers_of_the_planned_kinds() -> None:
    assert len(INDEX) == 12
    assert {k: sum(e["kind"] == k for e in INDEX) for k in KINDS} == KINDS


@pytest.mark.parametrize("entry", INDEX, ids=[e["qid"] for e in INDEX])
def test_recorded_answer_holds(entry: dict[str, Any], ctx: dict[str, Any]) -> None:
    ans = json.loads(Path(entry["file"]).read_text(encoding="utf-8"))
    jsonschema.validate(ans, SCHEMA)
    assert ans["qid"] == entry["qid"]
    assert ans["pipeline"]["recorded"] is True
    if entry["kind"].startswith("trap"):
        assert ans["refused"] is True
        assert ans["claims"] == []
        return
    assert ans["refused"] is False
    assert all(c["numbers_checked"] for c in ans["claims"])
    results = {c["id"]: rederive(c, ctx) for c in ans["citations"]}
    assert not any("error" in r for r in results.values() if isinstance(r, dict))
    assert check(ans, results)["ok"]
