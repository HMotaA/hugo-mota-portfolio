"""Tests for the Makefile targets (M0 T-010) and scripts/check_prereg.py (make check-prereg)."""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_prereg as cp  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("make") is None, reason="make not installed")
STUBS = {
    "eval-extraction": "M1",
    "desk": "M3",
    "budget": "M4",
    "part4-cells": "M7",
    "live": "M6",
}


def _make(*args: str) -> subprocess.CompletedProcess:
    """Run make in the project folder and capture its output."""
    make = shutil.which("make") or "make"
    return subprocess.run([make, "-s", *args], cwd=ROOT, capture_output=True, text=True, check=False)  # noqa: S603 - fixed arguments


def _commands() -> list[str]:
    """Every make target named in CLAUDE.md's Commands table."""
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    table = text[text.index("## Commands") :]
    return sorted(set(re.findall(r"`make ([a-z0-9-]+)`", table)))


def test_help_lists_every_command_of_claude_md() -> None:
    """`make help` prints every target of the Commands table, each with a description, and check-prereg."""
    out = _make("help")
    assert out.returncode == 0
    listed = {line.split()[0] for line in out.stdout.splitlines() if line.strip()}
    want = set(_commands()) | {"check-prereg", "help"}
    assert len(_commands()) >= 15
    assert want <= listed
    assert all(len(line.split()) > 1 for line in out.stdout.splitlines() if line.strip())


@pytest.mark.parametrize(("target", "milestone"), sorted(STUBS.items()))
def test_stubs_say_not_built_and_fail(target: str, milestone: str) -> None:
    """A stub prints 'not built yet (<milestone>)' and exits non-zero, so no one mistakes it for a run."""
    out = _make(target)
    assert out.returncode != 0
    assert out.stdout.startswith(f"not built yet ({milestone})")


def test_open_part4_test_refuses() -> None:
    """The locked departments were opened once; the target refuses and names the date."""
    out = _make("open-part4-test")
    assert out.returncode != 0
    assert out.stdout.startswith("refused:")
    assert "2026-12-14" in out.stdout


def test_rebuild_points_to_p3() -> None:
    """The rebuild was done in P3; the target says where instead of rerunning on the microdata."""
    out = _make("rebuild")
    assert out.returncode != 0
    assert out.stdout.startswith("done in P3: src/rebuild.py")


def test_real_targets_use_the_gates_python() -> None:
    """test, lint, check-prereg and audit2018 run .venv/bin/python (dry run, nothing executed)."""
    for target in ("test", "lint", "check-prereg", "audit2018", "paths"):
        out = _make("-n", target)
        assert out.returncode == 0, target
        assert out.stdout.startswith(".venv/bin/python"), target


def _tree(tmp_path: Path, config: str, prereg: str | None) -> Path:
    """Write a project tree with one config file and, optionally, one prereg doc."""
    (tmp_path / "config").mkdir()
    (tmp_path / "docs").mkdir()
    (tmp_path / "config/reader.yaml").write_text(config, encoding="utf-8")
    if prereg is not None:
        (tmp_path / "docs/prereg-reader.md").write_text(prereg, encoding="utf-8")
    return tmp_path


CONFIG = "seed: 1\nbars: {R1_error_max: 0.010, R3_ece_max: 0.02}\nexplainer:\n  bars: {agree_min: 0.80}\n"
GOOD = (
    "# Prereg\n\n```yaml\n# bars: config/reader.yaml bars\n{R1_error_max: 0.01, R3_ece_max: 0.02}\n```\n\n"
    "```yaml\n# bars: config/reader.yaml explainer.bars\nagree_min: 0.8\n```\n"
)


def test_check_prereg_equal_blocks_pass(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Equal values pass whatever their formatting; both blocks are reported OK."""
    assert cp.main([str(_tree(tmp_path, CONFIG, GOOD))]) == 0
    out = capsys.readouterr().out
    assert out.count("OK    prereg-reader.md") == 2
    assert "PASS  2 declared" in out


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("R3_ece_max: 0.02}", "R3_ece_max: 0.03}"),  # a changed bar
        ("{R1_error_max: 0.01, R3_ece_max: 0.02}", "{R1_error_max: 0.01}"),  # a dropped bar
        ("agree_min: 0.8\n", "agree_min: 0.8\nextra: 1\n"),  # an added bar
        ("explainer.bars", "explainer.barz"),  # a key path that does not exist
        ("config/reader.yaml bars", "config/missing.yaml bars"),  # a source that does not exist
        ("agree_min: 0.8\n", "agree_min: [0.8\n"),  # a block that does not parse
    ],
)
def test_check_prereg_planted_differences_fail(tmp_path: Path, old: str, new: str) -> None:
    """Every planted difference fails."""
    assert GOOD.count(old) == 1
    assert cp.main([str(_tree(tmp_path, CONFIG, GOOD.replace(old, new)))]) == 1


def test_check_prereg_undeclared_bars_fail(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Bars that no prereg declares fail, also when only one of two blocks was deleted."""
    assert cp.main([str(_tree(tmp_path, CONFIG, None))]) == 1
    out = capsys.readouterr().out
    assert "FAIL  config/reader.yaml bars: no prereg declares" in out
    assert "FAIL  config/reader.yaml explainer.bars: no prereg declares" in out
    (tmp_path / "docs/prereg-reader.md").write_text(GOOD[: GOOD.rindex("```yaml")])
    assert cp.main([str(tmp_path)]) == 1
    assert "PASS" not in capsys.readouterr().out


def test_check_prereg_a_block_it_cannot_read_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A `# bars:` line outside a well-formed block (here a yml fence) was skipped, so its bars went unchecked."""
    bad = GOOD.replace("```yaml\n# bars: config/reader.yaml bars", "```yml\n# bars: config/reader.yaml bars")
    assert cp.main([str(_tree(tmp_path, CONFIG, bad))]) == 1
    assert "2 '# bars:' line(s), 1 block(s) could be read" in capsys.readouterr().out


def test_check_prereg_on_a_folder_without_configs_fails(tmp_path: Path) -> None:
    """A wrong project root has nothing to check; that isn't a pass."""
    assert cp.main([str(tmp_path)]) == 1


def test_check_prereg_on_this_repo(capsys: pytest.CaptureFixture[str]) -> None:
    """The real tree passes; the agent, reader and router bars wait for their milestones' preregs."""
    assert cp.main([str(ROOT)]) == 0
    out = capsys.readouterr().out
    for cfg in ("config/agent.yaml bars", "config/reader.yaml bars", "config/router.yaml explainer.bars"):
        assert cfg in out


def test_cells_runs_the_m1_chain_in_order() -> None:
    """`make -n cells` lists the T-102 to T-104 steps in their order."""
    out = _make("-n", "cells").stdout
    steps = ["scripts/m1_ocr_pages.sh", "scripts/m1_boxes.py", "scripts/m1_box_test.py", "-m src.cells", "-m src.crops"]
    positions = [out.find(s) for s in steps]
    assert -1 not in positions
    assert positions == sorted(positions)


def test_train_reader_runs_the_m2_night_script() -> None:
    """`make -n train-reader` runs the M2 script, which checks the pushed rule before it trains."""
    out = _make("-n", "train-reader").stdout
    assert "bash scripts/m2_train_all.sh" in out
    script = (ROOT / "scripts" / "m2_train_all.sh").read_text(encoding="utf-8")
    assert script.index("rule_check.py docs/prereg-reader.md --require-pushed") < script.index("src.reader_train")
    assert "run/heavy.lock" in script
