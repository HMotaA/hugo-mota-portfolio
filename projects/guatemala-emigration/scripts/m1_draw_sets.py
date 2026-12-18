"""M1 T-107: draw the extraction sets, only while docs/prereg-extraction.md equals its last commit.

src/ may not call subprocess (tests/test_r_calls.py), so the git check lives here and passes the commit to
`src.eval_sets.draw_main`.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import eval_sets  # noqa: E402 - after the path insert

PREREG = "docs/prereg-extraction.md"


def prereg_commit(root: Path) -> str:
    """Return the short hash of the prereg's last commit; raise if the working copy differs from it."""
    git = ["git", "-C", str(root)]
    diff = subprocess.run([*git, "diff", "--quiet", "HEAD", "--", PREREG], check=False)  # noqa: S603
    if diff.returncode != 0:
        raise RuntimeError(f"{PREREG} differs from its last commit; commit it (as an amendment) before drawing")
    out = subprocess.run(  # noqa: S603
        [*git, "log", "-1", "--format=%h", "--", PREREG], check=True, capture_output=True, text=True
    )
    if not out.stdout.strip():
        raise RuntimeError(f"{PREREG} has no commit")
    return out.stdout.strip()


def main(argv: list[str]) -> int:
    """Check the prereg, then run the draw with its commit; extra arguments go to draw_main."""
    return eval_sets.draw_main([prereg_commit(ROOT), *argv])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
