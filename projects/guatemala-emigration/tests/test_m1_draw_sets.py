"""Tests for scripts/m1_draw_sets.py: the draw runs only while the prereg equals its last commit."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("m1_draw_sets", ROOT / "scripts" / "m1_draw_sets.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["m1_draw_sets"] = mod
    spec.loader.exec_module(mod)
    return mod


def test_prereg_commit_refuses_a_changed_file(tmp_path):
    ds = _load()

    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)  # noqa: S603, S607

    git("init", "-q")
    (tmp_path / "docs").mkdir()
    rule = tmp_path / ds.PREREG
    rule.write_text("rule\n", encoding="utf-8")
    git("add", ".")
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "rule")
    assert len(ds.prereg_commit(tmp_path)) >= 7
    rule.write_text("rule changed\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="differs from its last commit"):
        ds.prereg_commit(tmp_path)


def test_main_passes_the_commit(monkeypatch):
    ds = _load()
    seen = []
    monkeypatch.setattr(ds, "prereg_commit", lambda root: "abc1234")
    monkeypatch.setattr(ds.eval_sets, "draw_main", lambda argv: seen.append(argv) or 0)
    assert ds.main(["x"]) == 0
    assert seen == [["abc1234", "x"]]
