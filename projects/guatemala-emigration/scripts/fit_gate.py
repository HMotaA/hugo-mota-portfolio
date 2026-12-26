"""Gate the variances of every fitted model: a fit that said "converged" is not evidence that it found its best answer.

Usage: python scripts/fit_gate.py [ROOT]. Reads docs/checks/fit-audit/fits.csv, one row per variance component. On
2026-12-26 Part 4's department SD was found at 0.02 where the best answer was 0.60; the audit card said "variances not
read" and nothing stopped the push. This gate stops it. It fails on:

- a script that fits a mixed model and has no row, or no variance named in its rows. The only scripts let off are those
  that docs/checks/unpublished_fits.json lists with a date and a reason, never one in src/;
- a variance component with no SD, whatever its verdict: "not checked" does not excuse an SD that nobody read;
- an SD near 0 that no second method confirms. Near 0 is under 0.05 (on the log-odds scale, one SD then moves the odds
  by 5%) or under a tenth of the largest SD of the same fit (under 1% of its variance). Part 4's was 0.02;
- a best criterion that differs from the published one by more than 0.1 (fits without variances: 1), the limits of
  docs/checks/fit-audit/RULE.md, unless the row is "corrected". The sign is ignored: scores and likelihoods both occur;
- a row called "wrong"; an "ok" or "corrected" with no second method behind it; a "not_checked" without a reason;
- a row it cannot read: a missing column, text for a number, an unknown verdict, a script that is not there, a repeat.
"""

import csv
import json
import math
import re
import sys
from collections.abc import Iterable
from pathlib import Path

FITS = "docs/checks/fit-audit/fits.csv"
UNPUBLISHED = "docs/checks/unpublished_fits.json"
FOLDERS = ("src", "docs/checks")
AUDIT = "docs/checks/fit-audit/"  # the audit's own programs and planted faults are not fits of the project
MODEL = ["fit_id", "doc", "script", "tool", "criterion_published", "criterion_best"]
COLUMNS = [*MODEL, "component", "sd_published", "sd_checked", "second_method", "verdict", "note"]
NUMBERS = ("criterion_published", "criterion_best", "sd_published", "sd_checked")
VERDICTS = {"ok", "wrong", "corrected", "not_checked"}
NO_COMPONENT = {"", "none", "n/a", "na", "-"}
NEAR_ZERO = 0.05
NEAR_ZERO_SHARE = 0.1
SAME_SD = 1.25  # two SDs agree when neither is over 1.25 times the other
LIMIT = 0.1
LIMIT_NO_VARIANCE = 1.0
REASON = 20  # characters, as short as a reason can be

R_FITTERS = r"(?:bam|gam|gamm4?|g?lmer|glmer\.nb|glmmTMB|lme|glmmPQL|brm|inla)"
R_CALL = re.compile(rf"(?<![\w.$]){R_FITTERS}\s*\(|do\.call\(\s*[\"']?{R_FITTERS}\b|\blaml_fit\s*(?:\(|<-)")
PY_CALL = re.compile(r"\b(?:mixedlm|MixedLM|\w*BayesMixedGLM)(?:\.from_formula)?\s*\(")
PY_OWN = re.compile(r"^\s*def \w*(?:fit|pql|reml|laml)\w*\(", re.M | re.I)  # a fitter of our own ...
PY_REML = re.compile(r"\bREML\b|restricted likelihood", re.I)  # ... that estimates variances

Row = dict[str, str]


def is_fitter(path: Path) -> bool:
    """Tell whether a source file fits a mixed model: a library call, or a fitter written for this project."""
    lines = path.read_text(encoding="utf-8").splitlines()
    text = "\n".join(x for x in lines if not x.lstrip().startswith("#"))
    if path.suffix == ".py":
        return bool(PY_CALL.search(text) or (PY_OWN.search(text) and PY_REML.search(text)))
    return bool(R_CALL.search(text))


def fitters(root: Path) -> set[str]:
    """Return the scripts of the project that fit a mixed model."""
    files = [p for f in FOLDERS for p in sorted((root / f).rglob("*")) if p.suffix in {".py", ".R", ".r"}]
    names = {p.relative_to(root).as_posix() for p in files if is_fitter(p)}
    return {n for n in names if not n.startswith(AUDIT)}


def scripts(row: Row) -> list[str]:
    """Return the scripts a row names; several are separated by a semicolon, a comma or a plus sign."""
    return [x.strip() for x in re.split(r"[;,+]", row["script"]) if x.strip()]


def has_variance(row: Row) -> bool:
    """Tell whether the row is about a variance component (a mixture or a plain GLM has none)."""
    return row["component"].lower() not in NO_COMPONENT


def number(row: Row, column: str) -> float | None:
    """Return a cell as a finite number, or None when it is empty or is not one."""
    try:
        value = float(row[column])
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def gap(row: Row) -> float | None:
    """Return how far the best criterion is from the published one, or None when either is missing."""
    published, best = number(row, "criterion_published"), number(row, "criterion_best")
    return None if published is None or best is None else abs(published - best)


def limit(row: Row) -> float:
    """Return the largest gap in the criterion that still counts as the same answer."""
    return LIMIT if has_variance(row) else LIMIT_NO_VARIANCE


def confirmed(row: Row, floor: float) -> bool:
    """Tell whether a second method agrees: the same SD (or both near 0), or a criterion that is no better."""
    if not row["second_method"] or row["second_method"].lower() == row["tool"].lower():
        return False
    mine, other, far = number(row, "sd_published"), number(row, "sd_checked"), gap(row)
    if far is not None and far <= limit(row):
        return True
    if mine is None or other is None:
        return False
    return max(mine, other) < floor or max(mine, other) <= SAME_SD * min(mine, other)


def unreadable(row: Row) -> list[str]:
    """Return the cells of a row that cannot be read."""
    bad = [f"{c} is not a number: {row[c]!r}" for c in NUMBERS if row[c] and number(row, c) is None]
    bad += [f"{c} is negative" for c in NUMBERS[2:] if (number(row, c) or 0) < 0]
    if row["verdict"] not in VERDICTS:
        bad.append(f"unknown verdict {row['verdict']!r}")
    return bad + [f"{c} is empty" for c in ("fit_id", "script", "tool") if not row[c]]


def variance_problems(row: Row, largest: float) -> list[str]:
    """Return what is wrong with the SD of a variance component; `largest` is the largest SD of the same fit."""
    sd, floor = number(row, "sd_published"), max(NEAR_ZERO, NEAR_ZERO_SHARE * largest)
    if sd is None:
        return ["no SD recorded for this variance"]
    if row["verdict"] == "corrected":
        return [] if number(row, "sd_checked") is not None else ["corrected, but no corrected SD is recorded"]
    if sd < floor and not confirmed(row, floor):
        return [f"SD {sd:g} is near 0 (under {floor:.3g}) and no second method agrees"]
    return []


def verdict_problems(row: Row, largest: float) -> list[str]:
    """Return what the verdict leaves open: a wrong fit, a better answer, no evidence or no reason."""
    verdict, far = row["verdict"], gap(row) or 0.0
    floor = max(NEAR_ZERO, NEAR_ZERO_SHARE * largest)
    rules = {
        "the published fit is wrong and is not corrected": verdict == "wrong",
        f"the best criterion is {far:.3g} away from the published one (limit {limit(row):g})": verdict != "corrected"
        and far > limit(row),
        "called ok, but no second method with the same answer is recorded": verdict == "ok"
        and not confirmed(row, floor),
        "called corrected, but the method that corrected it is not named": verdict == "corrected"
        and not row["second_method"],
        "not checked, and the note does not say why": verdict == "not_checked" and len(row["note"]) < REASON,
    }
    return [text for text, broken in rules.items() if broken]


def row_problems(rows: list[Row], root: Path) -> list[str]:
    """Return the problems of each row, named by its fit and component."""
    largest: dict[str, float] = {}
    for row in rows:
        largest[row["fit_id"]] = max(largest.get(row["fit_id"], 0.0), number(row, "sd_published") or 0.0)
    out, seen = [], set()
    for row in rows:
        name, top = f"{row['fit_id']} / {row['component'] or 'no variance'}", largest[row["fit_id"]]
        bad = unreadable(row) + verdict_problems(row, top)
        bad += variance_problems(row, top) if has_variance(row) else []
        bad += [f"script not found: {s}" for s in scripts(row) if not (root / s).is_file()]
        bad += ["this fit and component are listed twice"] if name in seen else []
        seen.add(name)
        out += [f"{name}: {b}" for b in bad]
    return out


def unpublished_problems(listed: dict[str, Row], found: set[str], named: set[str]) -> list[str]:
    """Return the exemptions that do not hold: in src/, undated, unexplained, stale, or with a row after all."""
    bad = []
    for script, entry in listed.items():
        dated = re.fullmatch(r"\d{4}-\d\d-\d\d", entry.get("date", "")) is not None
        rules = {
            "is in src/, where every fit is published": script.startswith("src/"),
            "needs a date and a reason": not dated or len(entry.get("reason", "")) < REASON,
            "fits no mixed model or is gone": script not in found,
            "has a row as well": script in named,
        }
        bad += [f"{UNPUBLISHED}: {script} {text}" for text, broken in rules.items() if broken]
    return bad


def coverage_problems(rows: list[Row], found: set[str], listed: Iterable[str]) -> list[str]:
    """Return the fitting scripts with no row, and those whose rows name no variance."""
    named = {s for r in rows for s in scripts(r)}
    variance = {s for r in rows if has_variance(r) for s in scripts(r)}
    bad = [f"{s} fits a mixed model and has no row" for s in sorted(found - named - set(listed))]
    return bad + [f"{s} fits a mixed model, but its rows name no variance" for s in sorted((found & named) - variance)]


def read_rows(path: Path) -> list[Row]:
    """Return the rows of the table, or stop when a column is missing or a row is the wrong length."""
    with path.open(encoding="utf-8", newline="") as f:
        header, *raw = [*csv.reader(f)] or [[]]
    if missing := [c for c in COLUMNS if c not in header]:
        raise ValueError(f"missing column(s): {', '.join(missing)}")
    if not raw or {len(r) for r in raw} != {len(header)}:
        raise ValueError("no rows, or a row with the wrong number of cells")
    return [{k: v.strip() for k, v in zip(header, r, strict=True)} for r in raw]


def problems(root: Path) -> list[str]:
    """Return everything that blocks the push."""
    try:
        rows = read_rows(root / FITS)
    except (OSError, ValueError) as error:
        return [f"{FITS} cannot be read: {error}"]
    path = root / UNPUBLISHED
    listed = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    found, named = fitters(root), {s for r in rows for s in scripts(r)}
    bad = coverage_problems(rows, found, listed) + unpublished_problems(listed, found, named)
    return bad + row_problems(rows, root)


def main(argv: list[str]) -> int:
    """Print each problem, the fits left unchecked, and the verdict."""
    root = Path(argv[0] if argv else ".")
    bad = problems(root)
    for line in bad:
        print(f"FAIL  {line}")
    if not bad:
        rows = read_rows(root / FITS)
        for row in (r for r in rows if r["verdict"] == "not_checked"):
            print(f"OPEN  {row['fit_id']} / {row['component'] or 'no variance'}: not checked: {row['note']}")
    print(f"{'FAIL' if bad else 'PASS'}  {FITS}: {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
