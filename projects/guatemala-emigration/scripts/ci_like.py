"""Run a project's tests as GitHub's machine would: a clean copy of the commit, only the packages CI would install.

The code is the studio's, word for word; `.gates` holds this project's call.

For a push from a Mac that has more installed than CI does (judge-review section 7). On 2026-12-26 two tests passed
every local gate and failed on GitHub, because the Mac's environment held packages that requirements.txt does not list
(Guatemala, PR 46).

What it does: clones HEAD into a temporary folder, so a file that is untracked, ignored or not committed is missing;
makes every installed package that CI would not install impossible to import, in the tests and in the Python programs
they start; takes the programs named with --hide-program off the PATH; then runs pytest on the clone. CI installs what
the requirements file lists (`-r` lines followed) and what those packages need, extras included; both are read from the
packages installed here. Pytest plugins load only when their package would be there. PYTHONPATH is not passed on. A
project installed in editable mode is read from the clone, never from the working folder.

Fails: a failing or erroring test, a run in which no test passed, a requirements file that lists nothing. Says, without
failing: uncommitted changes, which are not tested; a listed package whose version here is not the pin, or that is not
installed here; how many tests were skipped; the steps that the GitHub workflow runs before the tests and this check
does not (a data download, a build). What such a step makes can be copied from the working folder with --made PATH.

Cannot see, so a PASS is not a green CI: what differs between macOS and Linux (fonts, float digits, file-name case,
system programs, a package needed only on this system); another package or Python version than CI's; a listed package
that is missing or broken on CI; files outside the repository that a test reads by full path, HOME, and environment
variables that only this machine has; a program not named with --hide-program; a Python started with -I, -E or -S; CI
steps other than the tests. `gate.sh --clean` sees most of these where the repo has scripts/clean-test/run.sh.

Not supported: a project whose dependencies are only in pyproject.toml. Write them to a requirements file first (a
hashed lock, as code-audit asks: `uv pip compile --generate-hashes pyproject.toml`).

Usage, from the project folder, with the project's own Python:
  .venv/bin/python ci_like.py [--requirements requirements.txt ...] [--tests tests] [--hide NAME ...] [--keep NAME ...]
                              [--hide-program Rscript ...] [--made PATH ...] [--parts N]
--hide and --keep take import names (yaml, not PyYAML); --keep is for what CI installs in another way. --parts runs the
tests in N processes (default 1, as CI); pytest collects them in each, so its own settings decide what a test is.
Exit 0 PASS, 1 FAIL, 2 usage error (not a git repository, no such file in the commit, no pytest here).
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from importlib import metadata, util
from pathlib import Path

ALWAYS = {"pip", "setuptools", "wheel"}
MISSING = re.compile(r"No module named '([^'.]+)")
INCLUDE = re.compile(r"(?:-r|--requirement)[ =]*(\S+)")
GIT_ENV = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
NO_TESTS = 5  # pytest's exit code when it collected none: fine for one part, never for all
SHOWN = 40  # lines
# Loaded by every Python the tests start, before anything else. A hidden name is "not found", as on a machine without
# it, so `except ImportError`, importlib.util.find_spec and pytest.importorskip all behave as they do there. The clone's
# own code is never hidden, and code found in the working folder (an editable install) is looked up in the clone.
SITE = """import importlib.machinery, json, os, sys
WHAT = json.loads(os.environ["CI_LIKE"])
HIDDEN = set(WHAT["hidden"])
def inside(path, folder):
    return path == folder or path.startswith(folder + os.sep)
def place(spec):
    where = spec.origin if spec.has_location else next(iter(spec.submodule_search_locations or []), None)
    return os.path.realpath(where) if where else ""
class Hide:
    def __init__(self, finder): self._finder = finder
    def __getattr__(self, name): return getattr(self._finder, name)
    def find_spec(self, name, path=None, target=None):
        spec = self._finder.find_spec(name, path, target)
        if spec is None:
            return None
        where = place(spec)
        if inside(where, WHAT["clone"]):
            return spec
        if name.split(".")[0] in HIDDEN:
            return None
        if inside(where, WHAT["top"]) and not any(inside(where, p) for p in WHAT["python"]):
            up = 2 if spec.submodule_search_locations and spec.has_location else 1
            folder = where
            for _ in range(up):
                folder = os.path.dirname(folder)
            folder = WHAT["clone"] + folder[len(WHAT["top"]):]
            return importlib.machinery.PathFinder.find_spec(name, [folder])
        return spec
sys.meta_path[:] = [Hide(f) if hasattr(f, "find_spec") else f for f in sys.meta_path]
"""
# Pytest collects everything in every part, by its own settings; each part keeps its share of the files.
PARTS = """import os
import pytest
@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config, items):
    part, parts = map(int, os.environ["CI_LIKE_PART"].split("/"))
    files = sorted({i.nodeid.split("::")[0] for i in items})
    mine = set(files[part::parts])
    config.hook.pytest_deselected(items=[i for i in items if i.nodeid.split("::")[0] not in mine])
    items[:] = [i for i in items if i.nodeid.split("::")[0] in mine]
"""


@dataclass
class Listed:
    """What a requirements file asks for."""

    pins: dict[str, str] = field(default_factory=dict)  # the package, and its version when it is pinned with ==
    extras: dict[str, set[str]] = field(default_factory=dict)
    unread: list[str] = field(default_factory=list)


def normal(name: str) -> str:
    """Return a distribution name in its normal form (PEP 503)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def read_requirements(path: Path, into: Listed | None = None, seen: frozenset[Path] = frozenset()) -> Listed:
    """Return the packages that a requirements file lists, and those of the files it includes with -r."""
    from packaging.requirements import InvalidRequirement, Requirement  # noqa: PLC0415 - comes with pytest

    out = into if into is not None else Listed()
    text = re.sub(r"\\\r?\n", " ", path.read_text(encoding="utf-8-sig"))
    for raw in text.splitlines():
        line = re.sub(r"(^|\s)#.*", "", raw)
        line = re.sub(r"\s--?[A-Za-z][\w-]*[ =]\S+", "", line).strip() if not line.startswith("-") else line.strip()
        if include := INCLUDE.match(line):
            other = (path.parent / include[1]).resolve()
            if other not in seen:
                read_requirements(other, out, seen | {path.resolve()})
        elif line and not line.startswith("-"):
            try:
                need = Requirement(line)
            except InvalidRequirement:
                out.unread.append(line)
                continue
            exact = [s.version for s in need.specifier if s.operator == "==" and "*" not in s.version]
            out.pins[normal(need.name)] = exact[0] if exact else ""
            out.extras.setdefault(normal(need.name), set()).update(need.extras)
        elif re.match(r"(-e|--editable)\b", line):
            out.unread.append(line)
    return out


def installed_by(extras: dict[str, set[str]]) -> set[str]:
    """Return the listed packages and all that they need: a need counts when its marker holds here or on Linux."""
    from packaging.requirements import Requirement  # noqa: PLC0415 - comes with pytest

    linux = {"sys_platform": "linux", "platform_system": "Linux", "os_name": "posix", "platform_machine": "x86_64"}
    done: set[tuple[str, str]] = set()
    todo = [(name, extra) for name, wanted in extras.items() for extra in ("", *wanted)]
    while todo:
        name, extra = todo.pop()
        if (name, extra) in done:
            continue
        done.add((name, extra))
        try:
            needs = metadata.requires(name) or []
        except metadata.PackageNotFoundError:
            continue
        for need in map(Requirement, needs):
            if not need.marker or any(need.marker.evaluate({"extra": extra} | env) for env in ({}, linux)):
                todo += [(normal(need.name), e) for e in ("", *need.extras)]
    return {name for name, _ in done}


def hidden(names: Iterable[str], owners: dict[str, list[str]]) -> set[str]:
    """Return the importable names none of whose packages CI would have; `owners` maps a name to its distributions."""
    known = set(names) | ALWAYS
    return {name for name, packages in owners.items() if not known & {normal(p) for p in packages}}


def versions() -> dict[str, str]:
    """Return the version of each package installed here."""
    return {normal(d.metadata["Name"] or ""): d.version for d in metadata.distributions()}


def other_versions(pins: dict[str, str], here: dict[str, str]) -> list[str]:
    """Return the listed packages that are not here, or not in the pinned version."""
    out = [f"{name} is listed and not installed here" for name in sorted(pins.keys() - here.keys())]
    return out + [
        f"the version here is not the pinned one: {name} {here[name]} (pinned {pin})"
        for name, pin in sorted(pins.items())
        if pin and name in here and here[name] != pin
    ]


def plugins(names: set[str]) -> list[str]:
    """Return the pytest plugins of some packages, as options: loading all of them would meet the hidden ones."""
    found = {
        e.name
        for d in metadata.distributions()
        if normal(d.metadata["Name"] or "") in names
        for e in d.entry_points
        if e.group == "pytest11"
    }
    return [x for name in sorted(found) for x in ("-p", name)]


def path_without(path: str, programs: list[str], scratch: Path) -> str:
    """Return the PATH without some programs: a folder that holds one is replaced by links to the rest of it."""
    out = []
    for i, name in enumerate(d for d in path.split(os.pathsep) if d and Path(d).is_dir()):
        folder = Path(name)
        if any((folder / p).exists() for p in programs):
            links = scratch / f"path{i}"
            links.mkdir(parents=True)
            for f in folder.iterdir():
                if f.name not in programs:
                    (links / f.name).symlink_to(f)
            folder = links
        out.append(str(folder))
    return os.pathsep.join(out)


def setup_steps(workflow: str) -> list[str]:
    """Return the commands a workflow runs before the tests, in the jobs that run pytest, but not the pip installs."""
    out = []
    for job in re.split(r"^  (?=[\w-]+:[ \t]*$)", workflow, flags=re.M)[1:]:
        commands = []
        for m in re.finditer(r"^([ \t]*)(?:- )?run:[ \t]*(.*(?:\n(?:\1[ \t]+.*|[ \t]*)$)*)", job, re.M):
            lines = [x.strip() for x in m[2].splitlines()]
            commands.append(
                [x for x in lines if x and not re.fullmatch(r"[|>][-+\d]*|#.*|(?:working-directory|shell):.*", x)]
            )
        steps = [x for c in commands for x in c]
        tests = next((i for i, x in enumerate(steps) if "pytest" in x and "install" not in x), None)
        if tests is not None:
            out += [x for x in steps[:tests] if not re.search(r"\bpip3? (?:install|sync)\b", x)]
    return list(dict.fromkeys(out))


def notes(top: Path, folder: str) -> list[str]:
    """Return the setup steps that the repository's workflows run and this check does not."""
    texts = {}
    for path in sorted((top / ".github" / "workflows").glob("*.y*ml")):
        texts[path.name] = path.read_text(encoding="utf-8", errors="replace")
    mine = {n: t for n, t in texts.items() if folder == "." or folder in t}
    return [f"{name} runs before the tests: {step}" for name, t in mine.items() for step in setup_steps(t)]


@dataclass
class Result:
    """What one part of the run gave."""

    code: int
    passed: int
    skipped: int
    output: str


def run_part(project: Path, options: list[str], env: dict[str, str], report: Path) -> Result:
    """Run pytest in the clone and count what passed and what was skipped."""
    fixed = ["-p", "no:cacheprovider", "--continue-on-collection-errors", f"--junitxml={report}"]
    command = [sys.executable, "-m", "pytest", *fixed, *options]
    done = subprocess.run(  # noqa: S603 - this Python, on the project's own tests
        command, cwd=project, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, check=False
    )
    cases = list(ET.parse(report).iter("testcase")) if report.is_file() else []  # noqa: S314 - pytest wrote it
    marks = [{c.tag for c in case} for case in cases]
    passed = sum(not m & {"failure", "error", "skipped"} for m in marks)
    return Result(done.returncode, passed, sum("skipped" in m for m in marks), done.stdout + done.stderr)


def explain(output: str, names: set[str]) -> list[str]:
    """Return the lines that say what failed; a package hidden by this check is named as such."""
    lines = [x for x in output.strip().splitlines() if x.startswith(("FAILED", "ERROR", "E   "))]
    out = []
    for line in dict.fromkeys(lines):
        m = MISSING.search(line)
        out.append(line + ("  <- installed here, not in the requirements file" if m and m[1] in names else ""))
    return out[:SHOWN] or output.strip().splitlines()[-20:]


def git(*args: str) -> str:
    """Return what a git command prints."""
    command = ["git", *args]
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()  # noqa: S603


def arguments(argv: list[str]) -> argparse.Namespace:
    """Return the arguments."""
    ap = argparse.ArgumentParser(description="Run the tests as GitHub would: a clean copy, only what CI installs.")
    ap.add_argument("--requirements", nargs="+", default=["requirements.txt"])
    ap.add_argument("--tests", default="tests")
    ap.add_argument("--hide", nargs="+", action="extend", default=[])
    ap.add_argument("--keep", nargs="+", action="extend", default=[])
    ap.add_argument("--hide-program", nargs="+", action="extend", default=[])
    ap.add_argument("--made", nargs="+", action="extend", default=[])
    ap.add_argument("--parts", type=int, default=1)
    return ap.parse_args(argv)


def run_all(a: argparse.Namespace, scratch: Path, project: Path, names: set[str], known: set[str]) -> list[Result]:
    """Write the import hook, then run every part."""
    site, top = scratch / "site", Path(git("rev-parse", "--show-toplevel")).resolve()
    site.mkdir()
    (site / "sitecustomize.py").write_text(SITE, encoding="utf-8")
    (site / "ci_like_parts.py").write_text(PARTS, encoding="utf-8")
    python = sorted({str(Path(p).resolve()) for p in (sys.prefix, sys.base_prefix)})
    what = {"hidden": sorted(names), "clone": str(scratch / "clone"), "top": str(top), "python": python}
    env = os.environ | {
        "CI_LIKE": json.dumps(what),
        "PYTHONPATH": str(site),
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "PATH": path_without(os.environ["PATH"], a.hide_program, scratch / "bin"),
    }
    parts = max(1, a.parts)
    options = plugins(known) + (["-p", "ci_like_parts"] if parts > 1 else []) + [a.tests]

    def one(i: int) -> Result:
        return run_part(project, options, env | {"CI_LIKE_PART": f"{i}/{parts}"}, scratch / f"part{i}.xml")

    with ThreadPoolExecutor(parts) as pool:
        results = list(pool.map(one, range(parts)))
    if parts > 1 and any(r.code != NO_TESTS for r in results):
        for r in results:
            r.code = 0 if r.code == NO_TESTS else r.code
    return results


def verdict(results: list[Result], names: set[str], commit: str) -> int:
    """Print what failed and the verdict; return the exit code."""
    failed = [r for r in results if r.code]
    for line in dict.fromkeys(x for r in failed for x in explain(r.output, names)):
        print(f"FAIL  {line}")
    passed, skipped = sum(r.passed for r in results), sum(r.skipped for r in results)
    if not failed and not passed:
        print("FAIL  no test passed (all skipped?): this run shows nothing")
    ok = not failed and passed > 0
    print(
        f"{'PASS' if ok else 'FAIL'}  commit {commit} as on CI: {passed} test(s) passed, {skipped} skipped, "
        f"{len(failed)} of {len(results)} part(s) failed, {len(names)} installed package name(s) hidden"
    )
    return 0 if ok else 1


def unusable(project: Path, wanted: list[str], commit: str) -> str:
    """Return why the check cannot run on this commit, or nothing."""
    gone = [f for f in wanted if not (project / f).exists()]
    if "requirements.txt" in gone and (project / "pyproject.toml").is_file():
        return (
            f"no requirements.txt in commit {commit}. Dependencies that are only in pyproject.toml are not supported: "
            "write them to a requirements file, or name yours with --requirements"
        )
    return f"not in commit {commit}: {', '.join(gone)}" if gone else ""


def bring(paths: list[str], project: Path) -> str:
    """Copy into the clone what a CI step would make there; return what cannot be copied, or nothing."""
    here = Path.cwd().resolve()
    for name in paths:
        source, target = here / name, project / name
        if not source.exists() or not source.resolve().is_relative_to(here):
            return f"--made {name}: not in the project folder"
        if target.exists() and not source.is_dir():
            return f"--made {name}: it is in the commit already"
        for file in [f for f in source.rglob("*") if f.is_file()] if source.is_dir() else [source]:
            copy = target / file.relative_to(source)
            if not copy.exists():  # a file of the commit is never replaced
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(file, copy)
        print(f"WARN  copied from the working folder, as a CI step would make it: {name}")
    return ""


def check(a: argparse.Namespace, top: Path, commit: str, scratch: Path) -> int:
    """Clone the commit, work out what CI would have, and run the tests."""
    subprocess.run(["git", "clone", "-q", "--shared", "--no-tags", str(top), str(scratch / "clone")], check=True)  # noqa: S603, S607
    folder = Path.cwd().resolve().relative_to(top).as_posix()
    project = scratch / "clone" / folder
    if why := unusable(project, [*a.requirements, a.tests], commit) or bring(a.made, project):
        print(f"ERROR  {why}")
        return 2
    asked = Listed()
    try:
        for name in a.requirements:
            read_requirements(project / name, asked)
    except OSError as error:
        print(f"ERROR  a requirements file cannot be read: {error}")
        return 2
    if not asked.pins:
        print("FAIL  the requirements file lists no package")
        return 1
    known = installed_by(asked.extras)
    owned = {k: list(v) for k, v in metadata.packages_distributions().items()}
    names = (hidden(known, owned) - set(a.keep)) | set(a.hide)
    if "pytest" in names:
        print("FAIL  the requirements file does not list pytest: name the file CI installs it from")
        return 1
    said = [f"this line was not read: {x}" for x in asked.unread] + other_versions(asked.pins, versions())
    for line in said + [f"not reproduced: {x}" for x in notes(scratch / "clone", folder)]:
        print(f"WARN  {line}")
    return verdict(run_all(a, scratch, project, names, known | ALWAYS), names, commit)


def main(argv: list[str]) -> int:
    """Check that this can run here, then run it in a temporary folder."""
    a = arguments(argv)
    for name in GIT_ENV:
        os.environ.pop(name, None)
    try:
        top, commit = Path(git("rev-parse", "--show-toplevel")).resolve(), git("rev-parse", "--short", "HEAD")
    except (subprocess.CalledProcessError, OSError):
        print("ERROR  not in a git repository with a commit")
        return 2
    if util.find_spec("pytest") is None:
        print(f"ERROR  no pytest in {sys.executable}: run this with the project's own Python (.venv/bin/python)")
        return 2
    if git("status", "--porcelain"):
        print(f"WARN  uncommitted or untracked files are not tested: this runs commit {commit}")
    with tempfile.TemporaryDirectory() as tmp:
        return check(a, top, commit, Path(tmp).resolve())


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
