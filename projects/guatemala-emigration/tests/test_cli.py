"""Command lines say what is wrong with their arguments, and reports refuse a NaN (code audit of 2026-12-26)."""

import ast
import importlib
from pathlib import Path

import pandas as pd
import pytest

from src import dataset, part4_data, spatial
from src.cli import arguments

ROOT = Path(__file__).resolve().parents[1]
FIXED = {
    "budget_draws": 4, "budget_run": 3, "compare": 6, "dagchecks": 5, "dataset": 6, "emigrant_tables": 3, "geo2018": 5,
    "household_assets": 5, "household_types_run": 3, "knn_graph": 3, "lookalikes_run": 6, "mde": 2, "part2": 5,
    "part4_bakeoff": 7, "person_years": 3, "predict_ml_posthoc": 5, "rebuild": 3, "residual_checks": 6, "spatial": 6,
    "target2018": 6, "types_muni": 5,
}  # fmt: skip
DEFAULTS = {"cells": 4, "crops": 4, "eval_sets": 5, "reader_data": 3}
# Run once on the held-out departments and never again: their code stays as it ran.
ONCE = {"step9", "part4_locked"}


def test_arguments_returns_them_or_names_the_problem() -> None:
    assert arguments(["x", "y"], "data out") == ["x", "y"]
    with pytest.raises(ValueError, match=r"^expected 2 arguments: data out; got 1$"):
        arguments(["x"], "data out")
    with pytest.raises(ValueError, match=r"^expected 2 arguments: data out; got 0$"):
        arguments([], "data out")


@pytest.mark.parametrize(("name", "count"), sorted((FIXED | DEFAULTS).items()))
@pytest.mark.parametrize("change", [-1, 1])
def test_a_wrong_count_stops_before_any_file_is_read(name: str, count: int, change: int) -> None:
    given = ["/no/such/file"] * (count + change)
    with pytest.raises(ValueError, match=rf"^expected {count} arguments: .*; got {count + change}$"):
        importlib.import_module(f"src.{name}").main(given)


def test_no_main_unpacks_its_arguments_uncounted() -> None:
    """`a, b = argv` or `(Path(a) for a in argv)` gives an error that names nothing."""
    bad = []
    for path in sorted((ROOT / "src").glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Tuple) and path.stem in FIXED:
                code = ast.unparse(node.value)
                if "argv" in code and "arguments(" not in code:
                    bad.append(path.stem)
    assert bad == []


def test_written_reports_refuse_a_nan() -> None:
    """Every json.dumps whose text goes to a file passes allow_nan=False: a NaN is not valid JSON."""
    bad, seen = [], 0
    for path in sorted((ROOT / "src").glob("*.py")):
        if path.stem in ONCE or path.stem.startswith("agent_"):
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
                continue
            if node.func.attr != "write_text":
                continue
            for call in ast.walk(node):
                if isinstance(call, ast.Call) and ast.unparse(call.func) == "json.dumps":
                    seen += 1
                    if not any(k.arg == "allow_nan" and ast.unparse(k.value) == "False" for k in call.keywords):
                        bad.append(f"{path.stem}:{call.lineno}")
    assert seen > 20  # the scan found the writers
    assert bad == []


def test_messages_name_the_municipality() -> None:
    """A refused row is named by its code, never by its counts."""
    data = pd.DataFrame({"muni_2002": [101], "departamento": [1]})
    rate = pd.DataFrame({"departamento": [2], "emig_previa_1992_2002_pct": [1.0]})
    with pytest.raises(ValueError, match=r"department: \[1\]"):
        dataset.build(pd.DataFrame({"muni_2002": [101]}), rate, data)
    cells = pd.DataFrame({"dep": [1, 1], "muni_2002": [101, 102], "py": [5, 5], "ev": [1, 1]})
    inputs = pd.DataFrame({"muni_2002": [101], **dict.fromkeys(part4_data.INPUTS, 0.5)})
    with pytest.raises(ValueError, match=r"municipality without 2002 inputs: \[102\]"):
        part4_data.frame(cells, inputs, [], False)
    edges = pd.DataFrame({"muni_a": [101], "muni_b": [102], "km": [1.0]})
    with pytest.raises(ValueError, match=r"municipality without neighbours: \[103\]"):
        spatial.weights(edges, [101, 102, 103], 50.0)


def test_slow_tests_are_marked() -> None:
    """`make test-quick` leaves out the tests that take over 30 seconds; the gate and CI run them all."""
    for name, test in (("test_r_calls", "test_model_c_logs"), ("test_residual_checks", "test_re_table_real_r")):
        text = (ROOT / "tests" / f"{name}.py").read_text(encoding="utf-8")
        assert "@pytest.mark.slow" in text.split(f"def {test}(")[0].rsplit("\n\n", 1)[1]
    assert "not slow" in (ROOT / "Makefile").read_text(encoding="utf-8")
    assert "slow" not in (ROOT / ".gates").read_text(encoding="utf-8")
