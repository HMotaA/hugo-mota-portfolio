"""One plain line, not a traceback, when a script of docs/checks lacks a file or an argument.

A script imports this module after its docstring. It changes only how an error that ends the script is shown, only for
a script of this folder that was started by hand, and the exit status stays 1. Set FULL_TRACEBACK=1 to see it all.
"""

import errno
import linecache
import os
import re
import sys
import traceback
from pathlib import Path
from types import TracebackType

HERE = Path(__file__).resolve().parent
# Kept now: from Python 3.14.11 at the latest, a script's __file__ is gone by the time its last error is shown.
STARTED = str(getattr(sys.modules.get("__main__"), "__file__", None) or "")
TEXT = getattr(sys.modules.get("__main__"), "__doc__", None) or ""
WHERE = (
    "Some checks read files that the repository does not hold: the 2018 census files, what is made from them, and what "
    "an earlier step wrote outside the repository. docs/REPRODUCE.md and the README beside the script say more."
)
DUCKDB = re.compile(r'No files found that match the pattern "([^"]+)"')


def need(*paths: str | Path) -> None:
    """Stop before any table is written when a file from an earlier step is missing."""
    for path in paths:
        if not Path(path).is_file():
            raise FileNotFoundError(errno.ENOENT, "missing", str(path))


def files(folder: str | Path, pattern: str) -> list[Path]:
    """Return the files of a folder that match the pattern, in order; stop when there is none."""
    got = sorted(Path(folder).glob(pattern))
    if not got:
        raise FileNotFoundError(errno.ENOENT, "no file matches", str(Path(folder) / pattern))
    return got


def usage(script: Path, text: str) -> str:
    """Return the lines of the script's docstring that show how to run it."""
    lines = [line.strip().strip('"') for line in text.splitlines() if script.name in line]
    lines = [re.sub(r"^.*?(?=(?:\.venv/bin/)?python3? )", "", line, count=1) for line in lines]
    lines = [re.sub(r"^.*Usage(?:, [^:]*)?: ", "", line, count=1) for line in lines]
    return " / ".join(lines) or f"see the README beside {script.name}"


def plain(script: Path, text: str, error: BaseException, trace: TracebackType | None) -> str | None:
    """Return the line to print for a missing file or argument, or None for any other error."""
    name = None
    if isinstance(error, FileNotFoundError) and trace is not None:
        if Path(traceback.extract_tb(trace)[-1].filename).name == "subprocess.py":  # a program, not a file
            return f"program not found: {error.filename}. docs/REPRODUCE.md says what the checks need."
    if isinstance(error, FileNotFoundError):
        name = error.filename or str(error).removesuffix(" not found.")  # NumPy's has no file name
    match = DUCKDB.search(str(error))
    if name or match:
        return f"file not found: {name or match[1]}. {WHERE}"
    if trace is None or not isinstance(error, IndexError | KeyError | ValueError):
        return None
    last = traceback.extract_tb(trace)[-1]
    lines = linecache.getlines(last.filename)[(last.lineno or 1) - 1 : last.end_lineno]
    if Path(last.filename).resolve() == script and re.search(r"\bargv\b|\[step\]", "".join(lines)):
        return f"missing or unknown argument. Usage: {usage(script, text)}"
    return None


def show(kind: type[BaseException], error: BaseException, trace: TracebackType | None) -> None:
    """Print the plain line; any other error is shown as Python shows it."""
    line = None
    if not os.environ.get("FULL_TRACEBACK"):
        line = plain(Path(STARTED).resolve(), TEXT, error, trace)
    if line:
        sys.stderr.write(line + "\n")
    else:
        sys.__excepthook__(kind, error, trace)


def started_here() -> bool:
    """Say whether the running program is a script of this folder (a test that loads one is not)."""
    return bool(STARTED) and HERE in Path(STARTED).resolve().parents


sys.path[:] = [p for p in sys.path if not p or Path(p).resolve() != HERE]
if started_here():
    sys.excepthook = show
