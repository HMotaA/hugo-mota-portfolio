"""List every line that fits a model (by grep, not from memory) and fail if a file is not assigned in RULE.md.

Run from the project root: .venv/bin/python docs/checks/fit-audit/inventory.py
"""

import re
import sys
from pathlib import Path

HERE = Path("docs/checks/fit-audit")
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


def main() -> None:
    """Write inventory.txt and stop with an error when a fitting file is not named in RULE.md."""
    found = calls()
    rule = (HERE / "RULE.md").read_text(encoding="utf-8")
    text = "\n".join(f"{p}\n" + "\n".join("  " + h for h in hits) for p, hits in found.items())
    (HERE / "inventory.txt").write_text(text + "\n", encoding="utf-8")
    missing = [p for p in found if p.removeprefix("docs/checks/") not in rule]
    sys.stdout.write(f"{len(found)} files with fitting calls; not assigned in RULE.md: {missing}\n")
    if missing:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
