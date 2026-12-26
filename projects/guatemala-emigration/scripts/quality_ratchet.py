"""Quality ratchet for the code-audit baseline (adopted 2026-12-16, Hugo: option A; judge-written).

The code-audit standard was adopted after 48 modules existed. Their findings are counted in
config/quality_baseline.json, per file and rule: ruff check (src, tests, scripts), ruff format, and mypy (src).
This check fails when a count rises or a new file has a finding, and also when a count falls without the baseline
being lowered (run with --update in the same commit), so the baseline only ever tightens.

Usage: python scripts/quality_ratchet.py [--update] [--tools ruff,format,mypy] [--root .]
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

BASELINE = "config/quality_baseline.json"
TOOLS = ("ruff", "format", "mypy")
FOLDERS = ["src", "tests", "scripts"]


def _run(args: list[str], root: Path) -> str:
    """Run a tool with this Python and return its stdout (findings make the tools exit 1, so exit codes are read)."""
    out = subprocess.run([sys.executable, "-m", *args], cwd=root, capture_output=True, text=True, check=False)  # noqa: S603
    unexplained = out.returncode == 1 and not out.stdout.strip()  # findings are on stdout: 1 without any is a crash
    if out.returncode not in (0, 1) or unexplained:
        raise RuntimeError(f"{args[0]} failed with exit {out.returncode}: {out.stderr.strip()[:300]}")
    return out.stdout


def collect(tool: str, root: Path) -> dict[str, dict[str, int]] | list[str]:
    """Return the current findings: per file and rule counts (ruff, mypy) or the sorted unformatted files (format)."""
    counts: dict[str, dict[str, int]] = {}
    if tool == "format":
        text = _run(["ruff", "format", "--check", *FOLDERS], root)
        return sorted(m.group(1) for m in re.finditer(r"^Would reformat: (.+)$", text, re.M))
    if tool == "ruff":
        found = [
            (Path(f["filename"]).resolve().relative_to(root.resolve()).as_posix(), f["code"] or "syntax")
            for f in json.loads(_run(["ruff", "check", *FOLDERS, "--output-format", "json"], root) or "[]")
        ]
    else:
        text = _run(["mypy", "src", "--no-error-summary"], root)
        found = [(m.group(1), m.group(2)) for m in re.finditer(r"^(\S+?\.py):\d+: error: .*\[([\w-]+)\]$", text, re.M)]
    for path, rule in found:
        counts.setdefault(path, {})
        counts[path][rule] = counts[path].get(rule, 0) + 1
    return {p: dict(sorted(r.items())) for p, r in sorted(counts.items())}


def compare(
    tool: str, base: dict[str, dict[str, int]] | list[str], now: dict[str, dict[str, int]] | list[str]
) -> list[str]:
    """Return one line per finding above the baseline (FAIL) or below it (STALE: lower the baseline)."""
    if isinstance(base, list) or isinstance(now, list):
        old, new = set(base), set(now)
        return [f"FAIL  {tool}: {p} needs formatting (not in the baseline)" for p in sorted(new - old)] + [
            f"STALE {tool}: {p} is formatted now; lower the baseline (--update)" for p in sorted(old - new)
        ]
    lines = []
    for path in sorted(set(base) | set(now)):
        for rule in sorted(set(base.get(path, {})) | set(now.get(path, {}))):
            b, n = base.get(path, {}).get(rule, 0), now.get(path, {}).get(rule, 0)
            if n > b:
                lines.append(f"FAIL  {tool}: {path} {rule}: {n} (baseline {b})")
            elif n < b:
                lines.append(f"STALE {tool}: {path} {rule}: {n} (baseline {b}); lower the baseline (--update)")
    return lines


def count(found: dict[str, dict[str, int]] | list[str]) -> int:
    """Return the number of findings: unformatted files, or the sum of the per file and rule counts."""
    if isinstance(found, list):
        return len(found)
    return sum(n for rules in found.values() for n in rules.values())


def differences(
    base: dict[str, dict[str, dict[str, int]] | list[str]], now: dict[str, dict[str, dict[str, int]] | list[str]]
) -> list[str]:
    """Return every line `compare` finds for the tools that ran."""
    return [x for tool in now for x in compare(tool, base.get(tool, {} if tool != "format" else []), now[tool])]


def main(argv: list[str]) -> int:
    """CLI: compare the chosen tools with the baseline, or rewrite it with --update; exit 1 on any difference."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--tools", default=",".join(TOOLS))
    ap.add_argument("--root", default=".")
    args = ap.parse_args(argv)
    root, tools = Path(args.root), args.tools.split(",")
    if unknown := sorted(set(tools) - set(TOOLS)):
        ap.error(f"unknown tool(s): {unknown}")
    path = root / BASELINE
    base = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    now = {tool: collect(tool, root) for tool in tools}
    if args.update:
        base.update(now)
        path.write_text(json.dumps(base, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"UPDATED {BASELINE}: {', '.join(tools)}")
        return 0
    lines = differences(base, now)
    for line in lines:
        print(line)
    total = {t: count(now[t]) for t in tools}
    print(f"{'FAIL' if lines else 'PASS'}  ratchet {total}, {len(lines)} difference(s) from the baseline")
    return 1 if lines else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
