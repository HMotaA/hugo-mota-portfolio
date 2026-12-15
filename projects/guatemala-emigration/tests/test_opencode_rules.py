"""The coder's write guard: opencode.json denies edit and write on every protected path (T-000)."""

import json
from pathlib import Path

PROTECTED = ["tests/**", "data/**", "config/**", "docs/**", "briefs/**", "sealed/**", "scripts/**", "opencode.json",
             "pyproject.toml", ".gitignore", ".gates", "README.md", "CHANGELOG.md", "src/__init__.py",
             "contracts/**", "extraction/**", "site/schemas/**"]


def rules() -> list[dict]:
    """Read the permission rules of the project's opencode.json."""
    return json.loads((Path(__file__).parent.parent / "opencode.json").read_text(encoding="utf-8"))["permissions"]


def test_every_protected_path_is_denied_for_edit_and_write():
    """Each protected path has a deny rule for both edit and write."""
    denied = {(r["action"], r["resource"]) for r in rules() if r["effect"] == "deny"}
    missing = [(a, p) for p in PROTECTED for a in ("edit", "write") if (a, p) not in denied]
    assert missing == []


def test_outside_folders_are_denied_and_nothing_is_allowed_after_a_deny():
    """External folders are denied; the only allow rule is the first, catch-all one (later rules override it)."""
    r = rules()
    assert {"action": "external_directory", "resource": "*", "effect": "deny"} in r
    allows = [i for i, x in enumerate(r) if x["effect"] == "allow"]
    assert allows == [0]
