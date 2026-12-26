"""The fit gate stops the push for Part 4's real fault and for one planted failure per rule (scripts/fit_gate.py)."""

import csv
import importlib.util
import json
from collections.abc import Callable
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("fit_gate", ROOT / "scripts/fit_gate.py")
assert spec is not None
assert spec.loader is not None
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

SOURCES = {
    "src/part4.R": "fit <- bam(f, family = binomial, method = 'fREML', discrete = TRUE)\n",
    "src/themes.R": "fit <- mgcv::gam(f, method = 'REML')\n",
    "src/types.py": "model = GaussianMixture(2).fit(x)\n",
    "src/notes.R": "# bam(f) lost a variance here\nv <- gam.vcomp(fit)\n",
}

Rows = list[dict[str, str]]


def project(folder: Path, change: Callable[[Rows], object] = lambda rows: None) -> Path:
    """Make a small project whose table is the clean fixture after `change`."""
    with (ROOT / "tests/fixtures/fits_clean.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    change(rows)
    for name, text in SOURCES.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    table = folder / gate.FITS
    table.parent.mkdir(parents=True)
    with table.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, gate.COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return folder


def change(fit: str, component: str, **cells: str) -> Callable[[Rows], object]:
    """Return a change that sets some cells of one row."""

    def apply(rows: Rows) -> None:
        next(r for r in rows if (r["fit_id"], r["component"]) == (fit, component)).update(cells)

    return apply


def without_themes(rows: Rows) -> None:
    """Remove every row of src/themes.R."""
    rows[:] = [r for r in rows if r["script"] != "src/themes.R"]


def part4(**cells: str) -> Callable[[Rows], object]:
    """Return a change to the department row of the Part 4 model."""
    return change("part4_core", "department", **cells)


def test_the_clean_table_passes_and_says_what_is_open(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """It holds a true zero that two methods find, a corrected fit, an unchecked one with its reason, and a mixture."""
    assert gate.main([str(project(tmp_path))]) == 0
    said = capsys.readouterr().out
    assert "OPEN  open_fit / department: not checked" in said
    assert "PASS" in said


def test_part4_as_it_was_published_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The real rows (docs/checks/fit-audit, part4-variance) before the correction, when the fit was thought sound."""

    def before(rows: Rows) -> None:
        part4(criterion_published="2301150.05", sd_published="0.0201", sd_checked="0.6")(rows)
        change("part4_core", "municipality", criterion_published="2301150.05", sd_published="0.95")(rows)

    assert gate.main([str(project(tmp_path, before))]) == 1
    said = capsys.readouterr().out
    assert "part4_core / department: SD 0.0201 is near 0 (under 0.095) and no second method agrees" in said
    assert "part4_core / department: the best criterion is 25.5 away from the published one" in said
    assert "part4_core / municipality: the best criterion is 25.5 away from the published one" in said


def test_part4_as_its_card_told_it_fails(tmp_path: Path) -> None:
    """Before anyone looked, the card said "variances not read". Saying so must not open the gate."""
    blank = dict.fromkeys(["criterion_published", "criterion_best", "sd_published", "sd_checked", "second_method"], "")
    unread = part4(**blank, verdict="not_checked", note="Random-effect variances not read (cold audit: was pass)")
    assert gate.problems(project(tmp_path, unread)) == ["part4_core / department: no SD recorded for this variance"]


@pytest.mark.parametrize(
    ("planted", "says"),
    [
        (without_themes, "src/themes.R fits a mixed model and has no row"),
        (lambda rows: [r.update(component="none") for r in rows if "themes" in r["script"]], "rows name no variance"),
        (part4(sd_published=""), "no SD recorded"),
        (part4(sd_published="0.02", second_method="", verdict="not_checked", note="n" * 30), "SD 0.02 is near 0"),
        (part4(sd_published="0.07", criterion_best="", sd_checked="0.6"), "SD 0.07 is near 0 (under 0.08)"),
        (part4(sd_published="0.02", second_method="MGCV bam fREML discrete"), "SD 0.02 is near 0"),
        (part4(criterion_best="2301124.40"), "best criterion is 0.2 away"),
        (change("types", "", criterion_best="-810"), "best criterion is 2.4 away"),
        (part4(verdict="wrong"), "wrong and is not corrected"),
        (part4(verdict="corrected", sd_checked=""), "no corrected SD is recorded"),
        (part4(verdict="corrected", second_method=""), "the method that corrected it is not named"),
        (part4(second_method=""), "no second method with the same answer"),
        (part4(criterion_best="", sd_checked="0.80"), "no second method with the same answer"),
        (change("open_fit", "department", note="later"), "does not say why"),
        (part4(verdict="fine"), "unknown verdict 'fine'"),
        (part4(sd_published="about 0.6"), "sd_published is not a number"),
        (part4(sd_published="nan"), "sd_published is not a number"),
        (part4(sd_published="-0.6"), "sd_published is negative"),
        (part4(script="src/gone.R"), "script not found: src/gone.R"),
        (lambda rows: rows.append(dict(rows[0])), "listed twice"),
        (lambda rows: rows.clear(), "cannot be read"),
    ],
)
def test_each_rule_catches_its_planted_failure(tmp_path: Path, planted: Callable[[Rows], object], says: str) -> None:
    assert any(says in p for p in gate.problems(project(tmp_path, planted)))


def test_no_table_or_a_missing_column_fails(tmp_path: Path) -> None:
    """Without its evidence the gate is closed, not open."""
    root = project(tmp_path)
    table = root / gate.FITS
    table.write_text(table.read_text(encoding="utf-8").replace("sd_published", "sd"), encoding="utf-8")
    assert "missing column(s): sd_published" in gate.problems(root)[0]
    table.unlink()
    assert "cannot be read" in gate.problems(root)[0]


@pytest.mark.parametrize(
    ("name", "text", "fits"),
    [
        ("a.R", "x <- glmer(y ~ (1 | g), d)", True),
        ("a.R", "b <- lme4::lmer(y ~ (1 | g), d)", True),
        ("a.R", 'do.call("bam", list(f))', True),
        ("a.R", "laml_fit <- function(x) optim(1, f)", True),
        ("a.R", "vc <- gam.vcomp(fit)", False),
        ("a.R", "source('check.R'); check_gam(fit)", False),
        ("a.R", "# fit <- gam(f)", False),
        ("a.R", "fit <- glm(y ~ x, binomial)", False),
        ("a.py", "m = smf.mixedlm('y ~ x', d, groups=g).fit()", True),
        ("a.py", "m = sm.MixedLM.from_formula('y ~ x', d)", True),
        ("a.py", '"""Laplace REML."""\ndef fit(x, y):\n    return x', True),
        ("a.py", "def fit(x, y):\n    return GaussianMixture(2).fit(x)", False),
    ],
)
def test_fitters_are_found_by_their_calls(tmp_path: Path, name: str, text: str, fits: bool) -> None:
    path = tmp_path / name
    path.write_text(text + "\n", encoding="utf-8")
    assert gate.is_fitter(path) is fits


def test_an_exemption_is_dated_explained_and_never_in_src(tmp_path: Path) -> None:
    """A script outside src/ may be listed as unpublished; a thin, stale or misplaced entry fails."""
    root = project(tmp_path)
    second = root / "docs/checks/second/program.R"
    second.parent.mkdir()
    second.write_text("g <- gam(f)\n", encoding="utf-8")
    assert gate.problems(root) == ["docs/checks/second/program.R fits a mixed model and has no row"]
    entry = {"date": "2026-12-26", "reason": "A second program that checks a published fit."}
    listed = root / gate.UNPUBLISHED
    listed.write_text(json.dumps({"docs/checks/second/program.R": entry}), encoding="utf-8")
    assert gate.problems(root) == []
    bad = {"docs/checks/second/program.R": {"date": "", "reason": "x"}, "src/themes.R": entry, "src/notes.R": entry}
    listed.write_text(json.dumps(bad), encoding="utf-8")
    text = "\n".join(gate.problems(root))
    for says in ("program.R needs a date", "themes.R is in src/", "themes.R has a row", "notes.R fits no mixed model"):
        assert says in text


def test_the_project_lists_only_second_programs_as_unpublished() -> None:
    """The real exemptions hold against the real sources, and none is a fit behind a published number."""
    listed = json.loads((ROOT / gate.UNPUBLISHED).read_text(encoding="utf-8"))
    assert gate.unpublished_problems(listed, gate.fitters(ROOT), set()) == []
    folders = ("docs/checks/replication/", "docs/checks/replication-2/", "docs/checks/part4-variance/validate.R")
    assert all(s.startswith(folders) for s in listed)
