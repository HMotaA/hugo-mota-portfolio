"""Count code lines by git blame: before or since 26 December 2026, and from a commit that names a brief.

usage, from the project folder: python docs/checks/code-authorship/count.py [commit]    (default: c7b57b93)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import re
import subprocess
from collections import Counter

import pandas as pd

HERE = Path(__file__).parent
COMMIT = "c7b57b93"
SINCE = 1798264800  # 2026-12-26 00:00 in Guatemala (UTC-6)
SCOPES = {"src": "src", "site/src": "site", "site/scripts": "site", "scripts": "scripts", "docs/checks": "docs/checks"}
SUFFIXES = (".py", ".R", ".ts", ".tsx", ".css", ".mjs", ".sh")
BRIEF = re.compile(r"\bB-\d{3}")


def git(*args: str) -> str:
    """Return what a git command prints; a failed command stops the count."""
    return subprocess.run(["git", *args], capture_output=True, text=True, errors="replace", check=True).stdout


def blamed(commit: str, name: str) -> list[tuple[str, int]]:
    """Return each line's commit and author time."""
    out, sha = [], ""
    for line in git("blame", "--line-porcelain", commit, "--", name).split("\n"):
        if head := re.match(r"([0-9a-f]{40}) \d+ \d+", line):
            sha = head[1]
        elif line.startswith("author-time "):
            out.append((sha, int(line.split()[1])))
    return out


def tally(lines: list[tuple[str, str, int]], subjects: dict[str, str]) -> pd.DataFrame:
    """Count lines (scope, commit, time) per scope and period, with those whose commit subject names a brief."""
    n = Counter(
        (scope, "since" if when >= SINCE else "before", bool(BRIEF.search(subjects[sha]))) for scope, sha, when in lines
    )
    rows = []
    for scope in dict.fromkeys(SCOPES.values()):
        row: dict[str, object] = {"scope": scope}
        for period in ("before", "since"):
            row[period] = n[scope, period, True] + n[scope, period, False]
            row[f"{period}_brief"] = n[scope, period, True]
        rows.append(row)
    return pd.DataFrame(rows)


def main(commit: str = COMMIT) -> None:
    """Write lines.csv."""
    lines = []
    for folder, scope in SCOPES.items():
        for name in git("ls-tree", "-r", "--name-only", commit, "--", folder).split("\n"):
            if name.endswith(SUFFIXES):
                lines += [(scope, sha, when) for sha, when in blamed(commit, name)]
    subjects = {sha: git("log", "-1", "--format=%s", sha) for sha in {sha for _, sha, _ in lines}}
    tally(lines, subjects).to_csv(HERE / "lines.csv", index=False)


if __name__ == "__main__":
    main(*sys.argv[1:2])
