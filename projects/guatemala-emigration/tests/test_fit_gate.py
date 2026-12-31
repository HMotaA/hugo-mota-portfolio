"""The fit gate stops the push for Part 4's real fault and for planted failures of every rule (scripts/fit_gate.py).

The cases are the studio's (ds-audit, test_fit_gate.py); the last test reads this project's own table.
"""

import contextlib
import csv
import io
import json
import re
import shlex
from pathlib import Path

import pytest

from scripts import fit_gate as gate

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = (  # noqa: SIM905
    "fit_id,doc,script,tool,criterion_published,criterion_best,variances,component,sd_published,sd_checked,"
    "second_method,verdict,note"
).split(",")
SOURCES = {
    "src/part4.R": "fit <- bam(f, family = binomial, method = 'fREML', discrete = TRUE)\n",
    "src/themes.R": "fit <- mgcv::gam(f, method = 'REML')\n",
    "src/types.py": "model = GaussianMixture(2).fit(x)\n",
    "src/notes.R": "# bam(f) lost a variance here\nv <- gam.vcomp(fit)\n",
}
BAM, SEARCH, LAPLACE = "mgcv bam fREML discrete", "direct search over fixed SDs", "Laplace REML in numpy"
CLEAN = [
    dict(zip(COLUMNS, r, strict=True))
    for r in (
        (
            "core",
            "r.md",
            "src/part4.R",
            BAM,
            "2301124.60",
            "2301124.58",
            "2",
            "department",
            "0.60",
            "0.60",
            SEARCH,
            "ok",
            "",
        ),
        (
            "core",
            "r.md",
            "src/part4.R",
            BAM,
            "2301124.60",
            "2301124.58",
            "2",
            "municipality",
            "0.80",
            "0.80",
            SEARCH,
            "ok",
            "",
        ),
        (
            "zero",
            "r.md",
            "src/themes.R",
            "mgcv gam",
            "1500.1",
            "1500.1",
            "2",
            "department",
            "0.004",
            "0.0001",
            LAPLACE,
            "ok",
            "both methods put it at 0",
        ),
        (
            "zero",
            "r.md",
            "src/themes.R",
            "mgcv gam",
            "1500.1",
            "1500.1",
            "2",
            "municipality",
            "0.75",
            "0.74",
            LAPLACE,
            "ok",
            "",
        ),
        (
            "old",
            "r.md",
            "src/part4.R",
            BAM,
            "2301150.05",
            "2301124.58",
            "1",
            "department",
            "0.02",
            "0.60",
            SEARCH,
            "corrected",
            "superseded",
        ),
        (
            "open",
            "r.md",
            "src/themes.R",
            "mgcv gam",
            "",
            "",
            "1",
            "department",
            "0.31",
            "",
            "",
            "not_checked",
            "its data are in a sealed file; needs the owner's word",
        ),
        (
            "types",
            "r.md",
            "src/types.py",
            "GaussianMixture",
            "-812.4",
            "-812.0",
            "0",
            "none",
            "",
            "",
            "1000 starts, 500 random",
            "ok",
            "",
        ),
    )
]
EXEMPT = {"date": "2026-12-26", "reason": "A second program that checks a published fit."}


def rows(changes: dict[int, dict[str, str]] | None = None, drop: tuple[int, ...] = ()) -> list[dict[str, str]]:
    """The clean table with some cells changed or rows dropped, by position."""
    return [r | (changes or {}).get(i, {}) for i, r in enumerate(CLEAN) if i not in drop]


def core(**cells: str) -> list[dict[str, str]]:
    """The clean table with cells of the department row of the core fit changed."""
    return rows({0: cells})


def run(
    root: Path, table: list[dict[str, str]] | str | None, args: tuple[str, ...], files: dict[str, str] | None
) -> tuple[int, str]:
    for name, text in (SOURCES | (files or {})).items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    (root / "audit").mkdir(exist_ok=True)
    if isinstance(table, str):
        (root / "audit/fits.csv").write_text(table, encoding="utf-8")
    elif table is not None:
        with (root / "audit/fits.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, COLUMNS)
            writer.writeheader()
            writer.writerows(table)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = gate.main(["--root", str(root), *args])
    return code, buf.getvalue()


BEFORE = rows(
    {
        0: {"criterion_published": "2301150.05", "sd_published": "0.0201", "sd_checked": "0.6"},
        1: {"criterion_published": "2301150.05", "sd_published": "0.95"},
    }
)
UNREAD = core(
    criterion_published="",
    criterion_best="",
    sd_published="",
    sd_checked="",
    second_method="",
    verdict="not_checked",
    note="Random-effect variances not read (cold audit: was pass)",
)
SECOND = {"checks/second.R": "g <- gam(f)\n"}


def exempt(script: str, entry: dict[str, str]) -> dict[str, str]:
    return SECOND | {"audit/fits_exempt.json": json.dumps({script: entry})}


def unread(
    name: str, reason: str = "Planned, not run before the deadline.", date: str = "2026-12-26"
) -> dict[str, str]:
    return {"audit/fits_unread.json": json.dumps({name: {"date": date, "reason": reason}})}


ALSO = ("--also", "checks")
NO_FITS = {name: "x <- 1\n" for name in SOURCES}
LEFT_OUT = rows({0: {"sd_published": "0.6"}}, drop=(1,))
CASES = [  # (name, table, arguments, extra files, expected exit, text that must appear)
    ("the clean table", rows(), (), {}, 0, "PASS  audit/fits.csv: 7 row(s), 1 not checked"),
    ("an open row is said aloud", rows(), (), {}, 0, "OPEN  open / department: not checked"),
    (
        "the real fault as published: SD",
        BEFORE,
        (),
        {},
        1,
        "core / department: SD 0.0201 is near 0 (under 0.095) and no second method agrees",
    ),
    (
        "the real fault as published: criterion",
        BEFORE,
        (),
        {},
        1,
        "core / department: the best criterion is 25.5 away from the published one",
    ),
    ("the real fault as its card told it", UNREAD, (), {}, 1, "core / department: no SD recorded for this variance"),
    ("a fit with no row", rows(drop=(2, 3, 5)), (), {}, 1, "src/themes.R fits a mixed model and has no row"),
    ("a mixture with no row", rows(drop=(6,)), (), {}, 1, "src/types.py fits a model whose answer depends"),
    (
        "rows that name no variance",
        rows({2: {"component": "none", "variances": "0"}}, drop=(3, 5)),
        (),
        {},
        1,
        "rows name no variance",
    ),
    ("a variance left out in silence", LEFT_OUT, (), {}, 1, "core: the model has 2 variance(s) and the table has 1"),
    (
        "a variance too many",
        rows({0: {"variances": "1"}, 1: {"variances": "1"}}),
        (),
        {},
        1,
        "core: the model has 1 variance(s) and the table has 2",
    ),
    ("no count of variances", rows({4: {"variances": ""}}), (), {}, 1, "old: `variances` must be one whole number"),
    ("two counts in one fit", core(variances="3"), (), {}, 1, "core: `variances` must be one whole number"),
    (
        "a variance left out, dated and explained",
        LEFT_OUT,
        (),
        unread("cor*"),
        0,
        "UNREAD  core: 1 of 2 variances not read: Planned",
    ),
    ("... is counted in the verdict", LEFT_OUT, (), unread("core"), 0, "1 fit(s) with unread variances"),
    ("... without a date", LEFT_OUT, (), unread("core", date=""), 1, "core needs a date and a reason"),
    ("... without a reason", LEFT_OUT, (), unread("core", reason="later"), 1, "core needs a date and a reason"),
    ("... for a fit that is all read", rows(), (), unread("core"), 1, "core matches no fit with an unread variance"),
    ("... does not excuse a blank SD", core(sd_published=""), (), unread("core"), 1, "no SD recorded"),
    ("a list that is not one", rows(), (), {"audit/fits_unread.json": "[]"}, 1, "is not an object"),
    (
        "near 0, not checked",
        core(sd_published="0.02", second_method="", verdict="not_checked", note="n" * 30),
        (),
        {},
        1,
        "SD 0.02 is near 0",
    ),
    (
        "near 0 beside a large SD",
        core(sd_published="0.07", criterion_best="", sd_checked="0.6"),
        (),
        {},
        1,
        "SD 0.07 is near 0 (under 0.08)",
    ),
    (
        "near 0, the same tool twice",
        core(sd_published="0.02", sd_checked="0.02", second_method=BAM.upper()),
        (),
        {},
        1,
        "SD 0.02 is near 0",
    ),
    (
        "near 0, the criterion copied but the second SD far",
        core(sd_published="0.02", sd_checked="0.6"),
        (),
        {},
        1,
        "SD 0.02 is near 0",
    ),
    *(
        (
            f"near 0, second method {w!r}",
            core(sd_published="0.02", sd_checked="0.02", second_method=w),
            (),
            {},
            1,
            "SD 0.02 is near 0",
        )
        for w in (
            "none",
            "None.",
            "n/a",
            "N/A yet",
            "no second method",
            "not run",
            "pending",
            "-",
            "?",
            "TBD",
            "x",
            "to do",
            "same as above",
            "unknown",
            "(none)",
            "ok",
            "mgcv  BAM, fREML (discrete)",
        )
    ),
    *(
        (f"a real second method {w!r}", core(second_method=w), (), {}, 0, "PASS")
        for w in (
            "laplace.py: same Laplace REML, Nelder-Mead",
            "nlme::lme",
            "Nonparametric bootstrap search",
            "own EM, 200 starts",
            "lme4",
        )
    ),
    (
        "corrected, second method none",
        core(verdict="corrected", second_method="none"),
        (),
        {},
        1,
        "corrected it is not named",
    ),
    ("corrected to 0", core(verdict="corrected", sd_checked="0"), (), {}, 1, "corrected to an SD near 0 (0)"),
    (
        "corrected to near 0 beside a large SD",
        core(verdict="corrected", sd_checked="0.07"),
        (),
        {},
        1,
        "corrected to an SD near 0 (0.07)",
    ),
    ("two SDs a quarter apart agree", core(criterion_best="", sd_checked="0.75"), (), {}, 0, "PASS"),
    (
        "two SDs further apart do not",
        core(criterion_best="", sd_checked="0.76"),
        (),
        {},
        1,
        "no second method with the",
    ),
    ("just under the near-0 limit", rows({5: {"sd_published": "0.049"}}), (), {}, 1, "SD 0.049 is near 0 (under 0.05)"),
    ("just over it", rows({5: {"sd_published": "0.051"}}), (), {}, 0, "PASS"),
    ("another --near-zero", rows(), ("--near-zero", "0.4"), {}, 1, "SD 0.31 is near 0 (under 0.4)"),
    ("a gap just under the limit", core(criterion_best="2301124.51"), (), {}, 0, "PASS"),
    ("a mixture within --gap-other", rows({6: {"criterion_best": "-811.5"}}), (), {}, 0, "PASS"),
    (
        "... and not with a stricter one",
        rows({6: {"criterion_best": "-811.5"}}),
        ("--gap-other", "0.5"),
        {},
        1,
        "best criterion is 0.9 away",
    ),
    (
        "nothing was checked",
        rows(
            {i: {"verdict": "not_checked", "note": "n" * 30} for i in (0, 1, 2, 3, 4, 6)}
            | {
                2: {"verdict": "not_checked", "note": "n" * 30, "sd_published": "0.3"},
                4: {"verdict": "not_checked", "note": "n" * 30, "sd_published": "0.3", "criterion_best": ""},
            }
        ),
        (),
        {},
        1,
        "no row was checked",
    ),
    ("a project with no such fit and no table", None, (), NO_FITS, 0, "PASS  nothing to check: no table and no call"),
    ("a project with no such fit and a wrong table", core(verdict="wrong"), (), NO_FITS, 1, "wrong and is not"),
    ("a row with no fit name", core(fit_id=""), (), {}, 1, "fit_id is empty"),
    ("a better answer", core(criterion_best="2301124.40"), (), {}, 1, "best criterion is 0.2 away"),
    ("a better answer inside a wider --gap", core(criterion_best="2301124.40"), ("--gap", "0.5"), {}, 0, "PASS"),
    ("a better mixture", rows({6: {"criterion_best": "-810"}}), (), {}, 1, "best criterion is 2.4 away"),
    ("called wrong", core(verdict="wrong"), (), {}, 1, "wrong and is not corrected"),
    ("corrected without its SD", core(verdict="corrected", sd_checked=""), (), {}, 1, "no corrected SD is recorded"),
    ("corrected by nobody", core(verdict="corrected", second_method=""), (), {}, 1, "corrected it is not named"),
    ("ok with no second method", core(second_method=""), (), {}, 1, "no second method with the same answer"),
    ("ok with another SD", core(criterion_best="", sd_checked="0.80"), (), {}, 1, "no second method with the same"),
    ("not checked, no reason", rows({5: {"note": "later"}}), (), {}, 1, "does not say why"),
    ("an unknown verdict", core(verdict="fine"), (), {}, 1, "unknown verdict 'fine'"),
    ("text for an SD", core(sd_published="about 0.6"), (), {}, 1, "sd_published is not a number"),
    ("nan for an SD", core(sd_published="nan"), (), {}, 1, "sd_published is not a number"),
    ("a negative SD", core(sd_published="-0.6"), (), {}, 1, "sd_published is negative"),
    ("a script that is gone", core(script="src/gone.R"), (), {}, 1, "script not found: src/gone.R"),
    ("a row twice", [*rows(), CLEAN[0]], (), {}, 1, "listed twice"),
    ("no rows", [], (), {}, 1, "cannot be read"),
    ("a fit and no table", None, (), {}, 1, "cannot be read"),
    ("a missing column", ",".join(COLUMNS).replace("sd_published", "sd") + "\n", (), {}, 1, "missing column(s)"),
    ("a wrong --src is not a pass", rows(), ("--src", "source"), {}, 2, "folder not found: source"),
    ("nothing to search is not a pass", rows(), ("--src", "audit"), {}, 2, "nothing was searched"),
    ("a folder outside --src is searched with --also", rows(), ALSO, SECOND, 1, "checks/second.R fits a mixed model"),
    ("... and left out with --skip", rows(), (*ALSO, "--skip", "checks"), SECOND, 0, "PASS"),
    ("a good exemption", rows(), ALSO, exempt("checks/second.R", EXEMPT), 0, "PASS"),
    ("a thin exemption", rows(), ALSO, exempt("checks/second.R", {"date": "", "reason": "x"}), 1, "needs a date"),
    ("an exemption under --src", rows(drop=(2, 3, 5)), ALSO, exempt("src/themes.R", EXEMPT), 1, "in a --src folder"),
    ("an exemption with a row", rows(), ALSO, exempt("src/themes.R", EXEMPT), 1, "has a row as well"),
    ("a stale exemption", rows(), ALSO, exempt("checks/gone.R", EXEMPT), 1, "fits none of these models or is gone"),
    ("the project's own fitter, unnamed", rows(), (), {"src/own.R": "x <- my_laplace(y)\n"}, 0, "PASS"),
    (
        "the project's own fitter, with --fitter",
        rows(),
        ("--fitter", r"my_laplace\("),
        {"src/own.R": "x <- my_laplace(y)\n"},
        1,
        "src/own.R fits a mixed model",
    ),
]
KINDS = [  # (file, text, what it fits)
    ("a.R", "fit <- gam(y ~ s(x) + te(x, z), data = d)", ""),
    ("a.R", "fit <- gam(y ~ s(x, bs = 'cr'), data = d)", ""),
    ("a.R", "f <- y ~ s(x)\nfit <- gam(f, data = d)", ""),
    ("a.R", "fit <- gam(y ~ s(x) + s(g, bs = 're'), data = d)", "mixed"),
    ("a.R", 'f <- paste(\'y ~ s(x)\', "+ s(g, bs = \\"re\\")")\nfit <- gam(as.formula(f))', "mixed"),
    ("a.R", "a <- gam(y ~ s(x))\nb <- gam(y ~ s(g, bs = 'mrf'))", "mixed"),
    ("a.R", "fit <- gam(y ~ s(x, bs = kind), data = d)", "mixed"),
    ("a.R", "x <- glmer(y ~ (1 | g), d)", "mixed"),
    ("a.R", "b <- lme4::lmer(y ~ (1 | g), d)", "mixed"),
    ("a.R", 'do.call("bam", list(f))', "mixed"),
    ("a.R", "vc <- gam.vcomp(fit)", ""),
    ("a.R", "source('check.R'); check_gam(fit)", ""),
    ("a.R", "# fit <- gam(f)", ""),
    ("a.R", "fit <- glm(y ~ x, binomial)", ""),
    ("a.R", "m <- poLCA(f, d, nclass = 3)", "starts"),
    ("a.Rmd", "```{r}\nfit <- gam(f)\n```", "mixed"),
    ("a.py", "m = smf.mixedlm('y ~ x', d, groups=g).fit()", "mixed"),
    ("a.py", "m = sm.MixedLM.from_formula('y ~ x', d)", "mixed"),
    ("a.py", "def fit(x, y):\n    return minimize(reml, x)", "mixed"),
    ("a.py", "def fit_reml(x, y):\n    return x", "mixed"),
    ("a.py", '"""Not REML."""\ndef fit(x, y):\n    """Least squares, unlike REML."""\n    return x', ""),
    ("a.py", '"""Uses mixedlm( elsewhere."""\nx = 1', ""),
    ("a.py", "def fit(x, y):\n    # REML\n    return x", ""),
    ("a.py", "def fit(x, y):\n    return LogisticRegression().fit(x, y)", ""),
    ("a.py", "g = GaussianProcessRegressor(k).fit(x, y)", "starts"),
    ("a.ipynb", '{"cells": [{"source": ["m = smf.mixedlm(f, d, groups=g)\\n"]}]}', "mixed"),
    ("a.ipynb", '{"source": [\n    "# m = smf.mixedlm(f, d)\\n"\n]}', ""),
]


@pytest.mark.parametrize(("table", "args", "files", "want", "text"), [c[1:] for c in CASES], ids=[c[0] for c in CASES])
def test_each_rule(  # noqa: PLR0913
    tmp_path: Path, table: object, args: tuple[str, ...], files: dict[str, str], want: int, text: str
) -> None:
    code, out = run(tmp_path, table, args, files)
    assert (code, text in out) == (want, True), out


@pytest.mark.parametrize(("name", "text", "want"), KINDS)
def test_fitters_are_found_by_their_calls(tmp_path: Path, name: str, text: str, want: str) -> None:
    path = tmp_path / name
    path.write_text(text + "\n", encoding="utf-8")
    assert gate.kind(path, []) == want


def test_the_gate_of_this_project_passes_and_says_what_nobody_read(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The call in .gates, on the real table; without the list of unread variances it fails."""
    monkeypatch.chdir(ROOT)
    line = next(x for x in Path(".gates").read_text(encoding="utf-8").splitlines() if "scripts/fit_gate.py" in x)
    args = shlex.split(line)[2:]
    assert gate.main(args) == 0
    assert "UNREAD  P4-locked: 2 of 2 variances not read" in capsys.readouterr().out
    args[args.index("--unread") + 1] = "docs/checks/none.json"
    assert gate.main(args) == 1
    assert "P4-locked: the model has 2 variance(s) and the table has 0" in capsys.readouterr().out


def test_the_exemptions_are_second_programs_or_simulated_data_only() -> None:
    """No fit to real data behind a published number is exempt; files that fit simulated data are named here."""
    listed = json.loads((ROOT / "docs/checks/unpublished_fits.json").read_text(encoding="utf-8"))
    folders = ("docs/checks/replication/", "docs/checks/replication-2/", "docs/checks/part4-variance/validate.R")
    here = "docs/checks/design-power/"
    simulated = {here + "power_models.py", here + "same_code.py", here + "replica/check2.py"}
    assert all(s in simulated or re.match("|".join(folders), s) for s in listed)
