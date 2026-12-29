"""Did every fit really reach its best answer? The fit gate of ds-audit, C2 and C3.

Here the table is docs/checks/fit-audit/fits.csv; `.gates` holds the call. The code is the studio's, word for word.

Reads the project's table of fits, audit/fits.csv (copy templates/fits.csv): one row per variance component, or one row
for a fit without variances.

Why: mgcv's bam(fREML, discrete = TRUE) left a department's standard deviation (SD) at 0.02 where the best answer was
0.60, printed no warning and reported convergence (Guatemala Part 4, 2026-12-26). The audit card said "variances not
read", and nothing stopped the push. A "converged" flag is the program's opinion of itself, not evidence.

Fails
  - a script that fits a mixed model, a mixture, latent classes or a Gaussian process and has no row. Only an exemption
    with a date and a reason lets a script off, never one under --src;
  - a fit with fewer or more variance rows than the number of variances its model has (column `variances`: count the
    random terms in the formula), so none is left out in silence. Only an entry in --unread, with a date and a reason,
    lets a fit keep unread variances; each is then printed as UNREAD at every run;
  - a variance with no SD, whatever its verdict: "not checked" does not excuse an SD that nobody read;
  - an SD near 0 that no second method confirms. Near 0: under --near-zero (0.05: on the log-odds scale one SD moves
    the odds by 5%), or under a tenth of the largest SD of the same fit. "none", "pending" and the like are no method;
  - a best criterion more than --gap (0.1) away from the published one (--gap-other, 1, for a row without a variance),
    unless the row is "corrected". The sign is ignored, because scores and likelihoods both occur;
  - a row called "wrong"; an "ok" or "corrected" with no second method; a "not_checked" without a reason; a "corrected"
    whose new SD is near 0 (publish the new SD and confirm it like any other);
  - a table in which nothing was checked: every row "not_checked";
  - a row it cannot read: a missing column, text for a number, an unknown verdict, a script that is not there, a repeat.
Passes with one line when there is no table and no call it knows in the folders searched: nothing to check.

Cannot see: whether the numbers typed in the table are true, the count of variances included (the cold audit, G, opens
some against the code and the logs); how many starts a search had; a fitter called by a name it does not know, such as
your own function (add it with --fitter; a Python function that names REML in its code is found). Not asked for a row:
Bayesian samplers (brms, Stan, PyMC), which C2's R-hat, ESS and divergences judge; a gam() whose formula has smooth
terms and no random effect.

Usage:  python3 fit_gate.py [audit/fits.csv] [--root .] [--src src ...] [--also docs/checks ...] [--skip FOLDER ...]
                            [--exempt audit/fits_exempt.json] [--unread audit/fits_unread.json] [--fitter REGEX ...]
                            [--near-zero 0.05] [--gap 0.1] [--gap-other 1]
--src: folders whose fits are all published. --also: other folders to search; only their scripts can be exempt, in
{"<script>": {"date": "YYYY-MM-DD", "reason": "..."}}. --unread has the same form, with a fit_id or a pattern (map-*) as
the name. --skip: folders whose fits are not the project's (planted faults).
Exit 0 PASS, 1 FAIL, 2 usage error (a folder that does not exist, no source file found, a bad pattern).
"""

from __future__ import annotations

import argparse
import ast
import csv
import json
import math
import re
import sys
from fnmatch import fnmatchcase
from pathlib import Path

MODEL = ["fit_id", "doc", "script", "tool", "criterion_published", "criterion_best"]
COLUMNS = [*MODEL, "variances", "component", "sd_published", "sd_checked", "second_method", "verdict", "note"]
NUMBERS = ("criterion_published", "criterion_best", "sd_published", "sd_checked")
VERDICTS = {"ok", "wrong", "corrected", "not_checked"}
NO_COMPONENT = {"", "none", "n/a", "na", "-"}
NEAR_ZERO_SHARE = 0.1
SAME_SD = 1.25  # two SDs agree when neither is over 1.25 times the other
REASON = 20  # characters, as short as a reason can be
NO_METHOD = re.compile(
    r"(?:none|no|not|never|without|nothing|n/?a|nil|null|nan|yes|ok|done|checked"
    r"|pending|to ?do|tbd|unknown|missing|later)"
    r"(?:\b.*)?|same(?: (?:as|method|tool|program|one|again)\b.*)?|\W*",
    re.I | re.S,
)
WORD = re.compile(r"[A-Za-z]{2}")

SOURCES = {".py", ".r", ".rmd", ".qmd", ".ipynb"}
R_GAM = r"(?:bam|gam|gamm4?)"
R_MIXED = r"(?:g?lmer|nlmer|glmer\.nb|glmmTMB|lme|glmmPQL|inla)"
R_STARTS = r"(?:poLCA|Mclust|flexmix|stepFlexmix|mixtools::\w+)"
SMOOTH = re.compile(r"(?<![\w.$])(?:s|te|ti|t2)\s*\(")
RANDOM = re.compile(
    r"\bbs\s*=(?!\s*\\?[\"'](?:tp|ts|cr|cs|cc|ps|cp|ad|ds|bs|sos|so)\\?[\"'])|\bparaPen\b|\brandom\s*=|\|"
)
PY_MIXED = re.compile(r"\b(?:mixedlm|MixedLM|\w*BayesMixedGLM)(?:\.from_formula)?\s*\(")
PY_STARTS = re.compile(r"\b(?:(?:Bayesian)?GaussianMixture|GaussianProcess(?:Regressor|Classifier)|StepMix)\s*\(")
PY_OWN = re.compile(r"^\s*def \w*(?:fit|pql|reml|laml)\w*\(", re.M | re.I)  # a fitter of our own ...
PY_REML = re.compile(r"(?<![a-z])(?:reml|laml)(?![a-z])", re.I)  # ... that names the restricted likelihood in its code

Row = dict[str, str]


def r_call(names: str) -> re.Pattern[str]:
    """Return the pattern of a call to one of some R functions."""
    return re.compile(rf"(?<![\w.$]){names}\s*\(|do\.call\(\s*[\"']?{names}\b")


R_GAM_CALL, R_MIXED_CALL, R_STARTS_CALL = r_call(R_GAM), r_call(R_MIXED), r_call(R_STARTS)


def arguments(text: str, start: int) -> str:
    """Return the text of a call from its opening bracket to the one that closes it."""
    depth = 0
    for i in range(text.find("(", start), len(text)):
        depth += {"(": 1, ")": -1}.get(text[i], 0)
        if depth == 0:
            return text[start : i + 1]
    return text[start:]


def random_gam(text: str) -> bool:
    """Tell whether a gam() has, or may have, a random effect.

    Not when its formula shows smooth terms and none is random, in the call or in the file that builds the formula.
    """
    for call in R_GAM_CALL.finditer(text):
        inside = arguments(text, call.start())
        where = inside if "~" in inside else text
        if RANDOM.search(where) or not SMOOTH.search(where):
            return True
    return False


def python_code(text: str) -> str:
    """Return Python source without its docstrings: naming a method there is not using it."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return text
    lines = text.splitlines()
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            for i in range(node.lineno - 1, node.end_lineno or node.lineno):
                lines[i] = ""
    return "\n".join(lines)


def python_kind(text: str) -> str:
    """Return what Python code fits, as kind() does."""
    if PY_MIXED.search(text) or (PY_OWN.search(text) and PY_REML.search(text)):
        return "mixed"
    return "starts" if PY_STARTS.search(text) else ""


def r_kind(text: str) -> str:
    """Return what R code fits, as kind() does."""
    if R_MIXED_CALL.search(text) or random_gam(text):
        return "mixed"
    return "starts" if R_STARTS_CALL.search(text) else ""


def kind(path: Path, own: list[re.Pattern[str]]) -> str:
    """Return what a source file fits: "mixed", "starts" or "".

    Mixed: it has variances to read. Starts: its answer depends on where the search began. Comment lines do not count.
    """
    suffix, text = path.suffix.lower(), path.read_text(encoding="utf-8", errors="replace")
    text = python_code(text) if suffix == ".py" else text
    text = "\n".join(x for x in text.splitlines() if not x.lstrip(' \t"').startswith("#"))
    found = {r_kind(text)} if suffix != ".py" else set()
    found |= {python_kind(text)} if suffix in {".py", ".ipynb", ".qmd", ".rmd"} else set()
    found |= {"mixed" for p in own if p.search(text)}
    return "mixed" if "mixed" in found else max(found)


def sources(root: Path, folders: list[str], skip: list[str]) -> list[str]:
    """Return the source files under the folders, as paths from the root."""
    found = {
        p.relative_to(root).as_posix()
        for f in folders
        for p in (root / f).rglob("*")
        if p.is_file() and p.suffix.lower() in SOURCES
    }
    return sorted(n for n in found if not any(within(n, s) for s in skip))


def within(name: str, folder: str) -> bool:
    """Tell whether a file is inside a folder."""
    folder = Path(folder).as_posix()
    return folder == "." or name.startswith(folder + "/")


def scripts(row: Row) -> list[str]:
    """Return the scripts a row names; several are separated by a semicolon, a comma or a plus sign."""
    return [x.strip() for x in re.split(r"[;,+]", row["script"]) if x.strip()]


def has_variance(row: Row) -> bool:
    """Tell whether the row is about a variance component."""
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


def same_sd(row: Row, floor: float) -> bool | None:
    """Tell whether the two SDs agree (or are both near 0); None when one is missing."""
    mine, other = number(row, "sd_published"), number(row, "sd_checked")
    if mine is None or other is None:
        return None
    return max(mine, other) < floor or max(mine, other) <= SAME_SD * min(mine, other)


def plain(text: str) -> str:
    """Return a method's name without case, spaces or punctuation."""
    return re.sub(r"[\W_]+", "", text).lower()


def second_method(row: Row) -> bool:
    """Tell whether the row names a second method: not a word for "none", and not the tool of the fit again."""
    name = row["second_method"].strip(" .-(")
    return bool(WORD.search(name)) and not NO_METHOD.fullmatch(name) and plain(name) != plain(row["tool"])


def near_zero(rows: list[Row], column: str, limit: float) -> float:
    """Return the SD under which a variance of this fit counts as near 0."""
    return max(limit, NEAR_ZERO_SHARE * max(number(r, column) or 0.0 for r in rows))


def confirmed(row: Row, floor: float, limit: float) -> bool:
    """Tell whether a second method agrees: a criterion that is no better, or the same SD.

    A checked SD that differs from an SD near 0 is a disagreement, whatever the criterion says.
    """
    if not second_method(row):
        return False
    far, same = gap(row), same_sd(row, floor)
    if same is False and (number(row, "sd_published") or 0.0) < floor:
        return False
    return (far is not None and far <= limit) or bool(same)


def unreadable(row: Row) -> list[str]:
    """Return the cells of a row that cannot be read."""
    bad = [f"{c} is not a number: {row[c]!r}" for c in NUMBERS if row[c] and number(row, c) is None]
    bad += [f"{c} is negative" for c in NUMBERS[2:] if (number(row, c) or 0) < 0]
    if row["verdict"] not in VERDICTS:
        bad.append(f"unknown verdict {row['verdict']!r}")
    return bad + [f"{c} is empty" for c in ("fit_id", "script", "tool") if not row[c]]


def variance_problems(row: Row, floor: float, limit: float, new_floor: float) -> list[str]:
    """Return what is wrong with the SD of a variance component."""
    sd, new = number(row, "sd_published"), number(row, "sd_checked")
    if sd is None:
        return ["no SD recorded for this variance"]
    if row["verdict"] == "corrected":
        if new is None:
            return ["corrected, but no corrected SD is recorded"]
        return [f"corrected to an SD near 0 ({new:g}): publish it, and confirm it like any other"] * (new < new_floor)
    if sd < floor and not confirmed(row, floor, limit):
        return [f"SD {sd:g} is near 0 (under {floor:.3g}) and no second method agrees"]
    return []


def verdict_problems(row: Row, floor: float, limit: float) -> list[str]:
    """Return what the verdict leaves open: a wrong fit, a better answer, no evidence or no reason."""
    verdict, far = row["verdict"], gap(row) or 0.0
    rules = {
        "the published fit is wrong and is not corrected": verdict == "wrong",
        f"the best criterion is {far:.3g} away from the published one (limit {limit:g})": verdict != "corrected"
        and far > limit,
        "called ok, but no second method with the same answer is recorded": verdict == "ok"
        and not confirmed(row, floor, limit),
        "called corrected, but the method that corrected it is not named": verdict == "corrected"
        and not second_method(row),
        "not checked, and the note does not say why": verdict == "not_checked" and len(row["note"]) < REASON,
    }
    return [text for text, broken in rules.items() if broken]


def by_fit(rows: list[Row]) -> dict[str, list[Row]]:
    """Return the rows of each fit."""
    fits: dict[str, list[Row]] = {}
    for row in rows:
        fits.setdefault(row["fit_id"], []).append(row)
    return fits


def row_problems(rows: list[Row], root: Path, a: argparse.Namespace) -> list[str]:
    """Return the problems of each row, named by its fit and component."""
    out, seen, fits = [], set(), by_fit(rows)
    for row in rows:
        name, fit = f"{row['fit_id']} / {row['component'] or 'no variance'}", fits[row["fit_id"]]
        floor, new_floor = (near_zero(fit, c, a.near_zero) for c in ("sd_published", "sd_checked"))
        limit = a.gap if has_variance(row) else a.gap_other
        bad = unreadable(row) + verdict_problems(row, floor, limit)
        bad += variance_problems(row, floor, limit, new_floor) if has_variance(row) else []
        bad += [f"script not found: {s}" for s in scripts(row) if not (root / s).is_file()]
        bad += ["this fit and component are listed twice"] if name in seen else []
        seen.add(name)
        out += [f"{name}: {b}" for b in bad]
    return out


def count_problems(rows: list[Row], unread: dict[str, Row]) -> tuple[list[str], list[str]]:
    """Return the fits whose variances are not all in the table: what fails, and what --unread lets stay open."""
    bad, still_open, used = [], [], set()
    for name, fit in by_fit(rows).items():
        stated, read = {r["variances"] for r in fit}, sum(map(has_variance, fit))
        if len(stated) > 1 or not all(x.isdecimal() for x in stated):
            bad.append(f"{name}: `variances` must be one whole number, the variances of the model: {sorted(stated)}")
            continue
        total = int(stated.pop())
        rule = next((k for k in unread if fnmatchcase(name, k)), None)
        if rule and read < total:
            used.add(rule)
            still_open.append(f"{name}: {total - read} of {total} variances not read: {unread[rule].get('reason', '')}")
        elif read != total:
            bad.append(f"{name}: the model has {total} variance(s) and the table has {read}")
    bad += [f"--unread: {k} matches no fit with an unread variance" for k in unread if k not in used]
    return bad, still_open


def undated(listed: dict[str, Row]) -> list[str]:
    """Return the entries of an exemption file without a date or a reason."""
    return [
        name
        for name, entry in listed.items()
        if re.fullmatch(r"\d{4}-\d\d-\d\d", str(entry.get("date", ""))) is None
        or len(str(entry.get("reason", ""))) < REASON
    ]


def exempt_problems(listed: dict[str, Row], found: dict[str, str], named: set[str], src: list[str]) -> list[str]:
    """Return the exemptions that do not hold: a published folder, no date or reason, stale, or with a row after all."""
    bad = [f"exempt: {script} needs a date and a reason" for script in undated(listed)]
    for script in listed:
        rules = {
            "is in a --src folder, where every fit is published": any(within(script, f) for f in src),
            "fits none of these models or is gone": script not in found,
            "has a row as well": script in named,
        }
        bad += [f"exempt: {script} {text}" for text, broken in rules.items() if broken]
    return bad


def coverage_problems(rows: list[Row], found: dict[str, str], listed: set[str]) -> list[str]:
    """Return the fitting scripts with no row, and the mixed models whose rows say that they have no variance."""
    named = {s for r in rows for s in scripts(r)}
    variance = {s for r in rows if r["variances"] != "0" for s in scripts(r)}
    what = {"mixed": "a mixed model", "starts": "a model whose answer depends on its starting point"}
    bad = [f"{s} fits {what[k]} and has no row" for s, k in found.items() if s not in named | listed]
    return bad + [
        f"{s} fits a mixed model, but its rows name no variance"
        for s, k in found.items()
        if k == "mixed" and s in named - variance
    ]


def read_rows(path: Path) -> list[Row]:
    """Return the rows of the table; ValueError when a column is missing or a row has the wrong length."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        header, *raw = [r for r in csv.reader(f) if r] or [[]]
    if missing := [c for c in COLUMNS if c not in header]:
        raise ValueError(f"missing column(s): {', '.join(missing)}")
    if not raw or {len(r) for r in raw} != {len(header)}:
        raise ValueError("no rows, or a row with the wrong number of cells")
    return [{k: v.strip() for k, v in zip(header, r, strict=True)} for r in raw]


def read_list(path: Path) -> dict[str, Row]:
    """Return an exemption file, empty when there is none; ValueError when it is not {name: {date, reason}}."""
    listed = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    if not isinstance(listed, dict) or not all(isinstance(v, dict) for v in listed.values()):
        raise ValueError(f"{path.name} is not an object of names, each with a date and a reason")
    return listed


def check(a: argparse.Namespace, found: dict[str, str]) -> tuple[list[str], list[str], list[Row]]:
    """Return what fails, what stays open, and the rows."""
    try:
        rows = read_rows(a.root / a.table)
        listed, unread = read_list(a.root / a.exempt), read_list(a.root / a.unread)
    except (OSError, ValueError) as error:
        return [f"cannot be read: {error}"], [], []
    named = {s for r in rows for s in scripts(r)}
    bad, still_open = count_problems(rows, unread)
    bad += [f"--unread: {k} needs a date and a reason" for k in undated(unread)]
    bad += coverage_problems(rows, found, set(listed)) + exempt_problems(listed, found, named, a.src)
    if all(r["verdict"] == "not_checked" for r in rows):
        bad.append("no row was checked: a table of open fits is no evidence")
    left = [r for r in rows if r["verdict"] == "not_checked"]
    opened = [f"OPEN  {r['fit_id']} / {r['component'] or 'no variance'}: not checked: {r['note']}" for r in left]
    return bad + row_problems(rows, a.root, a), opened + [f"UNREAD  {x}" for x in still_open], rows


def options(argv: list[str]) -> argparse.Namespace:
    """Return the arguments."""
    ap = argparse.ArgumentParser(description="Did every fit reach its best answer? Reads the table of fits.")
    ap.add_argument("table", nargs="?", default="audit/fits.csv")
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--src", nargs="+", action="extend")
    ap.add_argument("--also", nargs="+", action="extend", default=[])
    ap.add_argument("--skip", nargs="+", action="extend", default=[])
    ap.add_argument("--exempt", default="audit/fits_exempt.json")
    ap.add_argument("--unread", default="audit/fits_unread.json")
    ap.add_argument("--fitter", action="append", default=[], metavar="REGEX")
    ap.add_argument("--near-zero", type=float, default=0.05)
    ap.add_argument("--gap", type=float, default=0.1)
    ap.add_argument("--gap-other", type=float, default=1.0)
    a = ap.parse_args(argv)
    a.src = a.src or ["src"]
    return a


def main(argv: list[str]) -> int:
    """Print each problem, what stays open, and the verdict."""
    a = options(argv)
    if missing := [f for f in [*a.src, *a.also] if not (a.root / f).is_dir()]:
        print(f"ERROR  folder not found: {', '.join(missing)}")
        return 2
    try:
        own = [re.compile(p) for p in a.fitter]
    except re.error as error:
        print(f"ERROR  --fitter is not a pattern: {error}")
        return 2
    files = sources(a.root, [*a.src, *a.also], a.skip)
    if not files:
        print("ERROR  no source file in the folders given: nothing was searched for fits")
        return 2
    found = {n: k for n in files if (k := kind(a.root / n, own))}
    if not found and not (a.root / a.table).exists():
        print(
            f"PASS  nothing to check: no table and no call to a mixed-model, mixture, latent-class or Gaussian-process "
            f"fitter it knows in {len(files)} source file(s) under {', '.join([*a.src, *a.also])}"
        )
        return 0
    bad, still_open, rows = check(a, found)
    for line in [f"FAIL  {x}" for x in bad] or still_open:
        print(line)
    open_rows = sum(r["verdict"] == "not_checked" for r in rows)
    unread = sum(x.startswith("UNREAD") for x in still_open)
    print(
        f"{'FAIL' if bad else 'PASS'}  {a.table}: {len(rows)} row(s), {open_rows} not checked, {unread} fit(s) with "
        f"unread variances, {len(files)} source file(s) searched, {len(bad)} problem(s)"
    )
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
