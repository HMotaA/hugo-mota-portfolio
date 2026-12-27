"""Run the test suite as GitHub's machine would: a clean copy of the commit, only the pinned packages, no R.

Usage: python scripts/ci_like.py [PARTS]. On 2026-12-26 two tests passed every local gate and failed on GitHub, because
this Mac has packages that requirements.txt does not list. This check clones HEAD to a temporary folder (so files that
git ignores are missing too), hides every package that is not pinned, takes Rscript off the PATH and runs pytest in
PARTS processes (4). Exit 1 on any failure. It cannot show what differs between macOS and Linux, nor a package whose
version here is not the pinned one.

The same file is the pytest plugin that hides the packages (`-p ci_like`).
"""

import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from importlib import metadata
from pathlib import Path

ALWAYS = {"pip", "setuptools", "wheel"}
PIN = re.compile(r"^([A-Za-z0-9_.-]+)==", re.MULTILINE)
FLAG = "CI_LIKE_REQUIREMENTS"


def normal(name: str) -> str:
    """Return a distribution name in its normal form (PEP 503)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def hidden(requirements: str, owners: dict[str, list[str]]) -> set[str]:
    """Return the importable names whose packages are not pinned; `owners` maps a name to its distributions."""
    pinned = {normal(n) for n in PIN.findall(requirements)} | ALWAYS
    if pinned == ALWAYS:
        raise ValueError("no pinned package found in the requirements file")
    return {name for name, packages in owners.items() if not pinned & {normal(p) for p in packages}}


class Hide:
    """An import hook that refuses the hidden names."""

    def __init__(self, names: set[str]) -> None:
        """Keep the names to refuse."""
        self.names = names

    def find_spec(self, name: str, path: object = None, target: object = None) -> None:
        """Raise for a hidden package; return None, "not mine", for any other."""
        if (top := name.split(".", 1)[0]) in self.names:
            raise ModuleNotFoundError(f"No module named {top!r} (hidden: not in requirements.txt)", name=top)


if FLAG in os.environ:  # loaded by pytest, as a plugin
    text = Path(os.environ[FLAG]).read_text(encoding="utf-8")
    owned = {k: list(v) for k, v in metadata.packages_distributions().items()}
    sys.meta_path.insert(0, Hide(hidden(text, owned)))  # type: ignore[arg-type]


def without_r(path: str) -> str:
    """Return the PATH without the folders that hold Rscript."""
    return os.pathsep.join(d for d in path.split(os.pathsep) if d and not (Path(d) / "Rscript").exists())


def run_part(project: Path, files: list[str], env: dict[str, str]) -> tuple[int, str]:
    """Run pytest on some files; return its exit code and output."""
    options = ["-p", "ci_like", "-q", "-p", "no:cacheprovider", "--continue-on-collection-errors"]
    command = [sys.executable, "-m", "pytest", *options, *files]
    done = subprocess.run(command, cwd=project, env=env, capture_output=True, text=True, check=False)  # noqa: S603
    return done.returncode, done.stdout + done.stderr


def main(argv: list[str]) -> int:
    """Clone, run every part and print one line for each."""
    parts = int(argv[0]) if argv else 4
    here = Path.cwd()
    top = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())  # noqa: S607
    with tempfile.TemporaryDirectory() as tmp:
        clone = Path(tmp) / "clone"
        command = ["git", "clone", "-q", "--shared", "--no-tags", str(top), str(clone)]
        subprocess.run(command, check=True)  # noqa: S603
        project = clone / here.relative_to(top)
        tests = sorted(str(p.relative_to(project)) for p in (project / "tests").glob("test_*.py"))
        if not tests:
            print("FAIL  no test file in the clone")
            return 1
        env = os.environ | {
            FLAG: str(project / "requirements.txt"),
            "PATH": without_r(os.environ["PATH"]),
            "PYTHONPATH": str(Path(__file__).resolve().parent),
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "OMP_NUM_THREADS": "2",
        }
        chunks = [c for c in (tests[i::parts] for i in range(parts)) if c]
        with ThreadPoolExecutor(len(chunks)) as pool:
            results = list(pool.map(lambda files: run_part(project, files, env), chunks))
    bad = 0
    for code, output in results:
        lines = output.strip().splitlines() or ["no output"]
        for line in [x for x in lines if x.startswith(("FAILED", "ERROR", "E   "))][:20]:
            print(f"FAIL  {line}")
        print(f"{'FAIL' if code else 'ok'}    {lines[-1]}")
        bad += code != 0
    print(f"{'FAIL' if bad else 'PASS'}  {len(tests)} test files as on CI, {bad} of {len(chunks)} parts failed")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
