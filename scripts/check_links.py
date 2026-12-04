"""Every relative link in the portfolio's Markdown files points at a file or folder that exists.

Usage: python3 scripts/check_links.py [files...]   (default: README.md and each projects/*/README.md). Exit 1 on a broken link.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")


def broken(md: Path) -> list[str]:
    """Relative links in one Markdown file whose target is missing."""
    out = []
    for target in LINK.findall(md.read_text(encoding="utf-8")):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        if not (md.parent / target).exists():
            out.append(f"{md.relative_to(ROOT)}: {target}")
    return out


def main(argv: list[str]) -> int:
    files = [Path(a).resolve() for a in argv] or [ROOT / "README.md", *sorted(ROOT.glob("projects/*/README.md"))]
    bad = [b for f in files for b in broken(f)]
    for b in bad:
        print(f"broken  {b}")
    print(f"{'FAIL' if bad else 'PASS'}  {len(files)} file(s), {len(bad)} broken link(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
