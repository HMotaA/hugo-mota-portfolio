"""The check that runs the tests as GitHub's machine would (scripts/ci_like.py), in a throwaway environment.

The cases are the studio's (judge-review, test_ci_like.py); the last test reads this project's own requirements.
"""

import os
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

from scripts import ci_like

ROOT = Path(__file__).resolve().parents[1]
PINS = "numpy==2.4.0 \\\n    --hash=sha256:00\nPyYAML==6.0.3 ; python_version > '3'\nuvicorn[standard]==0.30  # web\n"
OWNERS = {
    "numpy": ["numpy"],
    "yaml": ["PyYAML"],
    "uvicorn": ["uvicorn"],
    "numba": ["numba"],
    "pip": ["pip"],
    "google": ["protobuf", "numpy"],
}
USES = "import planted_extra\n\n\ndef test_it():\n    assert planted_extra.VALUE == 1\n"
CLEAN = "import planted_listed\n\n\ndef test_it():\n    assert planted_listed.VALUE == 1\n"
OPTIONAL = """import importlib.util
import pytest


def test_guarded():
    pytest.importorskip("planted_extra")


def test_find_spec():
    assert importlib.util.find_spec("planted_extra") is None


def test_try():
    try:
        import planted_extra
    except ImportError:
        planted_extra = None
    assert planted_extra is None
"""
CHILD = """import subprocess
import sys


def test_child():
    subprocess.run([sys.executable, "-c", "import planted_extra"], check=True)
"""
PROGRAM = """import shutil


def test_program():
    assert shutil.which("planted-tool")
    assert shutil.which("planted-other")
"""
DATA = "from pathlib import Path\n\n\ndef test_data():\n    assert Path('data.txt').read_text() == 'x'\n"
OWN = "import src.thing\n\n\ndef test_own():\n    assert src.thing.VALUE == 2\n"
PLUGIN = "def test_fixture(planted_fixture):\n    assert planted_fixture == 1\n"
SKIPPED = "import pytest\n\n\n@pytest.mark.skip\ndef test_it():\n    pass\n"


def package(  # noqa: PLR0913
    site: Path,
    name: str,
    code: str = "VALUE = 1\n",
    plugin: bool = False,
    needs: tuple[str, ...] = (),
    extras: tuple[str, ...] = (),
) -> None:
    """Put a made-up package in an environment, as an installer would leave it."""
    (site / f"{name}.py").write_text(code, encoding="utf-8")
    info = site / f"{name}-1.0.dist-info"
    info.mkdir()
    more = [f"Provides-Extra: {e}" for e in extras] + [f"Requires-Dist: {n}" for n in needs]
    (info / "METADATA").write_text(
        "\n".join(["Metadata-Version: 2.1", f"Name: {name}", "Version: 1.0", *more]) + "\n", encoding="utf-8"
    )
    (info / "RECORD").write_text(f"{name}.py,,\n", encoding="utf-8")
    if plugin:
        (info / "entry_points.txt").write_text(f"[pytest11]\n{name} = {name}\n", encoding="utf-8")


def imports(*names: str) -> str:
    """A test that imports some packages."""
    return "".join(f"import {n}\n" for n in names) + "\n\ndef test_it():\n    assert True\n"


class Lab:
    """A throwaway environment and repositories to run ci_like.py in."""

    def __init__(self, root: Path) -> None:
        self.root, self.count = root, 0
        subprocess.run(  # noqa: S603
            [sys.executable, "-m", "venv", "--system-site-packages", "--without-pip", str(root / "venv")], check=True
        )
        self.python = root / "venv/bin/python"
        site = Path(
            subprocess.check_output(  # noqa: S603
                [str(self.python), "-c", "import sysconfig as s; print(s.get_path('purelib'))"], text=True
            ).strip()
        )
        for name in (
            "planted_extra",
            "planted_listed",
            "planted_dep",
            "planted_deep",
            "planted_more",
            "planted_mac",
            "planted_linux",
            "planted_win",
        ):
            package(site, name, needs=("Planted.Deep>=1",) if name == "planted_dep" else ())
        package(
            site,
            "planted_needs",
            extras=("more",),
            needs=(
                "planted-dep[any]>=1",
                'planted-more; extra == "more"',
                f'planted-mac; sys_platform == "{sys.platform}"',
                'planted-linux; platform_system == "Linux"',
                'planted-win; sys_platform == "win32"',
            ),
        )
        self.site = site
        package(
            site,
            "planted_plugin",
            "import pytest\n\n\n@pytest.fixture\ndef planted_fixture():\n    return 1\n",
            plugin=True,
        )
        package(site, "src")  # another project left its own "src" in the environment
        self.tools = root / "tools"
        self.tools.mkdir()
        for name in ("planted-tool", "planted-other"):
            (self.tools / name).write_text("#!/bin/sh\n", encoding="utf-8")
            (self.tools / name).chmod(0o755)

    def git(self, repo: Path, *args: str) -> None:
        subprocess.run(  # noqa: S603
            [  # noqa: S607
                "git",
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@t",
                "-c",
                "core.hooksPath=/dev/null",
                "-c",
                "commit.gpgsign=false",
                *args,
            ],
            cwd=repo,
            check=True,
            capture_output=True,
        )

    def run(
        self,
        files: dict[str, str],
        pins: tuple[str, ...],
        args: tuple[str, ...],
        untracked: dict[str, str],
        folder: str,
    ) -> tuple[int, str]:
        self.count += 1
        repo = self.root / f"repo{self.count}"
        project = repo / folder
        lock = {"requirements.txt": "\n".join(["pytest", "planted_listed==1.0", *pins]) + "\n"}
        project.mkdir(parents=True)
        editable = self.site / "planted_editable.pth"
        editable.write_text(f"{project / 'lib'}\n", encoding="utf-8")  # an editable install of this project
        self.git(repo, "init", "-q")
        for batch, tracked in ((lock | files, True), (untracked, False)):
            for name, text in batch.items():
                path = (repo if name.startswith(".github") else project) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            if tracked:
                self.git(repo, "add", "-A")
                self.git(repo, "commit", "-qm", "test")
        env = os.environ | {"PATH": f"{self.tools}{os.pathsep}{os.environ['PATH']}"}
        done = subprocess.run(  # noqa: PLW1510, S603
            [str(self.python), str(ROOT / "scripts/ci_like.py"), *args],
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
        )
        editable.unlink()
        return done.returncode, done.stdout + done.stderr


T = "tests/test_a.py"
CUSTOM = "[pytest]\npython_files = check_*.py test_*.py\n"
BROKEN = "def test_it():\n    assert False\n"
MIXED = "import pytest\n\n\ndef test_a():\n    pass\n\n\n@pytest.mark.skip\ndef test_b():\n    pass\n"
LIB = "from planted_project import VALUE\n\n\ndef test_it():\n    assert VALUE == 1\n"
KEEP = ("--keep", "planted_project")
WORKFLOW = """on: push
jobs:
  other:
    steps:
      - run: make unrelated
  tests:
    defaults:
      run:
        working-directory: projects/one
    steps:
      - uses: actions/checkout@v5
      - name: Install
        run: pip install -r requirements.txt
      - run: scripts/fetch_data.sh
      - name: Build
        run: |
          # a comment
          make tables
          python -m pytest projects/one -q
      - run: make after
"""
RUNS = [  # (name, files, extra pins, arguments, untracked files, expected exit, text that must appear)
    ("only listed packages", {T: CLEAN}, (), (), {}, 0, "PASS  commit"),
    (
        "the real fault: a package the file does not list",
        {T: USES},
        (),
        (),
        {},
        1,
        "installed here, not in the requirements file",
    ),
    (
        "what a listed package needs, and what that needs",
        {T: imports("planted_needs", "planted_dep", "planted_deep")},
        ("planted_needs==1.0",),
        (),
        {},
        0,
        "PASS",
    ),
    ("an extra that was asked for", {T: imports("planted_more")}, ("planted_needs[more]==1.0",), (), {}, 0, "PASS"),
    ("an extra that was not", {T: imports("planted_more")}, ("planted_needs==1.0",), (), {}, 1, "installed here, not"),
    (
        "needs for this system and for Linux",
        {T: imports("planted_mac", "planted_linux")},
        ("planted_needs",),
        (),
        {},
        0,
        "PASS",
    ),
    ("a need for another system", {T: imports("planted_win")}, ("planted_needs",), (), {}, 1, "installed here, not"),
    (
        "a file included with -r",
        {T: USES, "more/base.txt": "-r ../requirements.txt\nplanted_extra\n"},
        ("-r more/base.txt",),
        (),
        {},
        0,
        "PASS",
    ),
    ("the same package, listed", {T: USES}, ("planted_extra==1.0",), (), {}, 0, "1 test(s) passed"),
    ("the same package, listed without a pin", {T: USES}, ("planted-extra>=1",), (), {}, 0, "1 test(s) passed"),
    ("the same package, kept by name", {T: USES}, (), ("--keep", "planted_extra"), {}, 0, "1 test(s) passed"),
    ("the fault in a program the test starts", {T: CHILD}, (), (), {}, 1, "FAILED tests/test_a.py::test_child"),
    ("a listed package in a program the test starts", {T: CHILD}, ("planted_extra==1.0",), (), {}, 0, "PASS"),
    ("tests that cope without the package", {T: OPTIONAL}, (), (), {}, 0, "2 test(s) passed"),
    ("a listed package hidden by name", {T: CLEAN}, (), ("--hide", "planted_listed"), {}, 1, "No module named"),
    ("a file that was never committed", {T: DATA}, (), (), {"data.txt": "x"}, 1, "FileNotFoundError"),
    ("the same file, committed", {T: DATA, "data.txt": "x"}, (), (), {}, 0, "PASS"),
    ("untracked files are said aloud", {T: CLEAN}, (), (), {"notes.txt": "x"}, 0, "WARN  uncommitted or untracked"),
    (
        "a program CI does not have",
        {T: PROGRAM},
        (),
        ("--hide-program", "planted-tool"),
        {},
        1,
        "FAILED tests/test_a.py::test_program",
    ),
    (
        "its neighbour stays",
        {T: PROGRAM.replace('which("planted-tool")', 'which("planted-other")')},
        (),
        ("--hide-program", "planted-tool"),
        {},
        0,
        "PASS",
    ),
    (
        "the project's own src is not hidden",
        {T: OWN, "src/__init__.py": "", "src/thing.py": "VALUE = 2\n"},
        (),
        (),
        {},
        0,
        "PASS",
    ),
    ("a listed pytest plugin loads", {T: PLUGIN}, ("planted_plugin==1.0",), (), {}, 0, "PASS"),
    ("an unlisted pytest plugin does not", {T: PLUGIN}, (), (), {}, 1, "fixture 'planted_fixture' not found"),
    (
        "another version than the pin",
        {T: USES},
        ("planted_extra==2.0",),
        (),
        {},
        0,
        "WARN  the version here is not the pinned one: planted-extra 1.0 (pinned 2.0)",
    ),
    ("every test skipped", {T: SKIPPED}, (), (), {}, 1, "no test passed"),
    ("no test at all", {"tests/readme.txt": "x"}, (), (), {}, 1, "no tests ran"),
    (
        "parts: a file that does not load fails every part",
        {T: CLEAN, "tests/deep/test_b.py": USES, "tests/c_test.py": CLEAN},
        (),
        ("--parts", "3"),
        {},
        1,
        "2 test(s) passed, 0 skipped, 3 of 3 part(s)",
    ),
    (
        "two files and another tests folder",
        {"checks/test_a.py": USES, "dev.txt": "planted_extra==1.0\n"},
        (),
        ("--tests", "checks", "--requirements", "requirements.txt", "dev.txt"),
        {},
        0,
        "PASS",
    ),
    (
        "parts: a file named by the project's own setting",
        {T: CLEAN, "tests/check_b.py": BROKEN, "pytest.ini": CUSTOM},
        (),
        ("--parts", "2"),
        {},
        1,
        "FAILED tests/check_b.py::test_it",
    ),
    (
        "parts: each test runs once",
        {f"tests/test_{x}.py": CLEAN for x in "abc"},
        (),
        ("--parts", "2"),
        {},
        0,
        "3 test(s) passed, 0 skipped, 0 of 2",
    ),
    ("more parts than files", {T: CLEAN}, (), ("--parts", "3"), {}, 0, "1 test(s) passed, 0 skipped, 0 of 3"),
    ("parts, and no test at all", {"tests/readme.txt": "x"}, (), ("--parts", "2"), {}, 1, "2 of 2 part(s) failed"),
    ("skipped tests are counted", {T: MIXED}, (), (), {}, 0, "1 test(s) passed, 1 skipped"),
    (
        "an editable install is read from the commit",
        {T: LIB, "lib/planted_project.py": "VALUE = 1\n"},
        (),
        KEEP,
        {"lib/planted_project.py": "VALUE = 2\n"},
        0,
        "PASS",
    ),
    (
        "... and so is a package",
        {
            T: LIB,
            "lib/planted_project/__init__.py": "from .a import VALUE\n",
            "lib/planted_project/a.py": "VALUE = 1\n",
        },
        (),
        KEEP,
        {"lib/planted_project/__init__.py": "VALUE = 2\n", "lib/planted_project/a.py": "VALUE = 2\n"},
        0,
        "PASS",
    ),
    (
        "... so a fix that is not committed does not count",
        {T: LIB, "lib/planted_project.py": "VALUE = 2\n"},
        (),
        KEEP,
        {"lib/planted_project.py": "VALUE = 1\n"},
        1,
        "FAILED tests/test_a.py",
    ),
    ("... nor a new module", {T: LIB}, (), KEEP, {"lib/planted_project.py": "VALUE = 1\n"}, 1, "No module named"),
    (
        "a CI step that is not reproduced",
        {T: CLEAN, ".github/workflows/ci.yml": WORKFLOW.replace("projects/one", ".") + "# projects/one\n"},
        (),
        (),
        {},
        0,
        "not reproduced: ci.yml runs before the tests: scripts/fetch_data.sh",
    ),
    (
        "what that step makes, with --made",
        {T: DATA},
        (),
        ("--made", "data.txt"),
        {"data.txt": "x"},
        0,
        "WARN  copied from the working folder",
    ),
    (
        "--made does not replace a committed file",
        {T: DATA, "data.txt": "y"},
        (),
        ("--made", "data.txt"),
        {"data.txt": "x"},
        2,
        "in the commit already",
    ),
    (
        "--made with a folder adds only what is missing",
        {
            T: DATA.replace("data.txt", "d/new.txt")
            + DATA.replace("data.txt", "d/old.txt").replace("test_data", "test_old"),
            "d/old.txt": "x",
        },
        (),
        ("--made", "d"),
        {"d/new.txt": "x", "d/old.txt": "y"},
        0,
        "2 test(s) passed",
    ),
    ("--made with nothing there", {T: DATA}, (), ("--made", "data.txt"), {}, 2, "not in the project folder"),
    (
        "a listed package that is not here",
        {T: CLEAN},
        ("planted_absent==1",),
        (),
        {},
        0,
        "WARN  planted-absent is listed and not installed here",
    ),
    (
        "only a pyproject.toml",
        {T: CLEAN, "requirements.txt": "", "pyproject.toml": "[project]\n"},
        (),
        ("--requirements", "requirements.txt", "gone.txt"),
        {},
        2,
        "not in commit",
    ),
    (
        "a requirements file that lists nothing",
        {T: CLEAN, "requirements.txt": "# later\n"},
        (),
        (),
        {},
        1,
        "lists no package",
    ),
    ("no such tests folder", {"checks/test_a.py": CLEAN}, (), (), {}, 2, "not in commit"),
    (
        "a requirements file without pytest",
        {T: CLEAN, "dev.txt": "planted_listed==1.0\n"},
        (),
        ("--requirements", "dev.txt"),
        {},
        1,
        "does not list pytest",
    ),
]


def parsing() -> list[tuple[str, bool]]:
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "requirements.txt"
        path.write_text(
            PINS + "# scipy==1\n-c limits.txt\n-e .\npandas\nscikit-learn>=1.5,<2\nnot a name\n"
            "torch @ https://x.invalid/t.whl\ntyper==0.*\n",
            encoding="utf-8",
        )
        got = ci_like.read_requirements(path)
        path.write_text(PINS, encoding="utf-8")
        few = ci_like.read_requirements(path)
        (Path(d) / "pyproject.toml").touch()
        path.unlink()
        lonely = ci_like.unusable(Path(d), ["requirements.txt"], "abc")
    steps = ci_like.setup_steps(WORKFLOW)
    return [
        (
            "listed packages",
            got.pins
            == {
                "numpy": "2.4.0",
                "pyyaml": "6.0.3",
                "uvicorn": "0.30",
                "pandas": "",
                "scikit-learn": "",
                "torch": "",
                "typer": "",
            },
        ),
        ("extras", got.extras["uvicorn"] == {"standard"}),
        ("lines that are not packages are said aloud", got.unread == ["-e .", "not a name"]),
        ("only packages without a line are hidden", ci_like.hidden(few.pins, OWNERS) == {"numba"}),
        (f"the steps before the tests, in their job only: {steps}", steps == ["scripts/fetch_data.sh", "make tables"]),
        (f"pyproject.toml alone: {lonely}", "only in pyproject.toml are not supported" in lonely),
    ]


@pytest.mark.parametrize(("what", "holds"), parsing())
def test_requirements_and_workflows_are_read(what: str, holds: bool) -> None:
    assert holds, what


@pytest.fixture(scope="module")
def lab() -> Iterator[Lab]:
    """Make the throwaway environment once."""
    with tempfile.TemporaryDirectory() as folder:
        yield Lab(Path(folder).resolve())


@pytest.mark.parametrize("case", RUNS, ids=[r[0] for r in RUNS])
def test_each_rule(lab: Lab, case: tuple) -> None:
    _, files, pins, args, untracked, want, text = case
    code, out = lab.run(files, pins, args, untracked, "projects/one")
    assert (code, text in out) == (want, True), out


def test_the_pins_of_this_project_hide_what_broke_ci() -> None:
    asked = ci_like.read_requirements(ROOT / "requirements.txt")
    owners = {"numba": ["numba"], "pypdfium2": ["pypdfium2"], "numpy": ["numpy"], "pluggy": ["pluggy"]}
    assert ci_like.hidden(ci_like.installed_by(asked.extras), owners) == {"numba", "pypdfium2"}
