"""Gate one audit card: every problem the studio checker finds must be a fail that is listed, dated and explained.

Usage: python scripts/card_gate.py CARD RESULTS_DOC [CARD_CHECK_SCRIPT]. Some checks cannot be repaired after the
fact (a log nobody kept) or wait for a person. Such a row stays "fail" on its card and is listed in
docs/checks/open_fails.json with its date, its reason and what may not be claimed. Exit 1 on any other problem, and on
a listed row that no longer fails.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

CHECKER = "../../../studio/skills/ds-audit/scripts/card_check.py"
LISTED = Path("docs/checks/open_fails.json")
OPEN = re.compile(r"^FAIL {2}line \d+: (\w+) is an open fail;")
TOTAL = re.compile(r"^(PASS|FAIL) {2}\S+: \d+ row\(s\), (\d+) problem\(s\)$")
FIELDS = {"date": 10, "reason": 40, "not_claimed": 20}


def thin_entries(listed: dict[str, dict[str, str]]) -> list[str]:
    """Return the fields of the listed fails that are missing or too short to explain them."""
    return [
        f"{row}: '{k}' is missing or too short"
        for row, entry in listed.items()
        for k, n in FIELDS.items()
        if len(entry.get(k, "")) < n
    ]


def read_fails(lines: list[str]) -> list[tuple[str, str]]:
    """Return each problem line of the checker with the row it names as an open fail, "" when it is another problem."""
    return [(x, m.group(1) if (m := OPEN.match(x)) else "") for x in lines if not x.startswith("PASS")]


def problems(output: str, listed: dict[str, dict[str, str]]) -> list[str]:
    """Return what blocks the card: unlisted problems, stale or thin entries, or an output that cannot be read."""
    lines = [x for x in output.splitlines() if x.startswith(("FAIL", "ERROR", "PASS"))]
    total = TOTAL.match(lines[-1]) if lines else None
    if total is None:
        return ["the checker's last line is not its count of problems"]
    found = read_fails(lines[:-1])
    bad = [x for x, row in found if row not in listed]
    if len(found) != int(total.group(2)):
        bad.append(f"the checker counts {total.group(2)} problem(s), {len(found)} were read")
    gone = sorted(set(listed) - {row for _, row in found})
    bad += [f"{row} is listed as an open fail but the card no longer has it" for row in gone]
    return bad + thin_entries(listed)


def main(argv: list[str]) -> int:
    """Run the checker on the card and print the verdict."""
    if len(argv) not in (2, 3):
        print("usage: python scripts/card_gate.py CARD RESULTS_DOC [CARD_CHECK_SCRIPT]", file=sys.stderr)
        return 2
    card, results, checker = [*argv, CHECKER][:3]
    listed = json.loads(LISTED.read_text(encoding="utf-8")).get(Path(card).name, {})
    command = [sys.executable, checker, card, "--results", results, "--root", "."]
    run = subprocess.run(command, capture_output=True, text=True, check=False)  # noqa: S603 - fixed arguments
    bad = problems(run.stdout + run.stderr, listed)
    for line in bad:
        print(f"FAIL  {line}")
    print(f"{'FAIL' if bad else 'PASS'}  {card}: open fails, all listed: {', '.join(sorted(listed)) or 'none'}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
