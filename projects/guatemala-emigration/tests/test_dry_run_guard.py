"""The coder launcher refuses a brief without a passing dry run at the current commit (B-092, 2026-12-19)."""

import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
NO_STAMP = 5
REELSAVER_BUSY = 3
OK_CHECKER = "../stu dio/pass.py"
BAD_CHECKER = "../stu dio/fail.py"


def sh(cmd: str, cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    """Run one bash command in cwd and return the finished process."""
    return subprocess.run(["bash", "-c", cmd], cwd=cwd, env=env, capture_output=True, text=True, check=False)  # noqa: S603, S607


def reelsaver_job(tmp_path: Path, pid: str) -> None:
    """Answer for this Mac's launchctl: ReelSaver's job with this process id, "-" when it is idle."""
    fake = tmp_path / "bin" / "launchctl"
    fake.write_text(f"#!/bin/sh\necho '{pid} 0 com.hugo.reelsaver'\n", encoding="utf-8")
    fake.chmod(0o755)


@pytest.fixture
def repo(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    """A throwaway git repo with the four scripts, one committed brief and a stamp folder outside it."""
    r = tmp_path / "re po"
    (r / "scripts").mkdir(parents=True)
    for name in ("run_coder.sh", "dry_run.sh", "dry_run_stamp.sh", "lms_guard.sh"):
        shutil.copy(SCRIPTS / name, r / "scripts" / name)
    (r / "brief.md").write_text("# Brief\n", encoding="utf-8")
    fake = tmp_path / "bin"
    fake.mkdir()
    reelsaver_job(tmp_path, "-")
    env = {
        "PATH": f"{fake}:/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(tmp_path),
        "DRY_RUN_STAMPS": str(tmp_path / "stamps"),
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.invalid",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.invalid",
    }
    sh("git init -q && git add -A && git commit -qm init", r, env)
    checkers = tmp_path / "stu dio"
    checkers.mkdir()
    for name, code in (("pass.py", 0), ("fail.py", 1)):
        (checkers / name).write_text(f"import sys\nsys.exit({code})\n", encoding="utf-8")
    return r, env


def test_dry_run_writes_a_stamp_only_on_exit_0(repo: tuple[Path, dict[str, str]]) -> None:
    r, env = repo
    failed = sh(f"DRY_RUN_SCRIPT='{BAD_CHECKER}' bash scripts/dry_run.sh brief.md", r, env)
    assert failed.returncode == 1
    assert not Path(env["DRY_RUN_STAMPS"]).exists()
    passed = sh(f"DRY_RUN_SCRIPT='{OK_CHECKER}' bash scripts/dry_run.sh brief.md", r, env)
    assert passed.returncode == 0
    assert len(list(Path(env["DRY_RUN_STAMPS"]).iterdir())) == 1


def test_guard_passes_only_for_the_stamped_commit_and_text(repo: tuple[Path, dict[str, str]]) -> None:
    r, env = repo
    check = "source scripts/dry_run_stamp.sh && require_dry_run brief.md"
    assert sh(check, r, env).returncode == NO_STAMP
    sh(f"DRY_RUN_SCRIPT='{OK_CHECKER}' bash scripts/dry_run.sh brief.md", r, env)
    assert sh(check, r, env).returncode == 0
    (r / "brief.md").write_text("# Brief, edited\n", encoding="utf-8")
    sh("git commit -qam edit", r, env)
    refused = sh(check, r, env)
    assert refused.returncode == NO_STAMP
    assert "No passing dry run for brief.md" in refused.stderr


def test_run_coder_refuses_before_starting_the_coder(repo: tuple[Path, dict[str, str]]) -> None:
    r, env = repo
    out = sh("bash scripts/run_coder.sh brief.md logs", r, env)
    assert out.returncode == NO_STAMP
    assert "bash scripts/dry_run.sh brief.md" in out.stderr
    assert not (r / "logs").exists()


def test_run_coder_waits_for_a_busy_reelsaver(repo: tuple[Path, dict[str, str]], tmp_path: Path) -> None:
    """The first check: whatever ReelSaver is really doing on this Mac, the test decides the answer."""
    r, env = repo
    reelsaver_job(tmp_path, "123")
    out = sh("bash scripts/run_coder.sh brief.md logs", r, env)
    assert out.returncode == REELSAVER_BUSY
    assert "ReelSaver is working" in out.stderr
    assert not (r / "logs").exists()


def test_run_coder_refuses_when_lm_studio_does_not_answer(repo: tuple[Path, dict[str, str]], tmp_path: Path) -> None:
    """A failing `lms ps` read as "no ReelSaver model loaded"; an answer without one is still idle."""
    r, env = repo
    lms = tmp_path / "bin" / "lms"
    for body, code in (("exit 1", REELSAVER_BUSY), ("echo '[]'", NO_STAMP), ("echo oops", REELSAVER_BUSY)):
        lms.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        lms.chmod(0o755)
        assert sh("bash scripts/run_coder.sh brief.md logs", r, env | {"LMS": str(lms)}).returncode == code


def test_a_missing_brief_or_argument_is_named(repo: tuple[Path, dict[str, str]]) -> None:
    """A mistyped brief got the hash of nothing as its stamp, and a missing argument a bare bash error."""
    r, env = repo
    typo = sh(f"DRY_RUN_SCRIPT='{OK_CHECKER}' bash scripts/dry_run.sh breif.md", r, env)
    assert (typo.returncode, Path(env["DRY_RUN_STAMPS"]).exists()) == (2, False)
    assert "No such brief: breif.md" in typo.stderr
    guard = sh("source scripts/dry_run_stamp.sh && require_dry_run breif.md", r, env)
    assert (guard.returncode, "No such brief" in guard.stderr) == (2, True)
    for cmd in ("bash scripts/dry_run.sh", "bash scripts/run_coder.sh brief.md"):
        out = sh(cmd, r, env)
        assert (out.returncode, "usage: " in out.stderr) == (2, True)


def test_run_coder_checks_the_stamp_before_the_coder_call() -> None:
    text = (SCRIPTS / "run_coder.sh").read_text(encoding="utf-8")
    assert text.index('require_dry_run "$BRIEF"') < text.index("opencode run")


def test_a_stamp_covers_one_brief_not_every_brief_at_that_commit(repo: tuple[Path, dict[str, str]]) -> None:
    r, env = repo
    (r / "other.md").write_text("# Another brief\n", encoding="utf-8")
    sh("git add -A && git commit -qm other", r, env)
    sh(f"DRY_RUN_SCRIPT='{OK_CHECKER}' bash scripts/dry_run.sh brief.md", r, env)
    assert sh("source scripts/dry_run_stamp.sh && require_dry_run brief.md", r, env).returncode == 0
    assert sh("source scripts/dry_run_stamp.sh && require_dry_run other.md", r, env).returncode == NO_STAMP
