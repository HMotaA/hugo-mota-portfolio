"""List every line that fits a model (by grep, not from memory) and fail if a file is not named in RULE.md.

Run from the project root: .venv/bin/python docs/checks/fit-audit/inventory.py [--write]
Files named only in the rule's note "Files that came later" are listed apart: its plan does not cover them.
Only --write replaces inventory.txt, the list of the audit's own day.
"""

import re
import sys
from pathlib import Path

HERE = Path("docs/checks/fit-audit")
NOTE = "## Files that came later"
CALL = re.compile(
    r"\b(gam|bam|glm|glm\.fit|optim|nlm|lmer|glmer)\(|\.fit\(|\bfit\(|minimize\(|mixedlm\(|GaussianMixture\(|"
    r"GaussianProcessRegressor\(|MLPClassifier\(|Boosting\w*\(|lca\.fit|fit_gmm\(|fit_full\(|model_[cde]\(|run_rscript\("
)


def calls() -> dict[str, list[str]]:
    """Return the fitting lines of each source file, tests and this folder left out."""
    out: dict[str, list[str]] = {}
    for root in ("src", "docs/checks", "scripts"):
        for path in sorted(Path(root).rglob("*")):
            if path.suffix not in {".py", ".R"} or HERE in path.parents:
                continue
            lines = path.read_text(encoding="utf-8").splitlines()
            hits = [
                f"{i}: {t.strip()[:110]}"
                for i, t in enumerate(lines, 1)
                if CALL.search(t) and not t.lstrip().startswith("#")
            ]
            if hits:
                out[str(path)] = hits
    return out


def main(argv: list[str]) -> None:
    """Say which fitting files the rule names, which came later and which nobody named; the last stop with an error."""
    found = calls()
    rule, _, note = (HERE / "RULE.md").read_text(encoding="utf-8").partition(NOTE)
    if argv == ["--write"]:
        text = "\n".join(f"{p}\n" + "\n".join("  " + h for h in hits) for p, hits in found.items())
        (HERE / "inventory.txt").write_text(text + "\n", encoding="utf-8")
    left = [p for p in found if p.removeprefix("docs/checks/") not in rule]
    later = [p for p in left if f"`{p.removeprefix('docs/checks/')}`" in note]
    missing = [p for p in left if p not in later]
    sys.stdout.write(f"{len(found)} files with fitting calls; {len(found) - len(left)} assigned in RULE.md\n")
    sys.stdout.write(f"{len(later)} came later (dated note in RULE.md), outside its plan: {', '.join(later)}\n")
    sys.stdout.write(f"not named in RULE.md: {', '.join(missing) or 'none'}\n")
    if missing:
        raise SystemExit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
