"""The secret scan reads every commit of a push or pull request (scripts/scan_secrets.py at the repository's root).

gitleaks is not installed on the Mac or in this project's CI job, so a stand-in takes its place: it runs the same
`git log -p -U0` that gitleaks 8.24.3 runs, looks for one harmless marker, and prints the same count.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "scan_secrets.py"
MARK = "planted-" + "marker-that-is-no-secret"
ZERO = "0" * 40
STAND_IN = f"""#!{sys.executable}
import os, re, subprocess, sys
opts = next(a for a in sys.argv if a.startswith("--log-opts="))[len("--log-opts="):].split(" ")
log = subprocess.run(["git", "log", "-p", "-U0", *opts], capture_output=True, text=True, check=True).stdout
commits = []
for c in re.split(r"^commit ", log, flags=re.M)[1:]:
    files = re.split(r"^diff --git ", c, flags=re.M)[1:]
    if any(not re.search(r"^(deleted file|Binary files)", f, re.M) for f in files):  # gitleaks skips these files
        commits.append(c)
print(os.environ.get("SAYS", f"INF {{len(commits)}} commits scanned."), file=sys.stderr)
found = any(re.search(r"^\\+.*{MARK}", c, re.M) for c in commits)
sys.exit(int(os.environ.get("STOPS", 2 if found else 0)))
"""


class Repo:
    """A repository on "GitHub" (bare), the clone that a person pushes from, and the clone that the run checks out."""

    def __init__(self, folder: Path) -> None:
        self.folder, self.work, self.hub = folder, folder / "work", folder / "hub.git"
        self.bin = folder / "bin"
        self.bin.mkdir()
        (self.bin / "gitleaks").write_text(STAND_IN, encoding="utf-8")
        (self.bin / "gitleaks").chmod(0o755)
        self.run("init", "-q", "--bare", "-b", "main", str(self.hub), cwd=folder)
        self.run("clone", "-q", str(self.hub), str(self.work), cwd=folder)
        self.run("checkout", "-q", "-B", "main")
        self.first = self.add("start")
        self.push("main")

    def run(self, *args: str, cwd: Path | None = None) -> str:
        who = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]
        command = ["git", *who, *args]
        done = subprocess.run(command, cwd=cwd or self.work, capture_output=True, text=True, check=True)  # noqa: S603
        return done.stdout.strip()

    def add(self, name: str, text: str = "x") -> str:
        (self.work / name).write_text(text + "\n", encoding="utf-8")
        self.run("add", "-A")
        self.run("commit", "-q", "-m", name)
        return self.head()

    def head(self) -> str:
        return self.run("rev-parse", "HEAD")

    def branch(self, name: str, start: str = "main") -> None:
        self.run("checkout", "-q", "-B", name, start)

    def merge(self, name: str) -> str:
        self.run("merge", "-q", "--no-ff", "-m", f"merge {name}", name)
        return self.head()

    def push(self, name: str) -> None:
        self.run("push", "-q", "--force", "origin", name)

    def scan(self, name: str, event: dict, tools: str | None = None, depth: str = "", **env: str) -> tuple[int, str]:
        """Check out what GitHub has, as the workflow does (every branch and tag), and run the script there."""
        there = self.folder / "checkout"
        shutil.rmtree(there, ignore_errors=True)
        self.run("clone", "-q", *([depth] if depth else []), self.hub.as_uri(), str(there), cwd=self.folder)
        path = self.folder / "event.json"
        path.write_text(json.dumps({"repository": {"default_branch": "main"}} | event), encoding="utf-8")
        tools = str(self.bin) + os.pathsep if tools is None else tools
        env = {"GITHUB_EVENT_NAME": name, "GITHUB_EVENT_PATH": str(path), "PATH": tools + os.environ["PATH"]} | env
        command, env = [sys.executable, str(SCRIPT)], os.environ | env
        done = subprocess.run(command, cwd=there, env=env, capture_output=True, text=True, check=False)  # noqa: S603
        return done.returncode, done.stdout + done.stderr


def pushed(before: str, after: str, ref: str = "refs/heads/main", commits: tuple[str, ...] = ("one",)) -> dict:
    return {"before": before, "after": after, "ref": ref, "commits": [{"id": c} for c in commits]}


def request(base: str, head: str) -> dict:
    return {"pull_request": {"base": {"sha": base, "ref": "main"}, "head": {"sha": head}}}


def old_settings_find(repo: Repo, first: str, last: str) -> bool:
    """Read what the action alone reads: from the first to the last commit it was given, no merge, first parents."""
    return MARK in repo.run("log", "-p", "-U0", "--no-merges", "--first-parent", f"{first}^..{last}")


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


def test_a_merge_push_is_read_whole(repo: Repo) -> None:
    repo.branch("side")
    first = repo.add("a", MARK)
    repo.add("a", "gone again")
    repo.run("checkout", "-q", "main")
    after = repo.merge("side")
    repo.push("main")
    assert not old_settings_find(repo, first, after)
    code, out = repo.scan("push", pushed(repo.first, after))
    assert code == 1
    assert "3 commit(s), 3 with text to read; gitleaks found a secret" in out


def test_a_secret_typed_in_the_merge_itself_is_read(repo: Repo) -> None:
    repo.branch("side")
    repo.add("a")
    repo.run("checkout", "-q", "main")
    repo.merge("side")
    (repo.work / "a").write_text(MARK, encoding="utf-8")
    repo.run("commit", "-q", "-a", "--amend", "--no-edit")
    repo.push("main")
    assert repo.scan("push", pushed(repo.first, repo.head()))[0] == 1


def test_a_long_pull_request_is_read_beyond_its_first_page(repo: Repo) -> None:
    repo.branch("long")
    ids = [repo.add(f"f{i}", MARK if i == 33 else "x") for i in range(35)]
    repo.push("long")
    assert not old_settings_find(repo, ids[0], ids[29])
    code, out = repo.scan("pull_request", request(repo.first, ids[-1]))
    assert (code, "35 commit(s), 35 with text" in out) == (1, True), out


def test_a_clean_pull_request_passes(repo: Repo) -> None:
    repo.branch("clean")
    head = repo.add("f")
    repo.push("clean")
    code, out = repo.scan("pull_request", request(repo.first, head))
    assert (code, "PASS  1 commit(s), 1 with text to read; all read" in out) == (0, True), out


def test_a_new_branch_is_read_even_when_another_branch_holds_its_commits(repo: Repo) -> None:
    repo.branch("one")
    head = repo.add("f", MARK)
    repo.push("one")
    repo.branch("two", "one")
    repo.push("two")
    assert repo.scan("push", pushed(ZERO, head, "refs/heads/two"))[0] == 1


def test_a_forced_push_is_read_with_and_without_the_old_commit(repo: Repo) -> None:
    repo.branch("b")
    old = repo.add("f")
    repo.push("b")
    repo.branch("b")
    new = repo.add("g", MARK)
    repo.push("b")
    code, out = repo.scan("push", pushed(old, new, "refs/heads/b"))
    assert (code, "1 commit(s), 1 with text" in out) == (1, True), out
    repo.run("push", "-q", "origin", f"{old}:refs/heads/kept")
    code, out = repo.scan("push", pushed(old, new, "refs/heads/b"))
    assert (code, "1 commit(s), 1 with text" in out) == (1, True), out


def test_the_first_push_of_the_default_branch_and_a_run_by_hand_read_everything(repo: Repo) -> None:
    repo.add("f", MARK)
    head = repo.add("f")
    repo.push("main")
    assert repo.scan("push", pushed(ZERO, head))[0] == 1
    code, out = repo.scan("workflow_dispatch", {})
    assert (code, "3 commit(s), 3 with text" in out) == (1, True), out


@pytest.mark.parametrize(
    ("env", "why"),
    [
        ({"SAYS": "INF 0 commits scanned."}, "gitleaks read 0 of 2 commits"),
        ({"SAYS": "INF 1 commits scanned."}, "gitleaks read 1 of 2 commits"),
        ({"SAYS": "nothing"}, "does not say how many"),
        ({"STOPS": "1"}, "gitleaks stopped: 1"),
    ],
)
def test_a_scan_that_did_not_read_everything_fails(repo: Repo, env: dict[str, str], why: str) -> None:
    repo.add("f")
    head = repo.add("g")
    repo.push("main")
    code, out = repo.scan("push", pushed(repo.first, head), **env)
    assert (code, why in out) == (1, True), out


def test_a_clone_that_is_not_complete_fails(repo: Repo) -> None:
    head = repo.add("f")
    repo.push("main")
    code, out = repo.scan("push", pushed(repo.first, head), depth="--depth=1")
    assert (code, "fetch-depth: 0" in out) == (1, True), out


def test_without_gitleaks_only_commits_already_on_another_branch_pass(repo: Repo) -> None:
    if shutil.which("gitleaks"):
        pytest.skip("gitleaks is installed here")
    repo.branch("one")
    head = repo.add("f")
    repo.push("one")
    alone = pushed(ZERO, head, "refs/heads/one", commits=())
    assert repo.scan("push", alone, tools="")[0] == 1
    repo.run("push", "-q", "origin", "one:two")
    code, out = repo.scan("push", pushed(ZERO, head, "refs/heads/two", commits=()), tools="")
    assert (code, "on another branch already" in out) == (0, True), out
    assert repo.scan("push", pushed(ZERO, head, "refs/heads/two"), tools="")[0] == 1


def test_a_gitattributes_line_does_not_hide_a_text_file(repo: Repo) -> None:
    repo.add(".gitattributes", "*.py -diff")
    head = repo.add("k.py", MARK)
    repo.push("main")
    code, out = repo.scan("push", pushed(repo.first, head))
    assert (code, "2 commit(s), 2 with text to read; gitleaks found a secret" in out) == (1, True), out


@pytest.mark.parametrize("name", [".gitleaks.toml", ".gitleaksignore"])
def test_a_gitleaks_config_in_the_checkout_fails(repo: Repo, name: str) -> None:
    head = repo.add(name)
    repo.push("main")
    code, out = repo.scan("push", pushed(repo.first, head))
    assert (code, f"the checkout holds {name}" in out) == (1, True), out


def test_commits_with_nothing_to_read_do_not_count_as_unread(repo: Repo) -> None:
    (repo.work / "start").unlink()
    repo.run("commit", "-q", "-a", "-m", "only a deletion")
    (repo.work / "image").write_bytes(bytes(range(256)))
    repo.run("add", "-A")
    repo.run("commit", "-q", "-m", "only a binary file")
    head = repo.add("f")
    repo.push("main")
    code, out = repo.scan("push", pushed(repo.first, head))
    assert (code, "3 commit(s), 1 with text to read; all read" in out) == (0, True), out


def test_nothing_to_read_passes(repo: Repo) -> None:
    assert repo.scan("push", pushed(repo.first, ZERO, "refs/heads/gone"))[0] == 0
    (repo.work / "start").unlink()
    repo.run("commit", "-q", "-a", "-m", "only a deletion")
    repo.push("main")
    code, out = repo.scan("push", pushed(repo.first, repo.head()))
    assert (code, "1 commit(s), 0 with text" in out) == (0, True), out
