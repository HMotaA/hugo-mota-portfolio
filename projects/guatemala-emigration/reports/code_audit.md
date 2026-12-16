# Code audit

Project: guatemala-emigration
Commit: 48bbfc760956253743b0aabf527212544f5e3a60
Date: 2026-12-16

Written by code-audit's `run_audit.py`. Read the manual checklist against the code, tick each item, write the
findings, then run `run_audit.py --verify`: it sets the result to PASS only when every check below passes or is
accepted with a reason, every item is ticked, and the commit is still the one audited.

Result: FAIL - 10 of 13 checks fail: pyproject settings, ruff format, ruff check, mypy, tests and coverage, bandit, pip-audit, complexity, maintainability, workflows

## Automated checks

| # | Check | Command | Result | Detail |
|---|---|---|---|---|
| 1 | pyproject settings | `(settings read from pyproject.toml)` | FAIL | ruff does not select SIM, RUF, PL, N, S, T20, NPY, BLE, ANN, ERA, PT, C90; mypy is not strict = true; coverage fail_under is below 85; coverage does not measure branches (branch = true) |
| 2 | ruff format | `ruff format --check .` | FAIL | exit 1: 104 files would be reformatted, 12 files already formatted |
| 3 | ruff check | `ruff check .` | FAIL | exit 1: [*] 10 fixable with the `--fix` option (2 hidden fixes can be enabled with the `--unsafe-fixes` option). |
| 4 | mypy | `mypy src` | FAIL | mypy is not installed: add it to requirements.txt with an exact version |
| 5 | tests and coverage | `python -m pytest tests -q --cov=src --cov-branch --cov-report=term-missing --cov-fail-under=85` | FAIL | exit 4: rootdir: /Users/hm/Documents/Claude Code/pm-portfolio/gtm-m0/projects/guatemala-emigration |
| 6 | bandit | `bandit -r src -q -ll` | FAIL | exit 1: Files skipped (0): |
| 7 | pip-audit | `pip-audit -r requirements.txt` | FAIL | no requirements.txt to audit |
| 8 | complexity | `radon cc src -s -n C` | FAIL | radon is not installed: add it to requirements.txt with an exact version |
| 9 | maintainability | `radon mi src -s` | FAIL | radon is not installed: add it to requirements.txt with an exact version |
| 10 | md fences | `python3 md_fence_check.py .claude/skills/agent-eval/SKILL.md .claude/skills/blind-read/SKILL.md .claude/skills/extrac...` | PASS | PASS  0 problem(s) in 110 file(s) |
| 11 | repo hazards | `python3 repo_hazards.py` | PASS | PASS  0 hazard(s) |
| 12 | sql hazards | `python3 sql_hazards.py src/__init__.py src/compare.py src/dagchecks.py src/dataset.py src/emigrant_tables.py src/gap_...` | PASS | PASS  0 hazard(s) in 48 file(s) |
| 13 | workflows | `python3 workflow_check.py` | FAIL | exit 1: FAIL  .github/workflows/customer-behavior-lab.yml:23: `actions/checkout@v5` is not pinned to a full commit SHA |

Rows-SHA256: 4013c88a7bb943271ee9d8e9fecf0fcb7abf44742ce5aeaf861ade044ff86e3f (written by run_audit.py; `--verify` fails a row edited by hand)

## Accepted findings

A failing check is accepted only with `run_audit.py --accept "bandit=why it is accepted"` (the check name, then the reason), which writes it here.

None: no failing check was accepted.

## Manual checklist (the Part 1 rules no tool checks)

- [ ] Structure: one module, one job; no module-level state that changes; side effects only at the edges
- [ ] Every function radon grades C has a reason, written under Manual findings
- [ ] Names say what a thing is, with units; comments explain why, not what
- [ ] Errors: inputs validated at boundaries; each message names the bad field and value; contract violations fail loudly
- [ ] Configuration: tunable numbers in config or parameter files; paths from one place; no absolute user paths
- [ ] Reports are JSON with plain types (`json.dumps(..., allow_nan=False)` works)
- [ ] Results record what made them: parameter hash, seeds, data hash
- [ ] Tests assert values on inputs shaped like real data; every public function is called by a test; slow tests marked
- [ ] Each bug found has a test that failed before its fix
- [ ] ML: encoders, scalers and imputers fitted inside pipelines on training folds; no path reads locked data except the guarded final evaluation
- [ ] SQL from a user or a model is locked at the engine and tested with templates/test_sql_sandbox.py (or the project builds no such SQL)
- [ ] Public repo: secret scanning, push protection and code scanning (CodeQL default setup) on in the repository settings; LICENSE present; no personal data
- [ ] README says what, how to run, what is real and what is synthetic; CHANGELOG updated
- [ ] TypeScript: no `as` casts that hide undefined, seeded randomness, colours only from tokens.ts (or the project has no site)

## Manual findings

One line per finding: `- file:line - rule - why it matters - fix`. Write `- none` when there are none.

## Output

The end of each command's output, for the record.

### pyproject settings

```text
ruff does not select SIM, RUF, PL, N, S, T20, NPY, BLE, ANN, ERA, PT, C90; mypy is not strict = true; coverage fail_under is below 85; coverage does not measure branches (branch = true)
```

### ruff format

```text
Would reformat: tests/test_knn_graph.py
Would reformat: tests/test_lca.py
Would reformat: tests/test_lookalikes.py
Would reformat: tests/test_lookalikes_run.py
Would reformat: tests/test_makefile.py
Would reformat: tests/test_mde.py
Would reformat: tests/test_opencode_rules.py
Would reformat: tests/test_part2.py
Would reformat: tests/test_part4_bakeoff.py
Would reformat: tests/test_part4_coef.py
Would reformat: tests/test_part4_data.py
Would reformat: tests/test_part4_final.py
Would reformat: tests/test_part4_folds.py
Would reformat: tests/test_part4_glm.py
Would reformat: tests/test_part4_locked.py
Would reformat: tests/test_part4_ml.py
Would reformat: tests/test_part4_outputs.py
Would reformat: tests/test_part4_robust.py
Would reformat: tests/test_part4_score.py
Would reformat: tests/test_part4_tables.py
Would reformat: tests/test_person_years.py
Would reformat: tests/test_predict_base.py
Would reformat: tests/test_predict_glmm.py
Would reformat: tests/test_predict_ml.py
Would reformat: tests/test_predict_ml_posthoc.py
Would reformat: tests/test_rebuild.py
Would reformat: tests/test_remittances.py
Would reformat: tests/test_residual_checks.py
Would reformat: tests/test_rlog.py
Would reformat: tests/test_seed_check.py
Would reformat: tests/test_spatial.py
Would reformat: tests/test_spatial_refits.py
Would reformat: tests/test_spatial_stability.py
Would reformat: tests/test_step9.py
Would reformat: tests/test_summaries.py
Would reformat: tests/test_suppress.py
Would reformat: tests/test_target2018.py
Would reformat: tests/test_themes.py
Would reformat: tests/test_types_muni.py
104 files would be reformatted, 12 files already formatted
```

### ruff check

```text
7 |   RAW = Path.home() / "Documents/Datos Guatemala/db_csv_"
  |
help: Organize imports

I001 [*] Import block is un-sorted or un-formatted
  --> docs/checks/part4_hand_check.py:11:1
   |
 9 | proj = Path(sys.argv[1])
10 | sys.path.insert(0, str(proj))
11 | from src.dataset import DEPT_CODES  # noqa: E402
   | ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
12 | test = sorted(DEPT_CODES[n] for n in json.loads((proj / "config/test_departments.json").read_text())["test_departments"])
13 | CELLS = [("hombres 15-19 rural", 1, 15, 19, 2), ("mujeres 20-29 urbana", 2, 20, 29, 1), ("hombres 30-44 rural", 1, 30, 44, 2)]
   |
help: Organize imports

E501 Line too long (121 > 120)
  --> docs/checks/part4_hand_check.py:12:121
   |
10 | sys.path.insert(0, str(proj))
11 | from src.dataset import DEPT_CODES  # noqa: E402
12 | test = sorted(DEPT_CODES[n] for n in json.loads((proj / "config/test_departments.json").read_text())["test_departments"])
   |                                                                                                                         ^
13 | CELLS = [("hombres 15-19 rural", 1, 15, 19, 2), ("mujeres 20-29 urbana", 2, 20, 29, 1), ("hombres 30-44 rural", 1, 30, 44, 2)]
14 | con = duckdb.connect()
   |

E501 Line too long (126 > 120)
  --> docs/checks/part4_hand_check.py:13:121
   |
11 | from src.dataset import DEPT_CODES  # noqa: E402
12 | test = sorted(DEPT_CODES[n] for n in json.loads((proj / "config/test_departments.json").read_text())["test_departments"])
13 | CELLS = [("hombres 15-19 rural", 1, 15, 19, 2), ("mujeres 20-29 urbana", 2, 20, 29, 1), ("hombres 30-44 rural", 1, 30, 44, 2)]
   |                                                                                                                         ^^^^^^
14 | con = duckdb.connect()
15 | con.execute(f"""CREATE TABLE hog AS SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
   |

Found 31 errors.
[*] 10 fixable with the `--fix` option (2 hidden fixes can be enabled with the `--unsafe-fixes` option).
```

### mypy

```text
could not start /Users/hm/Documents/Claude Code/pm-portfolio/gtm-m0/projects/guatemala-emigration/.venv/bin/mypy: [Errno 2] No such file or directory: '/Users/hm/Documents/Claude Code/pm-portfolio/gtm-m0/projects/guatemala-emigration/.venv/bin/mypy'
```

### tests and coverage

```text
ERROR: usage: python -m pytest [options] [file_or_dir] [file_or_dir] [...]
python -m pytest: error: unrecognized arguments: --cov=src --cov-branch --cov-report=term-missing --cov-fail-under=85
  inifile: /Users/hm/Documents/Claude Code/pm-portfolio/gtm-m0/projects/guatemala-emigration/pyproject.toml
  rootdir: /Users/hm/Documents/Claude Code/pm-portfolio/gtm-m0/projects/guatemala-emigration

```

### bandit

```text
>> Issue: [B608:hardcoded_sql_expressions] Possible SQL injection vector through string-based query construction.
   Severity: Medium   Confidence: Medium
   CWE: CWE-89 (https://cwe.mitre.org/data/definitions/89.html)
   More Info: https://bandit.readthedocs.io/en/1.9.4/plugins/b608_hardcoded_sql_expressions.html
   Location: src/rebuild.py:81:20
80	    """Household counts by every COLUMNS key: version '2008' (rebuilt) and '2018' (members as recorded, no rebuild)."""
81	    con.execute(f"""CREATE OR REPLACE TABLE now AS SELECT {KEY}, count(*) size, count(*) FILTER (WHERE age < 10) kids,
82	        count(*) FILTER (WHERE age >= 60) old FROM p GROUP BY ALL""")
83	    keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"

--------------------------------------------------
>> Issue: [B608:hardcoded_sql_expressions] Possible SQL injection vector through string-based query construction.
   Severity: Medium   Confidence: Low
   CWE: CWE-89 (https://cwe.mitre.org/data/definitions/89.html)
   More Info: https://bandit.readthedocs.io/en/1.9.4/plugins/b608_hardcoded_sql_expressions.html
   Location: src/rebuild.py:84:12
83	    keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"
84	    q = f"""SELECT '{{v}}' version, {keys}, count(*) hogares FROM (SELECT ht.*, {BANDS} FROM ht
85	        LEFT JOIN (SELECT {KEY}, size, kids, old FROM {{src}}) s USING (mun, viv, hog)) GROUP BY ALL"""
86	    old = q.replace("{v}", "2008").replace("{src}", f"hy WHERE t = {FIRST}")

--------------------------------------------------

Code scanned:
	Total lines of code: 3318
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 2
		Medium: 10
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 1
		Medium: 9
		High: 2
Files skipped (0):
```

### pip-audit

```text
ERROR:pip_audit._cli:invalid requirements input: requirements.txt
```

### complexity

```text
could not start /Users/hm/Documents/Claude Code/pm-portfolio/gtm-m0/projects/guatemala-emigration/.venv/bin/radon: [Errno 2] No such file or directory: '/Users/hm/Documents/Claude Code/pm-portfolio/gtm-m0/projects/guatemala-emigration/.venv/bin/radon'
```

### maintainability

```text
could not start /Users/hm/Documents/Claude Code/pm-portfolio/gtm-m0/projects/guatemala-emigration/.venv/bin/radon: [Errno 2] No such file or directory: '/Users/hm/Documents/Claude Code/pm-portfolio/gtm-m0/projects/guatemala-emigration/.venv/bin/radon'
```

### md fences

```text
PASS  0 problem(s) in 110 file(s)
```

### repo hazards

```text
PASS  0 hazard(s)
```

### sql hazards

```text
PASS  0 hazard(s) in 48 file(s)
```

### workflows

```text
FAIL  .github/workflows/customer-behavior-lab.yml:23: `actions/checkout@v5` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:23: actions/checkout without `persist-credentials: false`
FAIL  .github/workflows/customer-behavior-lab.yml:24: `actions/setup-python@v6` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:62: `actions/checkout@v5` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:62: actions/checkout without `persist-credentials: false`
FAIL  .github/workflows/customer-behavior-lab.yml:63: `actions/setup-node@v5` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:107: `actions/checkout@v5` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:107: actions/checkout without `persist-credentials: false`
FAIL  .github/workflows/customer-behavior-lab.yml:108: `actions/setup-node@v5` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:118: `cloudflare/wrangler-action@v4.1.3` is not pinned to a full commit SHA
FAIL  .github/workflows/customer-behavior-lab.yml:30: `pip install` without --require-hashes (install from a hashed lock)
FAIL  .github/workflows/guatemala-emigration.yml:24: `actions/checkout@v5` is not pinned to a full commit SHA
FAIL  .github/workflows/guatemala-emigration.yml:24: actions/checkout without `persist-credentials: false`
FAIL  .github/workflows/guatemala-emigration.yml:25: `actions/setup-python@v6` is not pinned to a full commit SHA
FAIL  no secret-scanning step (gitleaks or trufflehog) that can fail the run in any workflow (`continue-on-error: true` and `|| true` do not count)
FAIL  no .github/dependabot.yml or renovate.json: nothing proposes updates to the pins
FAIL  16 problem(s) in 2 workflow file(s)
```
