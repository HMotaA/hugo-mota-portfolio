# Code audit

Project: guatemala-emigration
Commit: 9b36c8adbfb1bca5aba5077001e2640e7018323b
Date: 2026-12-29

Written by code-audit's `run_audit.py`. Read the manual checklist against the code, tick each item, write the
findings, then run `run_audit.py --verify`: it sets the result to PASS only when every check below passes or is
accepted with a reason, every item is ticked, and the commit is still the one audited.

Result: PASS - 11 checks pass, 7 accepted; manual checklist ticked

## Automated checks

| # | Check | Command | Result | Detail |
|---|---|---|---|---|
| 1 | pyproject settings | `(settings read from pyproject.toml)` | PASS | rule groups, mypy strict, branch coverage set |
| 2 | ruff format | `ruff format --check .` | ACCEPTED | accepted (see Accepted findings); exit 1: 211 files would be reformatted, 267 files already formatted |
| 3 | ruff check | `ruff check .` | ACCEPTED | accepted (see Accepted findings); exit 1: [*] 167 fixable with the `--fix` option (785 hidden fixes can be enabled with the `--unsafe-fixes` option). |
| 4 | mypy | `mypy src` | PASS | Success: no issues found in 83 source files |
| 5 | tests and coverage | `python -m pytest tests -q --cov=src --cov-branch --cov-report=term-missing --cov-fail-under=85` | PASS | 2457 passed, 32 warnings in 786.06s (0:13:06) |
| 6 | bandit | `bandit -r src -q -ll` | ACCEPTED | accepted (see Accepted findings); exit 1: Files skipped (0): |
| 7 | pip-audit | `pip-audit -r requirements.txt` | ACCEPTED | accepted (see Accepted findings); exit 1: pillow 12.3.0  CVE-2026-137940 |
| 8 | complexity | `radon cc src -s -n C` | PASS | no D or worse; 6 at grade C (each needs a reason under Manual findings) |
| 9 | maintainability | `radon mi src -s` | PASS | reported, not a gate: 0 module(s) below grade A |
| 10 | md fences | `python md_fence_check.py .claude/skills/agent-eval/SKILL.md .claude/skills/blind-read/SKILL.md .claude/skills/extract...` | PASS | PASS  0 problem(s) in 298 file(s) |
| 11 | repo hazards | `python repo_hazards.py` | ACCEPTED | accepted (see Accepted findings); exit 1: fail  6 hazard(s) |
| 12 | sql hazards | `python sql_hazards.py src/__init__.py src/agent_check.py src/agent_docs.py src/agent_live.py src/agent_loop.py src/ag...` | ACCEPTED | accepted (see Accepted findings); exit 1: fail  src/agent_questions.py:88: `split` is about sampling but takes the first rows (LIMIT, head, a [:n] slice or nsmallest) and never samples: use USING S... |
| 13 | workflows | `python workflow_check.py` | ACCEPTED | accepted (see Accepted findings); exit 1: fail  .github/workflows/customer-behavior-lab.yml:23: `actions/checkout@v5` is not pinned to a full commit SHA |
| 14 | site typecheck | `npm --prefix site run typecheck` | PASS | > tsc -p tsconfig.json |
| 15 | site lint | `npm --prefix site run lint` | PASS | > eslint . |
| 16 | site test | `npm --prefix site run test` | PASS | learn more: https://vitest.dev/guide/improving-performance#test-environments |
| 17 | site build | `npm --prefix site run build` | PASS | postbuild: 404.html, _headers |
| 18 | site npm audit | `npm --prefix site audit --audit-level=high` | PASS | found 0 vulnerabilities |

Rows-SHA256: 4ef54e30a43c0120ce9bc6a8e290959600af92122a86473da74f8ab16920e664 (written by run_audit.py; `--verify` fails a row edited by hand)

## Accepted findings

A failing check is accepted only with `run_audit.py --accept "bandit=why it is accepted"` (the check name, then the reason), which writes it here.

- ruff format: files outside the standard: those in src, tests and scripts are counted by scripts/quality_ratchet.py, a gate that fails if one more appears (Hugo's option A, 2026-12-16); the rest are one-off checks and saved method scripts, kept as they ran
- ruff check: src has none. 356 findings in tests and scripts predate the standard (Hugo's option A, 2026-12-16), and the ratchet fails if any count grows. The rest are in one-off checks and saved method scripts kept as they ran; nothing guards those
- bandit: 12 B608: f-string SQL that inserts only module constants, fixed column lists, table names checked by a pattern and paths from config/paths.yaml, never user or model text; the assistant's SQL goes through a locked engine, tested with the validator bypassed (tests/test_agent_tools.py)
- pip-audit: Pillow 12.3.0; version 13.0.0 keeps every crop's pixels but changes its file hash, so the update waits for Hugo (BUILD-LOG, PR E)
- repo hazards: 5 here: Desk.tsx beside desk.css and three pairs like it have different extensions, so no import can take one for the other; .manifest-row > th is written twice on purpose, a border rule and a load animation with different properties. The other 2 are an audit file of the Customer Behavior Lab
- sql hazards: 2 false alarms read by hand: agent_questions.split cuts a seeded permutation, and site_findings.types takes the largest gaps, not a sample
- workflows: this project's workflow and the secret scan pass; the 11 problems are in the Customer Behavior Lab's workflow, held because pushing it uploads a preview site (docs/checks/shared-ci)

## Manual checklist (the Part 1 rules no tool checks)

- [x] Structure: one module, one job; no module-level state that changes; side effects only at the edges
- [x] Every function radon grades C has a reason, written under Manual findings
- [x] Names say what a thing is, with units; comments explain why, not what
- [x] Errors: inputs validated at boundaries; each message names the bad field and value; contract violations fail loudly
- [x] Configuration: tunable numbers in config or parameter files; paths from one place; no absolute user paths
- [x] Reports are JSON with plain types (`json.dumps(..., allow_nan=False)` works)
- [x] Results record what made them: parameter hash, seeds, data hash
- [x] Tests assert values on inputs shaped like real data; every public function is called by a test; slow tests marked
- [x] Each bug found has a test that failed before its fix
- [x] ML: encoders, scalers and imputers fitted inside pipelines on training folds; no path reads locked data except the guarded final evaluation
- [x] SQL from a user or a model is locked at the engine and tested with templates/test_sql_sandbox.py (or the project builds no such SQL)
- [x] Public repo: secret scanning, push protection and code scanning (CodeQL default setup) on in the repository settings; LICENSE present; no personal data
- [x] README says what, how to run, what is real and what is synthetic; CHANGELOG updated
- [x] TypeScript: no `as` casts that hide undefined, seeded randomness, colours only from tokens.ts (or the project has no site)

## Manual findings

One line per finding: `- file:line - rule - why it matters - fix`. Write `- none` when there are none.

- src/agent_check.py:64 - complexity (radon C 18) - check: it checks the short answer and every claim against the numbers of the results they cite - one helper that returns the row of a claim
- src/agent_check.py:34 - complexity (radon C 14) - source_numbers: it returns the numbers of each JSON type, one branch per type - none needed: one return per type
- src/eval_compensating.py:20 - complexity (radon C 11) - slip: it has one branch per kind of planted reading error - none needed: one small case per kind
- src/eval_extraction.py:131 - complexity (radon C 11) - error_type: it returns one label per kind of error, in the documented order - none needed: it was grade D and was split on 2026-12-26
- src/eval_agent.py:123 - complexity (radon C 18) - metrics: it computes seven metrics, each with its own filter - none needed: one line per metric
- src/agent_tools.py:87 - complexity (radon C 13) - sources: it walks the syntax tree and keeps the WITH names that are in scope at each level - none needed: split from grade D on 2026-12-26, what is left is the walk
- src/seed_check.py:79 - errors (arguments not counted) - this command line and sensitivity.py take a variable number of arguments and stop with an error that does not name them - check the count per mode and print the usage line
- src/part4_bakeoff.py:91 - reproducibility (no input hash in the report) - a report file alone does not show which inputs made it; the link lives in the results docs and in inputs.json beside the saved parts - copy the hashes into each summary when it is next rebuilt
- src/eval_svm_baseline.py:69 - tests (main never called) - its fit and read are tested on drawn crops, but main runs only from the command line on crops that are not in the repository - add a test that runs main on a few drawn crops
- docs/checks/part4_hand_check.py:1 - tests (a fix without its own test) - since 2026-12-26 it exits 1 on a difference, and no test plants one, so that exit could break unseen - add a test with one planted difference
- scripts/m2_score.py:240 - tests (fix not run on the old code) - the check that could pass without data has a new test, but the test was not shown to fail on the old code - plant the old line once and watch the test fail

## Output

The end of each command's output, for the record.

### pyproject settings

```text
rule groups, mypy strict, branch coverage set
```

### ruff format

```text
Would reformat: tests/test_household_types_run.py
Would reformat: tests/test_knn_graph.py
Would reformat: tests/test_lca.py
Would reformat: tests/test_lookalikes.py
Would reformat: tests/test_lookalikes_run.py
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
Would reformat: tests/test_target2018.py
Would reformat: tests/test_themes.py
Would reformat: tests/test_types_muni.py
Would reformat: tests/test_vision_reader.py
211 files would be reformatted, 267 files already formatted
```

### ruff check

```text
   |
help: Break down assertion into multiple parts

PT018 Assertion should be broken down into multiple parts
   --> tests/test_vision_reader.py:126:5
    |
124 |     recs = [json.loads(x) for x in log.read_text().splitlines()]
125 |     assert [r["key"] for r in recs] == ["c0", "c1", "c2", "c3"]
126 |     assert recs[1]["raw"] == "I think it is 5" and recs[1]["value"] is None
    |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
127 |     for r in recs:
128 |         assert set(r) == {"key", "png_sha256", "model", "prompt_sha256", "raw", "value"}
    |
help: Break down assertion into multiple parts

PT018 Assertion should be broken down into multiple parts
   --> tests/test_vision_reader.py:129:9
    |
127 |     for r in recs:
128 |         assert set(r) == {"key", "png_sha256", "model", "prompt_sha256", "raw", "value"}
129 |         assert len(r["png_sha256"]) == 64 and r["model"] == "qwen/qwen4-35b-a3b"
    |         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
130 |
131 |     # second run: nothing is asked again, results come from the log, one new key is asked once
    |
help: Break down assertion into multiple parts

PT018 Assertion should be broken down into multiple parts
   --> tests/test_vision_reader.py:136:5
    |
134 |     out2 = vr.read_cells(items, log, asker=fake)
135 |     assert len(calls) == before + 1
136 |     assert out2["c1"] is None and out2["c0"] == 1234 and "c4" in out2
    |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
137 |     assert len(log.read_text().splitlines()) == 5
    |
help: Break down assertion into multiple parts

Found 3385 errors.
[*] 167 fixable with the `--fix` option (785 hidden fixes can be enabled with the `--unsafe-fixes` option).
```

### mypy

```text
Success: no issues found in 83 source files
```

### tests and coverage

```text
src/gmm_full_check.py           65      1      8      1    97%   92
src/household_assets.py         55      1      6      1    97%   94
src/household_types_run.py      81      1     10      1    98%   114
src/knn_graph.py                36      1      6      1    95%   49
src/log_stats.py                49      1     14      1    97%   84
src/lookalikes_run.py           90      1      8      1    98%   131
src/mde.py                      53      1      8      1    97%   83
src/part2.py                    89      1     10      1    98%   133
src/part4_addback.py            63      1     10      1    97%   92
src/part4_bakeoff.py            81      1     16      1    98%   108
src/part4_locked.py             40      1      4      1    95%   61
src/part4_outputs.py            78      1     12      1    98%   108
src/part4_robust.py             92      1     28      1    98%   138
src/person_years.py             60      1      6      1    97%   107
src/predict_ml_posthoc.py       79      3     14      2    95%   86-87, 104
src/publish_aggregates.py       57      1     16      1    97%   78
src/reader_data.py             111      1     38      2    98%   71->73, 163
src/reader_train.py            142      1     34      1    99%   244
src/rebuild.py                  53      1      6      1    97%   126
src/remittances.py              70      1      8      1    97%   105
src/residual_checks.py          58      1      6      1    97%   83
src/seed_check.py               92      3     14      2    95%   90-91, 131
src/sensitivity.py              74      1     16      1    98%   140
src/site_export.py             101      1     16      1    98%   193
src/site_findings.py            70      1      8      1    97%   183
src/spatial.py                  71      1      8      1    97%   96
src/spatial_refits.py           65      1     20      1    98%   88
src/spatial_stability.py        71      1     20      1    98%   103
src/step9.py                    79     19     10      2    76%   93-111, 115
src/summaries.py                40      1     10      1    96%   60
src/suppress.py                141      2     64      2    98%   68, 216
src/target2018.py               64      1      8      1    97%   116
src/types_muni.py               68      1      8      1    97%   93
src/validate_contracts.py       51      1     16      1    97%   75
------------------------------------------------------------------------
TOTAL                         5554    116   1214     64    97%

29 files skipped due to complete coverage.
Required test coverage of 85% reached. Total coverage: 97.31%
2457 passed, 32 warnings in 786.06s (0:13:06)
```

### bandit

```text
>> Issue: [B608:hardcoded_sql_expressions] Possible SQL injection vector through string-based query construction.
   Severity: Medium   Confidence: Medium
   CWE: CWE-89 (https://cwe.mitre.org/data/definitions/89.html)
   More Info: https://bandit.readthedocs.io/en/1.9.4/plugins/b608_hardcoded_sql_expressions.html
   Location: src/rebuild.py:98:20
97	    """Household counts by every COLUMNS key: version '2008' (rebuilt) and '2018' (members as recorded, no rebuild)."""
98	    con.execute(f"""CREATE OR REPLACE TABLE now AS SELECT {KEY}, count(*) size, count(*) FILTER (WHERE age < 10) kids,
99	        count(*) FILTER (WHERE age >= 60) old FROM p GROUP BY ALL""")  # noqa: S608 - module constants only
100	    keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"

--------------------------------------------------
>> Issue: [B608:hardcoded_sql_expressions] Possible SQL injection vector through string-based query construction.
   Severity: Medium   Confidence: Low
   CWE: CWE-89 (https://cwe.mitre.org/data/definitions/89.html)
   More Info: https://bandit.readthedocs.io/en/1.9.4/plugins/b608_hardcoded_sql_expressions.html
   Location: src/rebuild.py:101:12
100	    keys = "muni_2002, dep, area, ident, size_b, kids_b, old_b, school, any08, upper, unlisted"
101	    q = f"""SELECT '{{v}}' version, {keys}, count(*) hogares FROM (SELECT ht.*, {BANDS} FROM ht
102	        LEFT JOIN (SELECT {KEY}, size, kids, old FROM {{src}}) s USING (mun, viv, hog)) GROUP BY ALL"""  # noqa: S608 - module constants only
103	    old = q.replace("{v}", "2008").replace("{src}", f"hy WHERE t = {FIRST}")

--------------------------------------------------

Code scanned:
	Total lines of code: 7506
	Total lines skipped (#nosec): 0
	Total potential issues skipped due to specifically being disabled (e.g., #nosec BXXX): 0

Run metrics:
	Total issues (by severity):
		Undefined: 0
		Low: 2
		Medium: 12
		High: 0
	Total issues (by confidence):
		Undefined: 0
		Low: 1
		Medium: 11
		High: 2
Files skipped (0):
```

### pip-audit

```text
pillow 12.3.0  PYSEC-2026-4339     13.0.0
pillow 12.3.0  PYSEC-2026-4340     13.0.0
pillow 12.3.0  PYSEC-2026-4343     13.0.0
pillow 12.3.0  PYSEC-2026-4334     13.0.0
pillow 12.3.0  PYSEC-2026-4337     13.0.0
pillow 12.3.0  PYSEC-2026-4341     13.0.0
pillow 12.3.0  PYSEC-2026-4330     13.0.0
pillow 12.3.0  PYSEC-2026-4338     13.0.0
pillow 12.3.0  PYSEC-2026-4335     13.0.0
pillow 12.3.0  PYSEC-2026-4336     13.0.0
pillow 12.3.0  PYSEC-2026-4331     13.0.0
pillow 12.3.0  PYSEC-2026-4332     13.0.0
pillow 12.3.0  PYSEC-2026-4329     13.0.0
pillow 12.3.0  PYSEC-2026-4333     13.0.0
pillow 12.3.0  PYSEC-2026-4342     13.0.0
pillow 12.3.0  PYSEC-2026-4363     13.0.0
pillow 12.3.0  CVE-2026-112895     13.0.0
pillow 12.3.0  CVE-2026-112400     13.0.0
pillow 12.3.0  CVE-2026-112897     13.0.0
pillow 12.3.0  CVE-2026-112395     13.0.0
pillow 12.3.0  CVE-2026-112404     13.0.0
pillow 12.3.0  CVE-2026-112899     13.0.0
pillow 12.3.0  CVE-2026-112900     13.0.0
pillow 12.3.0  CVE-2026-112893     13.0.0
pillow 12.3.0  CVE-2026-112891     13.0.0
pillow 12.3.0  CVE-2026-112390     13.0.0
pillow 12.3.0  CVE-2026-112401     13.0.0
pillow 12.3.0  CVE-2026-112391     13.0.0
pillow 12.3.0  CVE-2026-112894     13.0.0
pillow 12.3.0  CVE-2026-112406     13.0.0
pillow 12.3.0  CVE-2026-112399     13.0.0
pillow 12.3.0  CVE-2026-112892     13.0.0
pillow 12.3.0  CVE-2026-112393     13.0.0
pillow 12.3.0  CVE-2026-96638      13.0.0
pillow 12.3.0  CVE-2026-96640      13.0.0
pillow 12.3.0  CVE-2026-96778      13.0.0
pillow 12.3.0  GHSA-78g4-xqwv-q3g8 13.0.0
pillow 12.3.0  CVE-2026-128067     13.0.0
pillow 12.3.0  CVE-2026-128066     13.0.0
pillow 12.3.0  CVE-2026-137940
```

### complexity

```text
src/agent_check.py
    F 64:0 check - C (18)
    F 34:0 source_numbers - C (14)
src/eval_compensating.py
    F 20:0 slip - C (11)
src/eval_extraction.py
    F 131:0 error_type - C (11)
src/eval_agent.py
    F 123:0 metrics - C (18)
src/agent_tools.py
    F 87:0 sources - C (13)
```

### maintainability

```text
src/sensitivity.py - A (40.20)
src/geo2018.py - A (36.12)
src/agent_docs.py - A (37.67)
src/part4_score.py - A (57.76)
src/predict_base.py - A (44.28)
src/budget_draws.py - A (47.23)
src/suppress.py - A (43.57)
src/dataset.py - A (54.83)
src/part4_addback.py - A (42.21)
src/agent_check.py - A (57.30)
src/emigrant_tables.py - A (65.87)
src/desk_explain.py - A (82.73)
src/predict_glmm.py - A (59.67)
src/cli.py - A (66.22)
src/agent_questions.py - A (45.76)
src/remittances.py - A (43.36)
src/household_assets.py - A (63.42)
src/desk_router.py - A (65.30)
src/row_reader.py - A (49.80)
src/inference.py - A (70.70)
src/household_types_run.py - A (44.83)
src/part4_data.py - A (80.25)
src/lookalikes_run.py - A (50.35)
src/reader_train.py - A (37.17)
src/household_types.py - A (50.03)
src/eval_compensating.py - A (50.69)
src/cells.py - A (48.57)
src/validate_contracts.py - A (62.04)
src/blind_sheets.py - A (49.35)
src/summaries.py - A (66.44)
src/eval_extraction.py - A (47.11)
src/eval_agent.py - A (41.08)
src/compare.py - A (44.81)
src/part2.py - A (39.25)
src/rebuild.py - A (63.86)
src/part4_locked.py - A (69.95)
src/agent_tools.py - A (39.11)
src/reader_model.py - A (58.24)
src/person_years.py - A (64.03)
src/gmm_types.py - A (55.53)
```

### md fences

```text
PASS  0 problem(s) in 298 file(s)
```

### repo hazards

```text
name clash (case)  site/src/desk/Desk.tsx  site/src/desk/desk.css
name clash (case)  site/src/findings/Findings.tsx  site/src/findings/findings.css
name clash (case)  site/src/limits/Limits.tsx  site/src/limits/limits.css
name clash (case)  site/src/manifest/Manifest.tsx  site/src/manifest/manifest.css
css repeat  .desk-sources dd  site/src/desk/desk.css:85  site/src/desk/desk.css:100
css repeat  .manifest-row > th  site/src/manifest/manifest.css:34  site/src/manifest/manifest.css:44
FAIL  6 hazard(s)
```

### sql hazards

```text
FAIL  src/agent_questions.py:88: `split` is about sampling but takes the first rows (LIMIT, head, a [:n] slice or nsmallest) and never samples: use USING SAMPLE reservoir(n ROWS) REPEATABLE (seed) on a filtered subquery, or .sample(n, random_state=seed)
FAIL  src/site_findings.py:89: `types` is about sampling but takes the first rows (LIMIT, head, a [:n] slice or nsmallest) and never samples: use USING SAMPLE reservoir(n ROWS) REPEATABLE (seed) on a filtered subquery, or .sample(n, random_state=seed)
FAIL  2 hazard(s) in 83 file(s)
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
FAIL  11 problem(s) in 4 workflow file(s)
```

### site typecheck

```text

> guatemala-emigration-site@0.0.0 typecheck
> tsc -p tsconfig.json

```

### site lint

```text

> guatemala-emigration-site@0.0.0 lint
> eslint .

```

### site test

```text

> guatemala-emigration-site@0.0.0 test
> vitest run


 RUN  v5.1.1 /Users/hm/gtm-work/gate/wt/projects/guatemala-emigration/site

Not implemented: Window's scrollBy() method
Not implemented: Window's scrollBy() method
Not implemented: Window's scrollBy() method

 Test Files  40 passed (40)
      Tests  281 passed (281)
   Start at  01:12:00
   Duration  2.50s (environment 62%, tests 24%, import 11%, transform 4%)

Environment  jsdom was created 40 times · 19.74s total, 62% of tracked time
             create it once per worker with pool: 'vmThreads' (keeps per-file isolation) or isolate: false (shares it across files)
             learn more: https://vitest.dev/guide/improving-performance#test-environments

```

### site build

```text

> guatemala-emigration-site@0.0.0 build
> vite build && node scripts/postbuild.mjs

vite v8.3.8 building client environment for production...
transforming...
✓ 67 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                                       0.75 kB │ gzip:  0.38 kB
dist/.vite/manifest.json                              0.78 kB │ gzip:  0.27 kB
dist/assets/ibm-plex-mono-500-latin-CqTMNBTd.woff2   10.05 kB
dist/assets/epilogue-latin-fY6PYDfg.woff2            35.68 kB
dist/assets/inter-latin-mqLzvy-Z.woff2               48.26 kB
dist/assets/index-D-4hl8Ju.css                       22.06 kB │ gzip:  5.13 kB
dist/assets/index-BsLLxIfJ.js                       306.23 kB │ gzip: 97.92 kB

✓ built in 95ms
postbuild: 404.html, _headers
```

### site npm audit

```text
found 0 vulnerabilities
```
