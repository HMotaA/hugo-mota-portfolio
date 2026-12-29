"""Scan every commit that a push or a pull request brings for secrets, and fail when they were not all read.

`.github/workflows/secrets.yml` runs this after the gitleaks action, with the gitleaks program that the action installs.
The action alone reads too little: on a pull request only its first 30 commits, and never what a merge brings in. On
2026-12-28 that was 2 of 857 commits on a long pull request, and 0 on each push of a merge, all of them green.

What it reads:
  pull request     base..head
  push             before..after, with the commits that a merge brings
  new branch, tag  all its commits that are not on the default branch, even if another branch has them
  forced push      before..after; when GitHub no longer has `before`, the same as a new branch
  by hand          the whole history of every branch and tag
A merge commit is compared with its first parent, so a secret typed while solving a conflict is read too.

Fails: gitleaks finds something or stops with an error; gitleaks read fewer commits than git counts with text to read
(so 0 out of some is always a failure); the clone is not complete; the checkout holds a `.gitleaks.toml` or a
`.gitleaksignore`, which could switch rules off; gitleaks is missing although a commit is new. The action
installs nothing when GitHub lists no commit for a push: that passes only if every commit is on another branch.
A `.gitattributes` file cannot hide a text file: git is told to read none.

Cannot see, so a PASS does not cover:
  - binary files, and a text file that holds a NUL byte, which git takes for binary
  - the paths that gitleaks skips by default (images, fonts, some lockfiles and other generated files)
  - a line marked `gitleaks:allow`
  - secrets of a shape that gitleaks does not know
  - a push whose commit message says [skip ci]: GitHub does not start the workflow, so nothing is read and nothing fails
  - a pull request that changes this script or its workflow: the run uses the changed version, so read those changes

Usage (GitHub sets both variables):  GITHUB_EVENT_NAME=push GITHUB_EVENT_PATH=event.json python3 scan_secrets.py
Exit 0 PASS, 1 FAIL. Needs only git and python3.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

FOUND = 2  # the exit code asked of gitleaks when it finds a secret
CONFIGS = (".gitleaks.toml", ".gitleaksignore")
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"  # git's name for a folder with no file
MERGES = "--diff-merges=first-parent"
REMOTE = "refs/remotes/origin/"
SCANNED = re.compile(r"(\d+) commits scanned")
TEXT_FILE = re.compile(r"^\d+\t\d+\t", re.M)  # git writes "-" instead of the numbers for a binary file


def git(*args: str) -> str:
    """Return what a git command prints."""
    done = subprocess.run(["git", *args], capture_output=True, check=True)  # noqa: S603, S607
    return done.stdout.decode("utf-8", errors="replace").strip()


def commit(name: str) -> str:
    """Return the full number of a commit, or nothing when the clone does not have it (or it is all zeros)."""
    command = ["git", "rev-parse", "--verify", "--quiet", "--end-of-options", name + "^{commit}"]
    done = subprocess.run(command, capture_output=True, text=True, check=False)  # noqa: S603
    return done.stdout.strip() if done.returncode == 0 else ""


def new_ref(event: dict[str, Any], after: str) -> list[str]:
    """Return the commits of a branch or tag that are not on the default branch."""
    default = event["repository"]["default_branch"]
    main = commit(REMOTE + default)
    if event["ref"] == f"refs/heads/{default}" or not main:
        return [after]
    return [f"{main}..{after}"]


def commits_brought(name: str, event: dict[str, Any]) -> list[str]:
    """Return the `git log` arguments that list the commits of an event; none when a branch was deleted."""
    if name == "pull_request":
        base, head = event["pull_request"]["base"], event["pull_request"]["head"]
        old, new = commit(base["sha"]) or commit(REMOTE + base["ref"]), commit(head["sha"])
        if not old or not new:
            raise ValueError("the clone lacks the base or the head of the pull request")
        return [f"{old}..{new}"]
    if name == "push":
        if not event["after"].strip("0"):
            return []
        after, before = commit(event["after"]), commit(event["before"])
        if not after:
            raise ValueError("the clone lacks the pushed commit")
        return [f"{before}..{after}"] if before else new_ref(event, after)
    return ["--full-history", "--all"]


def with_text(what: list[str]) -> int:
    """Count the commits that gitleaks can read: those that add or change at least one text file."""
    log = git("log", "--format=%x00", "--numstat", "--diff-filter=d", MERGES, *what)
    return sum(bool(TEXT_FILE.search(part)) for part in log.split("\0"))


def not_elsewhere(event: dict[str, Any], what: list[str]) -> int:
    """Count the readable commits that no other branch holds."""
    own = REMOTE + event.get("ref", "").removeprefix("refs/heads/")
    refs = git("for-each-ref", "--format=%(refname)", REMOTE).splitlines()
    others = [r for r in refs if r not in (own, REMOTE + "HEAD")]
    return with_text([*what, "--not", *others]) if others else with_text(what)


def scan(what: list[str], expected: int) -> str:
    """Run gitleaks on the commits; return what is wrong, or nothing."""
    options = ["--redact", "-v", "--no-banner", "--no-color", f"--exit-code={FOUND}"]
    command = ["gitleaks", "git", *options, "--log-opts=" + " ".join([MERGES, *what]), "."]
    print(" ".join(command), flush=True)
    done = subprocess.run(command, stderr=subprocess.PIPE, check=False)  # noqa: S603
    said = done.stderr.decode("utf-8", errors="replace")
    print(said, flush=True)
    if done.returncode:
        return "gitleaks found a secret (above)" if done.returncode == FOUND else f"gitleaks stopped: {done.returncode}"
    found = SCANNED.search(said)
    if not found:
        return "gitleaks does not say how many commits it read"
    if int(found[1]) < expected:
        return f"gitleaks read {found[1]} of {expected} commits"
    return ""


def check(name: str, event: dict[str, Any]) -> tuple[bool, str]:  # noqa: PLR0911 - one return per reason
    """Scan what the event brings; return whether it passes, and why."""
    if git("rev-parse", "--is-shallow-repository") == "true":
        return False, "the clone is not complete: the checkout needs fetch-depth: 0"
    if found := [f for f in CONFIGS if os.path.lexists(f)]:
        return False, f"the checkout holds {' and '.join(found)}, which can switch rules off: remove it"
    try:
        what = commits_brought(name, event)
    except ValueError as error:
        return False, str(error)
    if not what:
        return True, "a branch was deleted: nothing to read"
    total, expected = int(git("rev-list", "--count", *what)), with_text(what)
    brought = f"{total} commit(s), {expected} with text to read"
    if not expected:
        return True, brought
    if not shutil.which("gitleaks"):
        if name == "push" and not event.get("commits") and not not_elsewhere(event, what):
            return True, f"{brought}, all of them on another branch already: not read again"
        return False, f"{brought}, and gitleaks is not installed: none was read"
    wrong = scan(what, expected)
    return not wrong, f"{brought}; {wrong or 'all read, no secret found'}"


def main() -> int:
    """Read the event that started the run, scan, and print the verdict."""
    os.environ["GIT_ATTR_SOURCE"] = EMPTY_TREE  # for git here and under gitleaks: no .gitattributes counts
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    ok, why = check(os.environ["GITHUB_EVENT_NAME"], event)
    print(f"{'PASS' if ok else 'FAIL'}  {why}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
