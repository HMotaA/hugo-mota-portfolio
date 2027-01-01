"""A script of docs/checks says in one line which file or argument is missing (2026-12-29)."""

import ast
import csv
import errno
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ROOT / "docs/checks"
MODULES = {  # imported by other scripts, never started by hand; fit-audit/inventory.py reads public files only
    "cluster-intervals/random_slope.py",
    "bias-analysis/fitter.py", "committee/common.py", "committee/fitter.py", "design-power/power_models.py",
    "design-power/power_world.py", "design-power/replica/proc.py", "design-power/replica/world.py",
    "finding3/common.py",
    "fit-audit/inventory.py", "fit-audit/laplace.py",
    "gp-starts/fast.py", "holm-spread/multilevel.py", "holm-spread/study.py",
    "interval-coverage/fitter.py", "map-refit/nested.py",
    "misread-stress/findings.py", "misread-stress/plant.py",
    "municipal-history/common.py", "neighbour-intervals/methods.py", "part3-lean/lean.py",
    "part4-coverage/fitter.py", "part4-replication/fitter.py",
    "plain_errors.py", "reread/place.py",
    "reread/check_batch.py",  # a reader starts a copy of it alone; it names a missing file itself
    "rates-coverage/engine.py", "rates-coverage/simulate.py", "rates-intervals/student.py",
    "rates-intervals/tails.py", "replication-2/laml.py",
    "urban-shape/shape_lib.py",
}  # fmt: skip
NUMBA = {  # these load compiled fitters before their own first line of work
    "design-power/matched.py",
    "design-power/tables.py",
    "fit-audit/families.py", "fit-audit/mixtures.py", "fit-audit/part4.py", "interval-coverage/run.py",
    "interval-coverage/stress.py", "misread-stress/run.py",
}  # fmt: skip


def script(path: Path, name: str) -> ModuleType:
    """Load a script by path."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(tmp_path: Path, name: str, *args: str, **more: str) -> subprocess.CompletedProcess[str]:
    """Start a script in a copy that holds only public files, with an empty home; it can't write in the project."""
    if name in NUMBA:
        pytest.importorskip("numba", reason="the study scripts' compiled fitter is installed on the Mac only")
    skip = shutil.ignore_patterns("__pycache__", "*.png", "*.txt", "*.npz")
    shutil.copytree(CHECKS, tmp_path / "docs/checks", ignore=skip)
    for folder in ("config", "data", "reports", "src"):
        (tmp_path / folder).symlink_to(ROOT / folder)
    env = os.environ | {"HOME": str(tmp_path), "PYTHONDONTWRITEBYTECODE": "1"} | more
    call = [sys.executable, f"docs/checks/{name}", *args]
    return subprocess.run(call, cwd=tmp_path, env=env, capture_output=True, text=True, check=False)  # noqa: S603


@pytest.mark.parametrize(
    ("name", "args", "wanted"),
    [
        ("extraction/crop_check.py", ["gone.jsonl"], "gone.jsonl"),
        ("replication/starts_types.py", ["gone.txt"], "found: gone.txt. "),  # NumPy's own kind of error
        ("desk/recompute.py", [".", "gone.jsonl"], "gone.jsonl"),  # DuckDB's own kind of error
        ("extraction/more_checks.py", ["gone.jsonl", "scratch"], "gone.jsonl"),  # was the error of a second program
        ("part4/refit_spread.py", [], "sealed/person_years/cells_a.parquet"),
        ("part4/heldout_departments.py", [], "sealed/part4/bakeoff_out/ganador.json"),
        ("interval-coverage/run.py", ["table", "scratch"], "scratch/"),  # was "need at least one array"
        ("interval-coverage/stress.py", ["table", "scratch"], "scratch/"),  # wrote empty tables instead
        ("design-power/tables.py", ["scratch"], "scratch/power__today__18__0.jsonl"),
        ("rates-coverage/recount.py", ["config"], "config/*/data_*.npz"),  # reported a difference of 0 instead
    ],
)
def test_a_missing_file_is_named_in_one_line(tmp_path: Path, name: str, args: list[str], wanted: str) -> None:
    got = run(tmp_path, name, *args)
    assert got.returncode == 1
    lines = got.stderr.strip().splitlines()
    assert len(lines) == 1, got.stderr
    assert lines[0].startswith("file not found: ")
    assert wanted in lines[0]
    assert "docs/REPRODUCE.md" in lines[0]


def test_a_missing_setting_is_named(tmp_path: Path) -> None:
    got = run(tmp_path, "fit-audit/mixtures.py", "homes", "scratch", "1", MICRODATA_2018="")
    assert got.returncode == 1
    assert got.stderr.startswith("MICRODATA_2018 is not set")


@pytest.mark.parametrize("name", ["fit-audit/families.py", "fit-audit/part4.py"])
def test_an_unknown_step_shows_the_usage(tmp_path: Path, name: str) -> None:
    got = run(tmp_path, name, "nothing", "scratch")
    assert got.stderr.startswith("missing or unknown argument. Usage: .venv/bin/python docs/checks/")


@pytest.mark.parametrize("gone", ["__file__", "__doc__"])
def test_the_line_needs_nothing_that_python_clears_at_the_end(tmp_path: Path, gone: str) -> None:
    """GitHub's Python 3.14.11 clears a script's __file__ before its last error is shown; 3.14.6 does not."""
    folder = tmp_path / "docs/checks"
    folder.mkdir(parents=True)
    shutil.copy(CHECKS / "plain_errors.py", folder)
    text = '"""Usage: python docs/checks/x.py <folder>"""\nimport sys\n'
    text += 'sys.path.insert(0, "docs/checks")\nimport plain_errors\n'
    (folder / "x.py").write_text(f"{text}del {gone}\nsys.argv[1]\n")
    call = [sys.executable, "docs/checks/x.py"]
    got = subprocess.run(call, cwd=tmp_path, capture_output=True, text=True, check=False)  # noqa: S603
    assert got.returncode == 1
    assert got.stderr == "missing or unknown argument. Usage: python docs/checks/x.py <folder>\n"


@pytest.mark.parametrize("name", ["part4_hand_check.py", "undercount/undercount.py", "agent/recompute.py"])
def test_a_missing_argument_shows_the_usage(tmp_path: Path, name: str) -> None:
    got = run(tmp_path, name)
    assert got.returncode == 1
    assert got.stderr.startswith("missing or unknown argument. Usage: ")
    assert f"{Path(name).name} <" in got.stderr
    assert len(got.stderr.strip().splitlines()) == 1


def test_the_full_traceback_can_be_asked_for(tmp_path: Path) -> None:
    assert "Traceback" in run(tmp_path, "desk/rerun.py", ".", "gone.jsonl", FULL_TRACEBACK="1").stderr


def test_any_other_error_keeps_its_traceback() -> None:
    m = script(CHECKS / "plain_errors.py", "plain_errors_test")
    here = Path(__file__).resolve()
    argv: list[str] = []
    with pytest.raises(ValueError, match="invalid literal") as other:
        int("x")
    assert m.plain(here, "", other.value, other.value.__traceback__) is None
    with pytest.raises(IndexError) as own:
        argv.pop()
    assert m.plain(here, "", own.value, None) is None
    with pytest.raises(IndexError) as gone:
        str(argv[0])
    line = m.plain(here, "Usage: python test_plain_errors.py WORK", gone.value, gone.value.__traceback__)
    assert line == "missing or unknown argument. Usage: python test_plain_errors.py WORK"
    assert sys.excepthook is not m.show  # a test that loads a script changes nothing


def test_need_and_files_name_what_is_missing(tmp_path: Path) -> None:
    m = script(CHECKS / "plain_errors.py", "plain_errors_test")
    (tmp_path / "b.csv").write_text("x", encoding="utf-8")
    (tmp_path / "a.csv").write_text("x", encoding="utf-8")
    m.need(tmp_path / "a.csv")
    assert [p.name for p in m.files(tmp_path, "*.csv")] == ["a.csv", "b.csv"]
    with pytest.raises(FileNotFoundError) as gone:
        m.need(tmp_path / "a.csv", tmp_path / "c.csv")
    assert gone.value.errno == errno.ENOENT
    assert gone.value.filename == str(tmp_path / "c.csv")
    with pytest.raises(FileNotFoundError) as none:
        m.files(tmp_path, "*.npy")
    assert none.value.filename == str(tmp_path / "*.npy")


def test_every_script_started_by_hand_uses_it() -> None:
    left = []
    for path in sorted(CHECKS.rglob("*.py")):
        name = str(path.relative_to(CHECKS))
        body = ast.parse(path.read_text(encoding="utf-8")).body
        imports = [x.names[0].name for x in body if isinstance(x, ast.Import)]
        if name not in MODULES and "plain_errors" not in imports:
            left.append(name)
    assert left == []


def test_finding3_writes_no_table_before_it_has_every_fold(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(sys, "path", [str(CHECKS / "finding3"), str(ROOT), *sys.path])
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        monkeypatch.setenv(name, "1")
    m = script(CHECKS / "finding3/refits.py", "finding3_refits_test")
    monkeypatch.setattr(m.c, "WORK", tmp_path / "work")
    monkeypatch.setattr(m.c, "HERE", tmp_path)
    depts = list(range(1, 19))
    assert len(m.inputs(depts)) == 1 + 2 * 18 + 4 * 153 + 2 * 5 * 18
    with pytest.raises(FileNotFoundError):
        m.main()
    assert list(tmp_path.iterdir()) == []


@pytest.fixture
def inventory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """Return inventory.py on a small project: one file in the plan, one in the note."""
    m = script(CHECKS / "fit-audit/inventory.py", "inventory_test")
    folder = tmp_path / "docs/checks/fit-audit"
    folder.mkdir(parents=True)
    (tmp_path / "docs/checks/x").mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "src/old.py").write_text("m.fit(x)\n", encoding="utf-8")
    (tmp_path / "docs/checks/x/new.py").write_text("m.fit(x)\n", encoding="utf-8")
    (folder / "RULE.md").write_text("| src/old.py |\n\n## Files that came later\n\n- `x/new.py`\n", encoding="utf-8")
    (folder / "inventory.txt").write_text("the audit's day\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return m


def test_the_inventory_says_which_files_came_later(inventory: ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    inventory.main([])
    out = capsys.readouterr().out
    assert "2 files with fitting calls; 1 assigned in RULE.md" in out
    assert "outside its plan: docs/checks/x/new.py" in out
    assert "not named in RULE.md: none" in out
    assert (inventory.HERE / "inventory.txt").read_text(encoding="utf-8") == "the audit's day\n"
    inventory.main(["--write"])
    assert "src/old.py" in (inventory.HERE / "inventory.txt").read_text(encoding="utf-8")


def test_the_inventory_stops_at_a_file_nobody_named(inventory: ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    Path("docs/checks/x/ne.py").write_text("m.fit(x)\n", encoding="utf-8")  # part of a name is not the name
    Path("src/third.py").write_text("m.fit(x)\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        inventory.main([])
    assert "not named in RULE.md: src/third.py, docs/checks/x/ne.py" in capsys.readouterr().out


def test_the_rule_names_every_fitting_file(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.chdir(ROOT)
    script(CHECKS / "fit-audit/inventory.py", "inventory_test").main([])
    out = capsys.readouterr().out
    assert "not named in RULE.md: none" in out
    found, planned = map(int, re.match(r"(\d+) files with fitting calls; (\d+) assigned", out).groups())
    later = [p.removeprefix("docs/checks/") for p in out.splitlines()[1].split("its plan: ")[1].split(", ")]
    assert len(later) == found - planned
    with (CHECKS / "fit-audit/fits.csv").open(encoding="utf-8") as f:
        cells = [p.strip() for r in csv.DictReader(f) for p in re.split("[;,]", r["script"])]
    scripts = {p.removeprefix("docs/checks/") for p in cells}
    audited = [p for p in later if p in scripts]
    page = " ".join((CHECKS / "fit-audit/README.md").read_text(encoding="utf-8").split())
    assert f"finds {found} files with a fitting call. The rule's plan covers {planned}." in page
    assert f"The other {len(later)} were added after it" in page
    assert f"read fits of {len(audited)} of the {len(later)}" in page
    assert f"The other {len(later) - len(audited)} were never audited here" in page
    named = page.split("rows in `fits.csv`: ")[1].split(". **")[0]
    assert sorted(re.findall("`([^`]+)`", named)) == sorted(audited)


def test_pages_say_what_the_condensed_history_cannot_show() -> None:
    log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    line = " ".join(log.split("checks have only a condensed public history: ")[1].split(". So have")[0].split())
    names = re.findall("`([^`]+)`", line)
    assert len(names) == 11
    pages = {n: " ".join((CHECKS / n / "README.md").read_text(encoding="utf-8").split()) for n in names}
    assert [n for n, t in pages.items() if "history was condensed, so it cannot show that order" not in t] == []
    for p in ("README.md", "docs/REPRODUCE.md", "docs/model-card.md", "site/src/limits/Limits.tsx"):
        text = " ".join((ROOT / p).read_text(encoding="utf-8").split())
        assert "11 later checks (26 to 29 December) and those since then" in text, p  # no last date, so none goes stale
    every = {p: p.read_text(encoding="utf-8") for p in CHECKS.glob("*/README.md")}
    assert [p for p, t in every.items() if re.search(r"local,\s+not\s+pushed", t)] == []


def test_a_missing_program_is_not_called_a_missing_file() -> None:
    """Without R, a check said that the repository does not hold the file Rscript."""
    m = script(CHECKS / "plain_errors.py", "plain_errors_test")
    with pytest.raises(FileNotFoundError) as gone:
        subprocess.run(["no-such-program"], check=False)  # noqa: S607
    line = m.plain(Path(__file__), "", gone.value, gone.value.__traceback__)
    assert line == "program not found: no-such-program. docs/REPRODUCE.md says what the checks need."
