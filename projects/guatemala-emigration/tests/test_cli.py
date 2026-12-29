"""Command lines say what is wrong with their arguments, and reports refuse a NaN (code audit of 2026-12-26)."""

import ast
import importlib
import json
import math
from pathlib import Path
from types import ModuleType

import pandas as pd
import pytest

from src import dataset, part4_data, spatial
from src.cli import arguments, need

ROOT = Path(__file__).resolve().parents[1]
FIXED = {
    "agent_questions": 4, "budget_draws": 4, "budget_run": 3, "compare": 6, "dagchecks": 5, "dataset": 6,
    "emigrant_tables": 3, "geo2018": 5, "household_assets": 5, "household_types_run": 3, "knn_graph": 3,
    "log_stats": 1, "lookalikes_run": 6, "mde": 2, "part2": 5, "part4_bakeoff": 7, "person_years": 3,
    "predict_ml_posthoc": 5, "publish_aggregates": 2, "rebuild": 3, "residual_checks": 6, "sensitivity": 11,
    "spatial": 6,
    "summaries": 1, "target2018": 6, "types_muni": 5,
}  # fmt: skip
DEFAULTS = {"cells": 4, "crops": 4, "eval_sets": 5, "reader_data": 3}
# Each checks its own count (some take optional arguments); compare, predict_ml_posthoc, seed_check only unpack a job.
COUNTED = {
    "compare", "emigrant_years", "gap_map", "geo_match", "gmm_full_check", "part4_addback", "part4_outputs",
    "part4_robust", "predict_ml_posthoc", "remittances", "seed_check", "site_export", "spatial_refits",
    "spatial_stability",
}  # fmt: skip
# Run once on the held-out departments and never again: their code stays as it ran.
ONCE = {"step9", "part4_locked"}


def load(name: str) -> ModuleType:
    """Import a module of src; skip the test where a package that only the Mac has is missing."""
    if name.startswith("reader_"):
        pytest.importorskip("torch", reason="torch is installed on the Mac only (requirements-extra.lock, M2)")
    return importlib.import_module(f"src.{name}")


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
        load(name).main(given)


def unpackings(path: Path) -> list[tuple[ast.Assign, str]]:
    """Return each tuple assignment fed by the command line, with the source that feeds it."""
    out = []
    for function in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(function, ast.FunctionDef):
            given = {}
            for node in function.body:
                if isinstance(node, ast.Assign):
                    code = ast.unparse(node.value)
                    code = given["given"] if code.endswith("in given)") else code
                    given[ast.unparse(node.targets[0])] = code
                    if isinstance(node.targets[0], ast.Tuple) and "arg" in code and "len(" not in code:
                        out.append((node, code))
    return out


def test_every_command_line_counts_and_names_its_arguments_in_order() -> None:
    """`a, b = argv` names nothing when it fails, and names in another order than the values would mislead."""
    bare, wrong, seen = [], [], 0
    for path in sorted((ROOT / "src").glob("*.py")):
        for node, code in unpackings(path):
            if "arguments(" not in code:
                bare.append(path.stem)
                continue
            seen += 1
            names = ast.unparse(node.targets[0]).strip("()").replace(",", "")
            if not names.startswith("rule *") and f"'{names}'" not in code:
                aliases = {"cfg_path seed_s out_s device": "config_yaml seed out_dir device"}
                if f"'{aliases.get(names)}'" not in code:
                    wrong.append(f"{path.stem}: {names}")
    assert seen == len(FIXED) + len(DEFAULTS) + 3
    assert wrong == []
    assert set(bare) == COUNTED | ONCE


def test_written_reports_refuse_a_nan() -> None:
    """Every json.dumps passes allow_nan=False, unless it is only printed or searched: a NaN is not valid JSON."""
    bad, seen = [], 0
    for path in sorted((ROOT / "src").glob("*.py")):
        if path.stem in ONCE or path.stem.startswith("agent_"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
        shown = [c for c in calls if ast.unparse(c.func) in {"print", "sys.stdout.write", "re.findall"}]
        exempt = {id(n) for c in shown for n in ast.walk(c)}
        for call in calls:
            if ast.unparse(call.func) == "json.dumps" and id(call) not in exempt:
                seen += 1
                if not any(k.arg == "allow_nan" and ast.unparse(k.value) == "False" for k in call.keywords):
                    bad.append(f"{path.stem}:{call.lineno}")
    assert seen > 30
    assert bad == []


@pytest.mark.parametrize(
    ("name", "given", "message"),
    [
        ("eval_sets", ["draw", "abcdef1", "x"], "expected 4 arguments: index hard ine_dir out; got 1"),
        ("seed_check", ["gp", "x"], "expected 4 arguments: data_csv geo_csv themes_json out_dir; got 1"),
        ("seed_check", ["gp", *"abcde"], "expected 4 arguments: data_csv geo_csv themes_json out_dir; got 5"),
        (
            "seed_check",
            ["ari", *"abcd"],
            "expected 5 arguments: data_csv geo_csv themes_json test_json out_dir; got 4",
        ),
        (
            "seed_check",
            ["ari", *"abcdef"],
            "expected 5 arguments: data_csv geo_csv themes_json test_json out_dir; got 6",
        ),
        ("seed_check", ["both", "x"], "unknown mode both: gp or ari"),
        ("seed_check", [], r"unknown mode \(none\): gp or ari"),
        ("blind_sheets", ["make", "x"], "expected 4 arguments: eval_dir crops_dir sheets_dir keys_dir; got 1"),
        ("reader_train", ["a", "1"], "expected 4 arguments: config_yaml seed out_dir device; got 2"),
        (
            "reader_train",
            ["a", "1", "o", "c", "x"],
            "expected 4 arguments: config_yaml seed out_dir device; got 5",
        ),
    ],
)
def test_optional_arguments_are_counted_too(name: str, given: list[str], message: str) -> None:
    with pytest.raises(ValueError, match=f"^{message}$"):
        load(name).main(given)


def test_a_diverged_training_run_still_leaves_a_card() -> None:
    """The card keeps the finite values and writes null for a NaN loss, so the run is not repeated from zero."""
    card = {"best_epoch": 1, "history": [{"loss": 0.5}, {"loss": math.nan}], "pair": (math.inf, 2)}
    safe = load("reader_train").finite(card)
    assert safe == {"best_epoch": 1, "history": [{"loss": 0.5}, {"loss": None}], "pair": [None, 2]}
    json.dumps(safe, allow_nan=False)
    source = (ROOT / "src" / "reader_train.py").read_text(encoding="utf-8")
    assert "json.dumps(finite(record)" in source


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


# What each command line that reads the 2018 files, or what is made from them, is given here: "?" is not there.
OUTSIDE = {
    "rebuild": "? crosswalk out", "person_years": "? crosswalk out", "target2018": "? ? crosswalk test_json out out",
    "geo2018": "? crosswalk border out out", "emigrant_tables": "? test_json out", "emigrant_years": "? out",
    "remittances": "? crosswalk test_json out", "household_assets": "? crosswalk ? test_json out",
    "household_types_run": "? test_json out", "lookalikes_run": "? dataset themes test_json types out",
    "types_muni": "? geo themes test_json out", "gmm_full_check": "? geo themes test_json assignment out",
    "part4_bakeoff": "? dataset geo themes test_json out out",
    "part4_addback": "? crosswalk dataset geo themes test_json summary coefficients out out",
}  # fmt: skip
IN_GIT = {
    "crosswalk": "data/crosswalk/crosswalk_2018_to_2002.csv", "border": "data/geo/frontera_mexico_ne10m.csv",
    "test_json": "config/test_departments.json", "themes": "config/themes.json", "geo": "data/derived/geo_2002.csv",
    "dataset": "data/derived/dataset_dev.csv", "assignment": "reports/tipos_municipios/asignacion.csv",
    "types": "reports/tipos_hogares", "summary": "reports/probabilidades/resumen.json",
    "coefficients": "reports/probabilidades/coeficientes.csv",
}  # fmt: skip


@pytest.mark.parametrize("name", sorted(OUTSIDE))
def test_a_file_that_a_clone_lacks_stops_with_a_message_that_says_where_to_get_it(name: str, tmp_path: Path) -> None:
    """In a clone the 2018 files are missing: the run must end in one plain sentence, not in a traceback."""
    given = {"?": str(tmp_path / "missing"), "out": str(tmp_path / "out")}
    argv = [given.get(word) or str(ROOT / IN_GIT[word]) for word in OUTSIDE[name].split()]
    with pytest.raises(SystemExit, match=r"^file not found: .*missing.*docs/REPRODUCE\.md") as stop:
        load(name).main(argv)
    assert isinstance(stop.value.code, str)  # Python prints it and exits with 1


def test_need_names_only_the_missing_files_and_lets_the_others_through(tmp_path: Path) -> None:
    here = tmp_path / "here.csv"
    here.write_text("a\n", encoding="utf-8")
    need(here, str(here))
    with pytest.raises(SystemExit, match=rf"^file not found: {tmp_path}/gone\.csv\. "):
        need(here, tmp_path / "gone.csv")


def test_the_page_that_the_message_names_has_the_files_the_hashes_and_the_address() -> None:
    page = (ROOT / "docs/REPRODUCE.md").read_text(encoding="utf-8")
    files = ("PERSONA - BDP.csv", "HOGAR_BDP.csv", "MIGRACION_BDP.csv", "VIVIENDA_BDP.csv")
    assert [text for text in (*files, "SHA-256", "ine.gob.gt") if text not in page] == []
