"""The coder's write guard: opencode.json denies edit and write on every path CLAUDE.md protects (T-000)."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
HEADING = "### Protected paths"


def protected() -> list[str]:
    """Read the bulleted paths under CLAUDE.md's protected-paths heading, up to the next heading."""
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    section = text.split(HEADING, 1)[1].split("\n#", 1)[0]
    return re.findall(r"^- `([^`]+)`\s*$", section, flags=re.MULTILINE)


def rules() -> list[dict]:
    """Read the permission rules of the project's opencode.json."""
    return json.loads((ROOT / "opencode.json").read_text(encoding="utf-8"))["permissions"]


def test_claude_md_lists_the_protected_paths():
    """The list exists, has no repeats, and includes the three folders T-000 added."""
    paths = protected()
    assert len(paths) == len(set(paths)) >= 3
    assert {"contracts/**", "extraction/**", "site/schemas/**"} <= set(paths)


def test_every_protected_path_is_denied_for_edit_and_write():
    """Each path CLAUDE.md protects has a deny rule for both edit and write."""
    denied = {(r["action"], r["resource"]) for r in rules() if r["effect"] == "deny"}
    missing = [(a, p) for p in protected() for a in ("edit", "write") if (a, p) not in denied]
    assert missing == []


def test_every_deny_rule_is_listed_in_claude_md():
    """No edit or write deny rule exists that CLAUDE.md does not list (the two stay in step)."""
    listed = set(protected())
    extra = sorted({r["resource"] for r in rules()
                    if r["effect"] == "deny" and r["action"] in ("edit", "write")} - listed)
    assert extra == []


def test_outside_folders_are_denied_and_nothing_is_allowed_after_a_deny():
    """External folders are denied; the only allow rule is the first, catch-all one (later rules override it)."""
    r = rules()
    assert {"action": "external_directory", "resource": "*", "effect": "deny"} in r
    allows = [i for i, x in enumerate(r) if x["effect"] == "allow"]
    assert allows == [0]
